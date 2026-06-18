import time, os, json, hashlib
from typing import Dict
import redis
from services.friend_service import is_friend
from youtube.youtube_client import YouTubeClient
import yaml

REDIS_STREAM = os.getenv("REDIS_STREAM", "chat-messages")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
POLICY_FILE = os.getenv("POLICY_FILE", "configs/policy.yaml")

r = redis.Redis.from_url(REDIS_URL)
yt = YouTubeClient()

def load_policy():
    with open(POLICY_FILE, "r") as f:
        return yaml.safe_load(f)

policy = load_policy()

def idempotency_key(msg: Dict) -> str:
    base = f"{msg.get('message_id','')}-{msg.get('text','')}-{msg.get('user_id','')}"
    return hashlib.sha256(base.encode("utf-8")).hexdigest()[:24]

def handle_message(msg: Dict):
    # msg contains: message_id, channel_id, live_id, user_id, text, language, model_score, label, rule_match
    idem = idempotency_key(msg)
    if r.get(f"idem:{idem}"):  # already handled
        return
    friend = is_friend(msg["channel_id"], msg["user_id"])
    thresholds = policy["friend_thresholds"] if friend and policy.get("friend_filter_enabled", True) else policy["stranger_thresholds"]
    score = msg["model_score"]
    action = "noop"
    if msg.get("rule_match") and policy.get("rulelist_override", {}).get("high_precision_match_action"):
        action = policy["rulelist_override"]["high_precision_match_action"]
    else:
        if score >= thresholds["ban"]:
            action = "ban"
        elif score >= thresholds["timeout"]:
            action = "timeout"
        elif score >= thresholds["warn"]:
            action = "warn"

    # Dispatch
    if action == "warn":
        yt.post_warning(msg["live_id"], msg["user_id"], msg["language"])
    elif action == "timeout":
        yt.timeout_user(msg["live_id"], msg["user_id"], duration_sec=policy.get("timeout_seconds",300))
    elif action == "ban":
        yt.ban_user(msg["live_id"], msg["user_id"])
    else:
        pass

    # Mark idempotency
    r.setex(f"idem:{idem}", policy.get("idempotency_window_sec", 60), 1)

    # audit log
    audit = {
        "message_id": msg["message_id"],
        "action": action,
        "score": score,
        "friend": friend,
        "timestamp": int(time.time())
    }
    r.xadd("audit-log", audit)
    return action