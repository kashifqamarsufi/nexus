"""M4 synthetic replay. Times in UTC seconds, distances in metres. No operational writes."""
from collections import defaultdict, deque
from dataclasses import dataclass, field
import math
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

VERSION = "incident-1"
Key = Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")]
Seconds = Annotated[int, Field(ge=0, le=253402300799)]
TERMINAL = {"delivered", "failed", "cancelled"}
ACTIONS = {
    "quality": "Check feed health before interpreting movement.",
    "stall": "Review stop context and authorized pauses.",
    "sla": "Review the remaining window and ETA uncertainty.",
    "direction": "Check route changes, detours and map matching.",
    "vendor": "Review pickup readiness and preparation evidence.",
    "cluster": "Inspect zone outcomes and shared service disruptions.",
}


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True, allow_inf_nan=False)


class Event(Contract):
    tenant: Literal["synthetic"]
    source: Literal["simulation"]
    event: Key
    order: Key
    driver: Key
    zone: int = Field(ge=0, le=3)
    occurred: Seconds
    received: Seconds
    state: Literal["assigned", "picked_up", "delivered", "cancelled", "failed"]
    duty: Literal["driving", "waiting", "paused", "pickup"]
    connected: bool = True
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)
    accuracy: float | None = Field(default=None, ge=0)
    route: Key | None = None  # revision of approved route geometry
    progress: float | None = Field(default=None, ge=0)  # map-matched distance along revision
    detour: bool = False
    deadline: Seconds | None = None
    eta: Seconds | None = None
    margin: Seconds | None = None
    fallback: Seconds | None = None  # independent deterministic remaining-time estimate
    arrived: Seconds | None = None
    ready: bool | None = None
    wait_p90: Seconds | None = None
    support: int = Field(default=0, ge=0)
    history_at: Seconds | None = None

    @model_validator(mode="after")
    def validate_clock(self):
        if (self.occurred > self.received or (self.lat is None) != (self.lng is None)
                or self.progress is not None and not self.route
                or self.arrived is not None and self.arrived > self.occurred
                or self.history_at is not None and self.history_at >= self.occurred):
            raise ValueError("Inconsistent incident observation")
        return self


class Rules(Contract):
    max_speed: float = Field(default=55., gt=0)
    fresh: int = Field(default=90, gt=0)
    accuracy: int = Field(default=20, gt=0)
    radius: int = Field(default=25, gt=0)
    stall: int = Field(default=300, gt=0)
    reverse: int = Field(default=120, gt=0)
    vendor: int = Field(default=600, gt=0)
    support: int = Field(default=30, gt=0)
    history_age: int = Field(default=30*86400, gt=0)
    window: int = Field(default=1800, gt=0)
    volume: int = Field(default=10, ge=1)
    failures: int = Field(default=3, ge=1)
    rate: float = Field(default=.30, gt=0, le=1)
    cooldown: int = Field(default=120, ge=0)
    clear_count: int = Field(default=2, ge=1)


def distance(a, b):
    x, y = math.radians(a.lat), math.radians(b.lat)
    h = math.sin((y-x)/2)**2 + math.cos(x)*math.cos(y)*math.sin(math.radians(b.lng-a.lng)/2)**2
    return 12742000*math.asin(math.sqrt(min(1., h)))


@dataclass(frozen=True)
class Audit:
    at: int
    action: str
    actor: str
    evidence: str


@dataclass
class Incident:
    id: int
    kind: str
    subject: str
    reason: str
    severity: str
    recommendation: str
    status: str = "open"
    audit: list[Audit] = field(default_factory=list)


class Binding(Contract):
    order: Key
    driver: Key
    zone: int = Field(ge=0, le=3)


