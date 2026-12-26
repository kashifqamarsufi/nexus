"""Loopback-only synthetic research interface. No production credentials or write paths."""
from contextlib import asynccontextmanager
from typing import Literal
from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict, Field, model_validator
from eta import predict
from experiment import fit
from research import split


class Snapshot(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    tenant: Literal["synthetic"]
    delivery: str = Field(pattern=r"^[a-z]+-[0-9]{1,8}$")
    at: int = Field(ge=split("validation")[1])
    available: int = Field(ge=0)
    driver: str = Field(pattern=r"^(bike|van)[01]$")
    vehicle: Literal["bike", "van"]
    zone: int = Field(ge=0, le=3)
    site: str | None = Field(pattern=r"^L[0-9]{1,4}$")
    peak: bool
    route: int = Field(ge=0, le=86400)
    first_leg: int = Field(ge=0)
    route_source: Literal["local-grid-v1", "degraded-haversine"]
    ready_in: int | None = Field(ge=0, le=86400)

    @model_validator(mode="after")
    def check(self):
        if self.available > self.at or self.first_leg > self.route or not self.driver.startswith(self.vehicle):
            raise ValueError("Inconsistent snapshot")
        return self


@asynccontextmanager
async def lifespan(app):
    app.state.bundle, _ = fit()
    yield


app = FastAPI(lifespan=lifespan)


@app.post("/v1/eta")
def eta(snapshot: Snapshot):
    return predict(app.state.bundle, snapshot)
