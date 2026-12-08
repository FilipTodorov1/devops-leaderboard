# Leaderboard API: DevOps practice project

A tiny game leaderboard service (FastAPI + Redis). The app is deliberately
small and **already done**, so your two days go into everything around it:
Git, Docker, CI/CD, Kubernetes, Terraform, AWS, DNS, HTTPS and firewalls.

Follow the step-by-step guide that came with this project. Stuck? The complete
solution is in the `reference/` folder next to this one. Try first, then peek.

## Run it locally (5 minutes)

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest -q                       # 12 tests, no Redis needed (uses fakeredis)

docker run -d --name redis -p 6379:6379 redis:8-alpine
uvicorn app.main:app --reload   # http://localhost:8000/docs
```

## API

| Method | Path | What it does |
|---|---|---|
| GET  | `/` | version + hostname (handy to see which container/pod answered) |
| GET  | `/healthz` | liveness: process is up (no Redis check) |
| GET  | `/readyz` | readiness: Redis is reachable, else 503 |
| POST | `/scores` | `{"player": "filip", "score": 1200}`: keeps each player's best |
| GET  | `/leaderboard?limit=10` | top N |
| GET  | `/players/{name}` | one player's score and rank |

Config comes from environment variables: `REDIS_URL`, `APP_VERSION`, `BOARD_KEY`.

## What you will add

```
Dockerfile, .dockerignore, compose.yaml     # Day 1: containers
.github/workflows/pipeline.yml              # Day 1: CI, Day 2: CD
k8s/                                        # Day 1: Kubernetes on kind
infra/                                      # Day 2: Terraform for AWS
scripts/                                    # Day 2: deploy helpers
```

Practice project: FastAPI + Redis, shipped with Docker, GitHub Actions, Kubernetes, Terraform and AWS.
