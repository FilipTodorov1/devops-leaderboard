"""Leaderboard API: a tiny service that is easy to understand, so you can spend
your time on the DevOps around it.

Scores live in a Redis *sorted set*: Redis keeps members ordered by score,
so "top 10" and "what rank is this player" are single, fast commands.
"""

import os
import socket
from functools import lru_cache
from typing import Annotated

import redis
from fastapi import Depends, FastAPI, HTTPException, Query, status
from pydantic import BaseModel, Field

APP_VERSION = os.getenv("APP_VERSION", "dev")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
BOARD_KEY = os.getenv("BOARD_KEY", "leaderboard")

app = FastAPI(title="Leaderboard API", version=APP_VERSION)


@lru_cache
def get_redis() -> redis.Redis:
    """One shared Redis client per process. Tests swap this out."""
    return redis.Redis.from_url(REDIS_URL, decode_responses=True, socket_timeout=2)


RedisDep = Annotated[redis.Redis, Depends(get_redis)]


class ScoreIn(BaseModel):
    player: str = Field(min_length=1, max_length=32, pattern=r"^[A-Za-z0-9_-]+$")
    score: int = Field(ge=0, le=1_000_000_000)


class PlayerOut(BaseModel):
    player: str
    score: int
    rank: int


@app.get("/")
def info() -> dict:
    """Which version is running, and on which container/pod?"""
    return {"service": "leaderboard", "version": APP_VERSION, "host": socket.gethostname()}


@app.get("/healthz")
def healthz() -> dict:
    """Liveness: the process is up. Deliberately does NOT check Redis."""
    return {"status": "ok"}


@app.get("/readyz")
def readyz(r: RedisDep) -> dict:
    """Readiness: can this instance actually serve requests (is Redis reachable)?"""
    try:
        r.ping()
    except redis.RedisError as exc:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, f"redis unavailable: {exc}"
        ) from exc
    return {"status": "ready"}


@app.post("/scores", status_code=status.HTTP_201_CREATED, response_model=PlayerOut)
def submit_score(body: ScoreIn, r: RedisDep) -> PlayerOut:
    """Submit a score. Only a player's best score is kept (ZADD ... GT)."""
    r.zadd(BOARD_KEY, {body.player: body.score}, gt=True)
    return _player(r, body.player)


@app.get("/leaderboard", response_model=list[PlayerOut])
def leaderboard(r: RedisDep, limit: Annotated[int, Query(ge=1, le=100)] = 10) -> list[PlayerOut]:
    rows = r.zrevrange(BOARD_KEY, 0, limit - 1, withscores=True)
    return [PlayerOut(player=p, score=int(s), rank=i + 1) for i, (p, s) in enumerate(rows)]


@app.get("/players/{player}", response_model=PlayerOut)
def get_player(player: str, r: RedisDep) -> PlayerOut:
    return _player(r, player)


def _player(r: redis.Redis, player: str) -> PlayerOut:
    score = r.zscore(BOARD_KEY, player)
    if score is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"player '{player}' not found")
    rank = r.zrevrank(BOARD_KEY, player)
    return PlayerOut(player=player, score=int(score), rank=rank + 1)
