import os, time
from typing import Dict
import requests
from requests.adapters import HTTPAdapter, Retry

API = "https://www.googleapis.com/youtube/v3"
TOKEN_URL = "https://oauth2.googleapis.com/token"

class YouTubeClient:
    def __init__(self):
        self.access_token = None
        self.refresh_token = os.getenv("YT_REFRESH_TOKEN")
        self.client_id = os.getenv("YT_CLIENT_ID")
        self.client_secret = os.getenv("YT_CLIENT_SECRET")
        self.session = requests.Session()
        retries = Retry(total=5, backoff_factor=0.5, status_forcelist=[429,500,502,503,504])
        self.session.mount("https://", HTTPAdapter(max_retries=retries))
        self.ensure_access_token()

    def ensure_access_token(self):
        if not self.refresh_token:
            raise RuntimeError("Missing YT_REFRESH_TOKEN")
        data = {
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "refresh_token": self.refresh_token,
            "grant_type": "refresh_token"
        }
        r = requests.post(TOKEN_URL, data=data, timeout=15)
        r.raise_for_status()
        self.access_token = r.json()["access_token"]

    def headers(self):
        return {"Authorization": f"Bearer {self.access_token}"}

    def list_live_chat_id(self) -> str:
        # Get current live broadcast and extract liveChatId
        r = self.session.get(f"{API}/liveBroadcasts", params={"part":"snippet","broadcastStatus":"active","mine":"true"}, headers=self.headers(), timeout=15)
        r.raise_for_status()
        items = r.json().get("items", [])
        if not items: raise RuntimeError("No active live broadcast")
        return items[0]["snippet"]["liveChatId"]

    def read_messages(self, live_chat_id: str, page_token: str = None) -> Dict:
        params = {"part":"snippet,authorDetails","liveChatId": live_chat_id, "maxResults":200}
        if page_token: params["pageToken"] = page_token
        r = self.session.get(f"{API}/liveChat/messages", params=params, headers=self.headers(), timeout=15)
        r.raise_for_status()
        return r.json()

    def post_warning(self, live_chat_id: str, user_channel_id: str, language: str):
        msg = f"Warning: Please keep the chat respectful."
        # Optionally localize message based on language
        r = self.session.post(f"{API}/liveChat/messages",
            params={"part":"snippet"},
            headers={**self.headers(),"Content-Type":"application/json"},
            json={"snippet":{
                "liveChatId": live_chat_id,
                "type": "textMessageEvent",
                "textMessageDetails":{"messageText": msg}
            }}, timeout=15)
        r.raise_for_status()

    def timeout_user(self, live_chat_id: str, user_channel_id: str, duration_sec: int = 300):
        # YouTube API moderation endpoint
        r = self.session.post(f"{API}/liveChat/bans",
            params={"part":"snippet"},
            headers={**self.headers(),"Content-Type":"application/json"},
            json={"snippet":{
                "liveChatId": live_chat_id,
                "type":"temporary",
                "bannedUserDetails":{"channelId": user_channel_id},
                "banDurationSeconds": duration_sec
            }}, timeout=15)
        if r.status_code == 403 and "quotaExceeded" in r.text:
            # Queue manual action
            return
        r.raise_for_status()

    def ban_user(self, live_chat_id: str, user_channel_id: str):
        r = self.session.post(f"{API}/liveChat/bans",
            params={"part":"snippet"},
            headers={**self.headers(),"Content-Type":"application/json"},
            json={"snippet":{
                "liveChatId": live_chat_id,
                "type":"permanent",
                "bannedUserDetails":{"channelId": user_channel_id}
            }}, timeout=15)
        r.raise_for_status()