class Replay(Contract):
    objects: list[Binding] = Field(min_length=1, max_length=128)
    events: list[Event] = Field(min_length=1, max_length=1024)
    as_of: Seconds

    @model_validator(mode="after")
    def check(self):
        if len({o.order for o in self.objects}) != len(self.objects):
            raise ValueError("Conflicting bindings")
        if any(e.received > self.as_of for e in self.events):
            raise ValueError("Future event")
        return self


class Report(Contract):
    version: Literal["incident-1"] = VERSION
    tenant: Literal["synthetic"] = "synthetic"
    as_of: Seconds
    dispositions: list[str]
    incidents: list[Incident]


class Monitor:
    """One isolated replay per authorized object set. Only transitions generate audit entries."""
    def __init__(self, bindings, rules=Rules(), *, reviewer=None):
        self.bindings = dict(bindings)
        self.rules = rules
        self.reviewer = reviewer
        self.now = 0
        self.seen = {}
        self.latest = {}
        self.anchor = {}
        self.track = defaultdict(lambda: deque(maxlen=4))
        self.outcomes = defaultdict(dict)
        self.incidents = []
        self.active = {}
        self.closed = {}
        self.clear = defaultdict(int)

    def _signal(self, kind, subject, alarm, evidence, reason="", high=False, force=False):
        key = kind, subject
        current = self.active.get(key)
        if alarm is not False:
            self.clear[key] = 0
        if alarm is None:  # Unknown evidence cannot clear a live incident.
            return
        if alarm:
            if current:
                if high and current.severity != "high":
                    current.severity = "high"
                    current.audit.append(Audit(self.now, "escalated", VERSION, evidence))
                return
            if key in self.closed and self.now-self.closed[key] < self.rules.cooldown:
                return
            i = Incident(len(self.incidents)+1, kind, subject, reason,
                         "high" if high else "warning", ACTIONS[kind])
            i.audit.append(Audit(self.now, "opened", VERSION, evidence))
            self.incidents.append(i)
            self.active[key] = i
        elif current:
            self.clear[key] += 1
            if force or self.clear[key] >= self.rules.clear_count:
                current.status = "resolved"
                current.audit.append(Audit(self.now, "resolved", VERSION, evidence))
                self.closed[key] = self.now
                del self.active[key]

    def ack(self, incident_id, actor, at):
        if not self.reviewer or actor != self.reviewer:
            raise PermissionError("Reviewer required")
        if not 1 <= incident_id <= len(self.incidents):
            raise ValueError("Unknown incident")
        self.advance(at)
        i = self.incidents[incident_id-1]
        if i.status == "open":
            i.status = "acknowledged"
            i.audit.append(Audit(at, "acknowledged", actor, "review"))

    def _lost(self, order, evidence, why):
        self.anchor.pop(order, None)
        self.track[order].clear()
        self._signal("quality", order, True, evidence, why)
        for kind in ("stall", "direction"):
            self._signal(kind, order, None, evidence)

    def advance(self, now):
        if now < self.now:
            raise ValueError("Receipt clock moved backwards")
        self.now = now
        for order, last in self.latest.items():
            if last.state not in TERMINAL and now-last.occurred > self.rules.fresh:
                self._lost(order, last.event, "silence")
        for z, entries in self.outcomes.items():
            expired = [o for o, e in entries.items() if now-e.occurred >= self.rules.window]
            for o in expired:
                del entries[o]
            if expired:
                self._cluster(z, "expiry", expiry=True)

    def _cluster(self, zone, evidence, expiry=False):
        entries = self.outcomes[zone]
        failed = sum(e.state == "failed" for e in entries.values())
        n = len(entries)
        r = self.rules
        rate = failed/max(n, 1)
        alarm = not expiry and n >= r.volume and failed >= r.failures and rate >= r.rate
        clear = failed < r.failures or rate < r.rate*.75
        self._signal("cluster", str(zone), True if alarm else False if clear else None,
                     evidence, "zone_failure_rate", rate >= .5, force=not failed)

    def ingest(self, e):
        if self.bindings.get(e.order) != (e.driver, e.zone):
            raise PermissionError("Outside replay scope")
        if e.event in self.seen:
            if self.seen[e.event].model_copy(update={"received": e.received}) != e:
                raise ValueError("Conflicting event identity")
            return "duplicate"
        last = self.latest.get(e.order)
        if last and last.state == "picked_up" and e.state == "assigned" and e.occurred > last.occurred:
            raise ValueError("Regressive delivery state")
        self.advance(e.received)
        self.seen[e.event] = e
        if last and last.state in TERMINAL:
            return "terminal"
        if last and e.occurred <= last.occurred:
            return "late"
        self.latest[e.order] = e
        if e.state in TERMINAL:
            for kind in ACTIONS.keys()-{"cluster"}:
                self._signal(kind, e.order, False, e.event, force=True)
            if e.state != "cancelled" and self.now-e.occurred < self.rules.window:
                self.outcomes[e.zone][e.order] = e
                self._cluster(e.zone, e.event)
            return "applied"
        if e.received-e.occurred > self.rules.fresh:
            self._lost(e.order, e.event, "stale")
            return "stale"
        self._timing(e)
        if not e.connected:
            self._lost(e.order, e.event, "offline")
        elif e.lat is None:
            self._lost(e.order, e.event, "missing")
        elif e.accuracy is None or e.accuracy > self.rules.accuracy:
            self._lost(e.order, e.event, "unreliable")
        elif (last and e.order in self.anchor and
              distance(last, e) > self.rules.max_speed*(e.occurred-last.occurred)+last.accuracy+e.accuracy):
            self._lost(e.order, e.event, "jump")
        else:
            self._signal("quality", e.order, False, e.event)
            self._movement(e)
        return "applied"

    def _timing(self, e):
        forecast = e.eta is not None and e.margin is not None
        upper = e.eta+e.margin if forecast else e.fallback
        risk = None
        high = False
        if e.deadline is not None:
            left = e.deadline-e.occurred
            if left <= 0 or upper is not None:
                risk = left <= 0 or upper > left
                high = left <= 0 or (e.eta if forecast else upper) > left
        self._signal("sla", e.order, risk, e.event, "eta_upper" if forecast else
                     "route_bound" if upper is not None else "deadline_elapsed", high)
        qualified = (e.wait_p90 is not None and e.support >= self.rules.support
                     and e.history_at is not None and e.arrived is not None
                     and e.arrived-self.rules.history_age <= e.history_at < e.arrived)
        limit = max(self.rules.vendor, e.wait_p90 if qualified else 0)
        delay = False
        if e.state == "assigned" and e.ready is not True:
            delay = None if e.ready is None or e.arrived is None else e.occurred-e.arrived >= limit
        self._signal("vendor", e.order, delay, e.event, "historical_wait" if qualified else "pickup_wait")

    def _movement(self, e):
        key, r = e.order, self.rules
        track = self.track[key]
        waiting = e.state == "assigned" and e.arrived is not None and e.ready is not True
        if e.duty != "driving" or e.detour or waiting:
            self.anchor.pop(key, None)
            track.clear()
            self._signal("stall", key, False, e.event)
            self._signal("direction", key, False, e.event)
            return
        first = self.anchor.setdefault(key, e)
        if distance(first, e) > r.radius:
            self.anchor[key] = e
        elapsed = e.occurred-self.anchor[key].occurred
        self._signal("stall", key, elapsed >= r.stall, e.event, "stationary", elapsed >= 2*r.stall)
        if e.progress is None or track and e.route != track[-1].route:
            track.clear()
        if e.progress is not None:
            track.append(e)
        reverse = None
        if len(track) == 4:
            reverse = (all(a.progress > b.progress for a, b in zip(track, list(track)[1:]))
                       and track[0].progress-e.progress >= r.reverse
                       and distance(track[0], e) >= r.reverse/2)
        self._signal("direction", key, reverse, e.event, "reverse_progress")
