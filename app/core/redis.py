"""Redis connection manager - always fresh."""
import redis as _redis
from app.core.config import settings


async def get_redis():
    return _redis.Redis.from_url(
        settings.REDIS_URL,
        decode_responses=True,
        socket_connect_timeout=2,
        socket_timeout=2,
    )


async def close_redis():
    pass
