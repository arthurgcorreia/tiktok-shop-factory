"""Cliente da Accounts API (business/video/list) com refresh de token.

Credenciais lidas só do ambiente. Nada é impresso de volta.
"""
import json
import os
import urllib.error
import urllib.parse
import urllib.request

API = "https://business-api.tiktok.com/open_api/v1.3"
TOKEN_URL = API + "/tt_user/oauth2/token/"
REFRESH_URL = API + "/tt_user/oauth2/refresh_token/"
VIDEO_URL = API + "/business/video/list/"
AUTH_SCOPES = "user.info.basic,video.list,video.insights,biz.creator.info,biz.creator.insights,user.insights.creator"

LIST_FIELDS = [
    "item_id", "create_time", "caption", "share_url", "video_duration",
    "video_views", "likes", "comments", "shares",
]
INSIGHT_FIELDS = LIST_FIELDS + [
    "average_time_watched", "full_video_watched_rate", "total_time_watched",
    "video_view_retention", "engagement_likes", "impression_sources",
]

CREDENTIAL_KEYS = (
    "TIKTOK_CLIENT_KEY",
    "TIKTOK_CLIENT_SECRET",
    "TIKTOK_REFRESH_TOKEN",
    "TIKTOK_BUSINESS_ID",
)


class TikTokError(Exception):
    pass


class TikTokAuthError(TikTokError):
    """Token, escopo ou app ainda sem aprovação da Accounts API."""


def missing_credentials():
    return [k for k in CREDENTIAL_KEYS if not (os.environ.get(k) or "").strip()]


def _unwrap(payload):
    if not isinstance(payload, dict):
        raise TikTokError("resposta inválida da API")
    code = payload.get("code")
    if code not in (None, 0, "0"):
        message = str(payload.get("message") or payload.get("error") or code)
        err = TikTokAuthError(message) if _looks_like_auth(message, code) else TikTokError(message)
        raise err
    data = payload.get("data")
    return data if isinstance(data, dict) else payload


def _looks_like_auth(message, code):
    text = ("%s %s" % (code, message)).lower()
    keys = ("token", "auth", "permission", "scope", "unauthor", "access denied", "invalid_grant", "401")
    return any(k in text for k in keys) or str(code) in {"40001", "40100", "40101", "40102", "40104", "40105"}


class UrllibTransport:
    def request(self, method, url, headers=None, body=None, timeout=60):
        data = None if body is None else (body if isinstance(body, bytes) else json.dumps(body).encode("utf-8"))
        hdrs = dict(headers or {})
        if body is not None and "Content-Type" not in hdrs:
            hdrs["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as res:
                return json.loads(res.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", "replace")
            try:
                return json.loads(raw)
            except json.JSONDecodeError:
                return {"code": exc.code, "message": raw[:240]}


class Client:
    def __init__(self, client_key, client_secret, refresh_token, business_id, transport=None):
        self.client_key = client_key
        self.client_secret = client_secret
        self.refresh_token = refresh_token
        self.business_id = business_id
        self.transport = transport or UrllibTransport()
        self.access_token = None
        self.rotated_refresh_token = None

    @classmethod
    def from_env(cls, transport=None):
        missing = missing_credentials()
        if missing:
            raise TikTokAuthError("faltam variáveis: " + ", ".join(missing))
        return cls(
            os.environ["TIKTOK_CLIENT_KEY"].strip(),
            os.environ["TIKTOK_CLIENT_SECRET"].strip(),
            os.environ["TIKTOK_REFRESH_TOKEN"].strip(),
            os.environ["TIKTOK_BUSINESS_ID"].strip(),
            transport=transport,
        )

    def refresh(self):
        payload = _unwrap(self.transport.request("POST", REFRESH_URL, body={
            "client_id": self.client_key,
            "client_secret": self.client_secret,
            "grant_type": "refresh_token",
            "refresh_token": self.refresh_token,
        }))
        token = payload.get("access_token")
        if not token:
            raise TikTokAuthError("refresh não devolveu access_token")
        self.access_token = token
        new_refresh = payload.get("refresh_token")
        if new_refresh and new_refresh != self.refresh_token:
            self.rotated_refresh_token = new_refresh
            self.refresh_token = new_refresh
        if payload.get("open_id") and not self.business_id:
            self.business_id = payload["open_id"]
        return payload

    def exchange_code(self, auth_code, redirect_uri):
        payload = _unwrap(self.transport.request("POST", TOKEN_URL, body={
            "client_id": self.client_key,
            "client_secret": self.client_secret,
            "grant_type": "authorization_code",
            "auth_code": auth_code,
            "redirect_uri": redirect_uri,
        }))
        if not payload.get("refresh_token") or not payload.get("open_id"):
            raise TikTokAuthError("a troca do código não devolveu refresh_token e open_id")
        self.access_token = payload.get("access_token")
        self.refresh_token = payload["refresh_token"]
        self.business_id = payload["open_id"]
        return payload

    def list_videos(self, fields=None, video_ids=None, max_pages=40):
        if not self.access_token:
            self.refresh()
        fields = list(fields or INSIGHT_FIELDS)
        if "item_id" not in fields:
            fields.insert(0, "item_id")
        videos, cursor, seen = [], None, set()
        for _ in range(max_pages):
            params = {
                "business_id": self.business_id,
                "fields": json.dumps(fields, separators=(",", ":")),
                "max_count": "20",
            }
            if cursor is not None:
                params["cursor"] = str(cursor)
            if video_ids:
                params["filters"] = json.dumps({"video_ids": [str(v) for v in video_ids]}, separators=(",", ":"))
            url = VIDEO_URL + "?" + urllib.parse.urlencode(params)
            payload = _unwrap(self.transport.request(
                "GET", url, headers={"Access-Token": self.access_token},
            ))
            batch = payload.get("videos") or []
            videos.extend(batch)
            if video_ids or not payload.get("has_more"):
                break
            nxt = payload.get("cursor")
            if nxt in seen or nxt is None:
                break
            seen.add(nxt)
            cursor = nxt
        return videos


def authorization_url(client_key, redirect_uri, state="insights"):
    query = urllib.parse.urlencode({
        "client_key": client_key,
        "response_type": "code",
        "scope": AUTH_SCOPES,
        "redirect_uri": redirect_uri,
        "state": state,
    })
    return "https://www.tiktok.com/v2/auth/authorize/?" + query
