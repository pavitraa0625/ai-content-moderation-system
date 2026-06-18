import json, os
import psycopg2
import redis

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
PG_DSN = os.getenv("PG_DSN", "dbname=moddb user=mod password=mod host=localhost")

r = redis.Redis.from_url(REDIS_URL)

def is_friend(channel_admin_id: str, user_id: str) -> bool:
    key = f"friend:{channel_admin_id}:{user_id}"
    val = r.get(key)
    if val is not None:
        return val == b"1"
    # fallback to Postgres
    with psycopg2.connect(PG_DSN) as conn, conn.cursor() as cur:
        cur.execute("select 1 from friend_list where channel_admin_id=%s and friend_user_id=%s limit 1",
                    (channel_admin_id, user_id))
        ok = cur.fetchone() is not None
        r.setex(key, 3600, b"1" if ok else b"0")
        return ok