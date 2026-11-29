# NEXUS — Last-mile delivery intelligence

A work-in-progress platform for studying data-driven dispatch, demand forecasting, delivery-time estimation and operational anomaly detection. The objective is to combine geospatial information and historical delivery outcomes with a dispatch workflow, rather than rely exclusively on distance-based assignment.

## Current status

The repository contains the platform foundation: a Next.js frontend scaffold, .NET API and Prisma schema, and a WebSocket example. The ML components and live dashboard are under development. The repository does not establish a production deployment, trained model performance or real-world delivery throughput.

## Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                            NEXUS PLATFORM                           │
│                                                                     │
│  ┌──────────────┐    ┌─────────────────┐    ┌────────────────────┐  │
│  │  DispatchIQ  │    │   Nexus API     │    │    ML Engine       │  │
│  │  Dashboard   │◄──►│   (.NET / C#)   │◄──►│  (Python/FastAPI)  │  │
│  │  (Next.js)   │    │                 │    │                    │  │
│  │  /client     │    │  /server        │    │  /mini-services    │  │
│  └──────────────┘    └────────┬────────┘    └────────────────────┘  │
│                               │                                     │
│                    ┌──────────▼──────────┐                          │
│                    │    PostgreSQL        │                          │
│                    │    + PostGIS         │                          │
│                    │    (Supabase)        │                          │
│                    │    /prisma           │                          │
│                    └─────────────────────┘                          │
│                                                                     │
│  ┌─────────────────────────────────────────────────────────────┐    │
│  │           WebSocket Layer — /examples/websocket             │    │
│  │   Live driver positions · Order state · Anomaly alerts      │    │
│  └─────────────────────────────────────────────────────────────┘    │
│                                                                     │
│                    Caddy reverse proxy — /Caddyfile                 │
└─────────────────────────────────────────────────────────────────────┘
```

The following layout describes the intended platform boundaries; integration and deployment remain under development.

| Folder | Component | Purpose |
|---|---|---|
| `client/` + `src/` | DispatchIQ Dashboard | Next.js/TypeScript operations interface |
| `server/Nexus.Api` | Nexus API | .NET/C# REST backend, dispatch orchestration |
| `mini-services/` | ML Engine | Python/FastAPI microservices for all four models |
| `prisma/` | Data Layer | PostgreSQL schema, migrations, geospatial queries |
| `examples/websocket` | Real-Time Layer | WebSocket foundation for live dispatch state |
| `Caddyfile` | Infrastructure | Reverse proxy, HTTPS termination |

---


## ML design

| Component | Proposed approach | Validation target |
| --- | --- | --- |
| Driver assignment | XGBoost scoring using proximity, workload, completion history, zone familiarity and order context | Compare against nearest-driver and rule-based assignment; measure completion rate and delivery time |
| Demand forecasting | Zone-level forecasts at 30, 60 and 120 minutes | Compare against historical and seasonal baselines using time-based splits and MAE |
| ETA estimation | Model travel time and additional parking, access and service delays | Compare MAE and p90 absolute error against routing ETA on held-out deliveries |
| Anomaly detection | Rules for stalled drivers, impending SLA breaches, wrong-direction movement, pickup delays and clustered failures | Measure precision, recall, alert delay and false alerts per delivery |

These are design objectives, not measured capabilities. No sub-two-second assignment or ETA accuracy improvement is claimed without benchmark evidence.

## Data and feedback

The intended feedback loop records assignment decisions and delivery outcomes for offline model evaluation and retraining. A production implementation would require data quality checks, temporal validation, monitoring, privacy controls, and safeguards against feedback bias. Hyperlocal delivery features such as parking and building access times are proposed inputs, not an established data asset.

## Stack

- Frontend: Next.js, TypeScript, Tailwind CSS, shadcn/ui
- Backend: .NET/C#, Prisma, PostgreSQL/PostGIS (planned data stack)
- ML services: Python, FastAPI, XGBoost, scikit-learn
- Infrastructure design: Supabase, Railway, Vercel and Caddy

## Getting Started

```bash
git clone https://github.com/kashifqamarsufi/nexus.git
cd nexus

# Frontend — DispatchIQ dashboard
bun install
bun dev

# Backend — Nexus API
cd server/Nexus.Api
dotnet restore
dotnet run
```

Environment variables:

```
DATABASE_URL=
SUPABASE_URL=
SUPABASE_ANON_KEY=
ML_SERVICE_URL=
```

---


The commands above reflect the documented development workflow; a clean installation and end-to-end integration have not been independently verified. Supply local configuration through environment variables, not committed credentials.

## Roadmap

1. Establish a working order-to-assignment prototype and test the API/dashboard integration.
2. Build and evaluate dispatch, demand and ETA models on appropriately sourced data.
3. Add operational monitoring and anomaly evaluation; measure end-to-end latency and reliability.
4. Explore mobile workflows, customer tracking, hyperlocal memory and mixed-fleet dispatch only after the core system is validated.

## Author

Kashif Qamar — [@kashifqamarsufi](https://github.com/kashifqamarsufi)
