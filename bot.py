#!/usr/bin/env python3
"""Combined TRBZ Referral Automation + Firebase SMS Utility Telegram Bot
with Private-Chat-Only guard, Smart Force-Subscribe verification,
Admin /admin bypass, direct Support bot link, hidden proxy in OTP prompts,
persistent per-user referral code, file/text FB extraction + Start button,
parallel bulk runner with A-to-Z summary, Admin Download FB (.txt),
safe edit_message_text + error handler, and Admin Broadcast (all media).
"""
from __future__ import annotations

import asyncio
import base64
from dataclasses import dataclass
from datetime import date, timedelta
import io
import json
import os
from pathlib import Path
import random
import re
import time
import urllib.parse
from typing import Any, Dict, List, Optional, Tuple

import aiohttp
import requests
from telegram import BotCommand, InlineKeyboardButton, InlineKeyboardMarkup, InputFile, Update
from telegram.error import BadRequest, TelegramError
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

# ─── BOT & ADMIN CONFIG ───
BOT_TOKEN = os.getenv("BOT_TOKEN", "8651783032:AAEgcIebzZYUKlTIgTCNCk5NM8aUqF4r6UY")
SUPPORT_URL = "https://t.me/gbx_support_bot"


def _parse_admin_id() -> int:
    raw = (os.getenv("ADMIN_CHAT_ID") or "8053042225").strip()
    try:
        return int(raw)
    except ValueError:
        return 8053042225


ADMIN_CHAT_ID = _parse_admin_id()
STATE_FILE = Path(__file__).with_name("bot_state.json")
ACCOUNTS_LOG = Path(__file__).with_name("trbz_accounts.jsonl")

CHANNELS: Dict[str, Dict[str, str]] = {
    "-1003332858806": {
        "name": "📢 GBX LOOT",
        "url": "https://t.me/+6ByfGDRBKgsxMjZl",
    },
    "-1003630519339": {
        "name": "📢 GBX EARN",
        "url": "https://t.me/+OWrCoeF-JutmNjg1",
    },
    "-1003197501531": {
        "name": "📢 GBX ZONE",
        "url": "https://t.me/+f2mWfDs6EUIxYTBl",
    },
    "-1003862251237": {
        "name": "💬 Join Group Chat (GC)",
        "url": "https://t.me/+O_-kEF2f5f1kMjdl",
    },
}

# ─── TRBZ CONFIG ───
API_BASE = "https://api.trbz.in/prod/api"
APP_ORIGIN = "https://app.trbz.in"

USER_AGENTS = [
    (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        '"Google Chrome";v="131", "Chromium";v="131", "Not_A Brand";v="24"',
        "?0",
        '"Windows"',
    ),
    (
        "Mozilla/5.0 (Linux; Android 14; 2312DRA50G) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.6778.135 Mobile Safari/537.36",
        '"Google Chrome";v="131", "Chromium";v="131", "Not_A Brand";v="24"',
        "?1",
        '"Android"',
    ),
    (
        "Mozilla/5.0 (Linux; Android 13; RMX3785) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.6723.107 Mobile Safari/537.36",
        '"Google Chrome";v="130", "Chromium";v="130", "Not_A Brand";v="24"',
        "?1",
        '"Android"',
    ),
    (
        "Mozilla/5.0 (Linux; Android 14; SM-A546E) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.6778.81 Mobile Safari/537.36",
        '"Google Chrome";v="131", "Chromium";v="131", "Not_A Brand";v="24"',
        "?1",
        '"Android"',
    ),
]

FIRST_NAMES_M = [
    "Aarav", "Vivaan", "Aditya", "Rohan", "Kabir", "Arjun", "Ansh", "Karan",
    "Ishaan", "Siddharth", "Pranav", "Varun", "Nikhil", "Yash", "Dev", "Harsh",
    "Ritik", "Aman", "Tushar", "Gaurav", "Ayush", "Sahil", "Saurabh", "Ankit",
]
FIRST_NAMES_F = [
    "Ananya", "Diya", "Isha", "Kavya", "Priya", "Riya", "Sneha", "Neha",
    "Pooja", "Aditi", "Shruti", "Nandini", "Tanvi", "Aishwarya", "Meera", "Khushi",
]
LAST_NAMES = [
    "Sharma", "Verma", "Patel", "Gupta", "Singh", "Kumar", "Das", "Roy",
    "Mishra", "Joshi", "Nair", "Mehta", "Agarwal", "Banerjee", "Chauhan", "Yadav",
]

VERIFIED_KOLKATA_GEO: List[Tuple[int, int, int]] = [
    (10, 56, 1545), (10, 56, 1520), (10, 56, 1521), (10, 56, 1522), (10, 56, 1523),
    (10, 56, 1524), (10, 56, 1525), (10, 56, 1526), (10, 56, 1527), (10, 56, 1528),
    (10, 56, 1529), (10, 56, 1530), (10, 56, 1531), (10, 56, 1532), (10, 56, 1533),
    (10, 56, 1534), (10, 56, 1535), (10, 56, 1536), (10, 56, 1537), (10, 56, 1538),
    (10, 56, 1539), (10, 56, 1544), (10, 56, 1550), (10, 56, 1552), (10, 56, 1572),
]
ELIGIBLE_CITY_ID = 56
ELIGIBLE_STATE_ID = 10
INTEREST_POOL = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15]
_GEO_CACHE: List[Tuple[int, int, int]] = []

# ─── FIREBASE SMS CONFIG ───
ONLINE_MAX_AGE_SEC = 1800
ONLY_ONLINE = True
SMS_WAIT_TIMEOUT = 45.0
OTP_LEN = 4
BULK_CONCURRENCY = 5

OTP_KEYWORDS = ["trbz", "otp", "code", "verification", "login"]
OTP_PATTERNS = [
    re.compile(r"Use OTP (\d{4}) to log into your TRBZ account", re.IGNORECASE),
    re.compile(r"(\d{4})\s+is your TRBZ", re.IGNORECASE),
    re.compile(r"TRBZ.*?OTP.*?(\d{4})", re.IGNORECASE),
    re.compile(r"login code[:\s]*(\d{4})", re.IGNORECASE),
    re.compile(r"verification code[:\s]*(\d{4})", re.IGNORECASE),
    re.compile(r"(?<!\d)(\d{4})(?!\d)"),
]

_FB_REGIONS = (
    "us-central1", "us-east1", "us-east4", "us-west1", "us-west2",
    "europe-west1", "europe-west2", "europe-west3", "europe-west6",
    "asia-southeast1", "asia-southeast2", "asia-northeast1", "asia-northeast2",
    "asia-south1", "asia-east1", "asia-east2", "australia-southeast1", "southamerica-east1",
)
_FB_HOST_SUFFIXES = (".firebaseio.com", ".firebasedatabase.app")


# ─── STICKY SESSION PROXY MANAGER ───
class StickyProxyPool:
    """Rotating proxy pool where each active session stays pinned to one proxy."""

    def __init__(self, proxies: Optional[List[str]] = None) -> None:
        self._proxies: List[str] = []
        self._rr_index: int = 0
        self._session_proxy: Dict[str, str] = {}
        self._lock = asyncio.Lock()
        if proxies:
            self.replace_proxies_sync(proxies)

    @staticmethod
    def normalize_proxy(raw: str) -> str:
        s = raw.strip()
        if not s or s.startswith("#"):
            return ""
        if "://" in s:
            return s
        if "@" in s:
            return f"http://{s}"
        parts = s.split(":")
        if len(parts) == 4:
            h, p, u, pw = parts
            return f"http://{u}:{pw}@{h}:{p}"
        if len(parts) == 2:
            return f"http://{s}"
        return s

    def replace_proxies_sync(self, raw_lines: List[str]) -> int:
        cleaned: List[str] = []
        for line in raw_lines:
            np = self.normalize_proxy(line)
            if np and np not in cleaned:
                cleaned.append(np)
        self._proxies = cleaned
        self._rr_index = 0
        self._session_proxy.clear()
        return len(self._proxies)

    async def set_proxies(self, raw_lines: List[str]) -> int:
        async with self._lock:
            return self.replace_proxies_sync(raw_lines)

    async def clear(self) -> None:
        async with self._lock:
            self._proxies.clear()
            self._rr_index = 0
            self._session_proxy.clear()

    async def list_proxies(self) -> List[str]:
        async with self._lock:
            return list(self._proxies)

    async def acquire(self, session_id: str) -> str:
        async with self._lock:
            if session_id in self._session_proxy:
                return self._session_proxy[session_id]
            if not self._proxies:
                return ""
            proxy = self._proxies[self._rr_index % len(self._proxies)]
            self._rr_index += 1
            self._session_proxy[session_id] = proxy
            return proxy

    async def release(self, session_id: str) -> None:
        async with self._lock:
            self._session_proxy.pop(session_id, None)


proxy_pool = StickyProxyPool()
USER_REF_CODES: Dict[str, str] = {}
VALID_USER_FB_PANELS: List[str] = []
KNOWN_USERS: List[int] = []
PENDING_BULK_JOBS: Dict[str, Dict[str, Any]] = {}
_STATE_LOCK = asyncio.Lock()
_FORCE_SUB_CACHE: Dict[int, Tuple[float, List[Tuple[str, Dict[str, str]]]]] = {}


def load_persisted_state() -> None:
    if not STATE_FILE.exists():
        return
    try:
        data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        proxies = data.get("proxies")
        if isinstance(proxies, list):
            proxy_pool.replace_proxies_sync([str(x) for x in proxies])
        refs = data.get("user_refs")
        if isinstance(refs, dict):
            USER_REF_CODES.clear()
            for k, v in refs.items():
                code = str(v or "").strip().upper()
                if code:
                    USER_REF_CODES[str(k)] = code
        panels = data.get("valid_user_fb_panels")
        if isinstance(panels, list):
            VALID_USER_FB_PANELS.clear()
            for p in panels:
                s = str(p or "").strip()
                if s and s not in VALID_USER_FB_PANELS:
                    VALID_USER_FB_PANELS.append(s)
        users = data.get("known_users")
        if isinstance(users, list):
            KNOWN_USERS.clear()
            for u in users:
                try:
                    uid = int(u)
                    if uid not in KNOWN_USERS:
                        KNOWN_USERS.append(uid)
                except (ValueError, TypeError):
                    pass
    except Exception:
        pass


async def _write_state_unlocked(proxies: Optional[List[str]] = None) -> None:
    current_proxies = proxies if proxies is not None else await proxy_pool.list_proxies()
    payload = {
        "proxies": current_proxies,
        "user_refs": dict(USER_REF_CODES),
        "valid_user_fb_panels": list(VALID_USER_FB_PANELS),
        "known_users": list(KNOWN_USERS),
    }
    STATE_FILE.write_text(json.dumps(payload, indent=2), encoding="utf-8")


async def save_persisted_state(proxies: Optional[List[str]] = None) -> None:
    async with _STATE_LOCK:
        await _write_state_unlocked(proxies)


async def register_known_user(user_id: int) -> None:
    if user_id in KNOWN_USERS:
        return
    async with _STATE_LOCK:
        if user_id not in KNOWN_USERS:
            KNOWN_USERS.append(user_id)
            await _write_state_unlocked()


async def set_user_ref_code(user_id: int, code: str) -> str:
    cleaned = re.sub(r"\s+", "", code or "").upper()
    if not cleaned:
        return ""
    async with _STATE_LOCK:
        USER_REF_CODES[str(user_id)] = cleaned
        await _write_state_unlocked()
    return cleaned


def get_user_ref_code(user_id: int) -> str:
    return USER_REF_CODES.get(str(user_id), "")


async def record_valid_user_fb_panel(fb_url: str) -> None:
    normalized = fb_url.rstrip("/") + "/"
    async with _STATE_LOCK:
        if normalized not in VALID_USER_FB_PANELS:
            VALID_USER_FB_PANELS.append(normalized)
            await _write_state_unlocked()


# ─── SAFE TELEGRAM MESSAGE HELPERS ───
async def safe_edit_message(
    query: Any,
    text: str,
    reply_markup: Optional[InlineKeyboardMarkup] = None,
    parse_mode: Optional[str] = None,
) -> None:
    try:
        await query.edit_message_text(text=text, reply_markup=reply_markup, parse_mode=parse_mode)
    except BadRequest as exc:
        if "Message is not modified" in str(exc):
            return
        try:
            await query.message.reply_text(text=text, reply_markup=reply_markup, parse_mode=parse_mode)
        except TelegramError:
            pass
    except TelegramError:
        try:
            await query.message.reply_text(text=text, reply_markup=reply_markup, parse_mode=parse_mode)
        except TelegramError:
            pass


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    err = context.error
    if isinstance(err, BadRequest) and "Message is not modified" in str(err):
        return
    print(f"[ERROR] Unhandled exception: {err!r}")


# ─── FIREBASE UTILITY FUNCTIONS ───
def parse_panel_link(link: str) -> Optional[str]:
    if not link:
        return None
    link = re.sub(r"^\d+\.?\s*", "", link.strip())
    if link.startswith("https://") and ("firebaseio.com" in link or "firebasedatabase.app" in link):
        return link if link.endswith("/") else link + "/"
    if "firebaseio.com" in link or "firebasedatabase.app" in link:
        if not link.startswith("http"):
            link = "https://" + link
        return link if link.endswith("/") else link + "/"
    try:
        parsed = urllib.parse.urlparse(link)
        qs = urllib.parse.parse_qs(parsed.query)
        if "s" not in qs:
            return None
        s_param = qs["s"][0] + "=" * ((4 - len(qs["s"][0]) % 4) % 4)
        decoded = base64.b64decode(s_param).decode("utf-8")
        if "|||" in decoded:
            decoded = decoded.split("|||")[0]
        if not decoded.startswith("http"):
            decoded = "https://" + decoded
        return decoded if decoded.endswith("/") else decoded + "/"
    except Exception:
        return None


def normalize_fb_url(url: str) -> str:
    url = (url or "").strip().strip("`").strip('"').strip("'")
    if not url:
        raise ValueError("empty URL")
    if "?s=" in url or "&s=" in url:
        decoded = parse_panel_link(url)
        if decoded:
            return normalize_fb_url(decoded)
    if re.fullmatch(r"[a-z0-9][a-z0-9-]*", url, re.I):
        low = url.lower()
        for region in _FB_REGIONS:
            if low.endswith(f"-{region}"):
                return f"https://{url}.firebasedatabase.app"
        return f"https://{url}-default-rtdb.firebaseio.com"
    if not url.startswith(("http://", "https://")):
        if "firebaseio" in url or "firebasedatabase" in url:
            url = "https://" + url.lstrip("/")
        else:
            raise ValueError(f"not a Firebase URL: {url[:60]}")
    p = urllib.parse.urlparse(url)
    host = (p.netloc or "").lower().strip("/")
    if not host:
        raise ValueError(f"invalid URL: {url[:60]}")
    if host.endswith(".firebaseio"):
        host = host + ".com"
    if not any(host.endswith(s) for s in _FB_HOST_SUFFIXES):
        raise ValueError(f"not a Firebase URL: {host[:60]}")
    return f"https://{host}"


def extract_urls_from_text(text: str) -> List[str]:
    urls: List[str] = []
    for pat in [
        r"https?://[a-zA-Z0-9\.\-]+\.(?:firebaseio\.com|firebasedatabase\.app)(?:/[^\s]*)?",
        r"[a-zA-Z0-9\.\-]+\.(?:firebaseio\.com|firebasedatabase\.app)(?:/[^\s]*)?",
        r"https?://[^\s]+\?s=[A-Za-z0-9+/=%]+",
    ]:
        for m in re.findall(pat, text):
            u = m.strip().rstrip(".,;:!?)$'\"")
            if not u.startswith("http"):
                u = "https://" + u
            if not u.endswith("/"):
                u += "/"
            urls.append(u)
    return list(dict.fromkeys(urls))


def collect_panels_from_text(text: str) -> List[str]:
    out: List[str] = []
    for raw in text.splitlines():
        raw = raw.strip()
        if not raw:
            continue
        extracted = extract_urls_from_text(raw)
        if extracted:
            for e in extracted:
                p = parse_panel_link(e) or e
                if p:
                    out.append(normalize_fb_url(p).rstrip("/") + "/")
            continue
        u = parse_panel_link(raw)
        if u:
            out.append(normalize_fb_url(u).rstrip("/") + "/")
    return list(dict.fromkeys(out))


def clean_phone(s: Any) -> Optional[str]:
    if s is None:
        return None
    num = re.sub(r"[^\d]", "", str(s).split("-")[0].split("|")[0])
    if len(num) == 12 and num.startswith("91"):
        num = num[2:]
    elif len(num) == 11 and num.startswith("0"):
        num = num[1:]
    if len(num) == 10 and num[0] in "6789":
        return num
    return None


def _extract_ts_ms(value: Any) -> int:
    if value is None or value == "" or isinstance(value, bool):
        return 0
    if isinstance(value, (int, float)):
        v = int(value)
        return v * 1000 if 0 < v < 10_000_000_000 else v
    try:
        v = int(float(str(value).strip()))
        return v * 1000 if 0 < v < 10_000_000_000 else v
    except (ValueError, TypeError):
        pass
    try:
        return int(datetime.fromisoformat(str(value).strip().replace("Z", "+00:00")).timestamp() * 1000)
    except Exception:
        return 0


def check_online(info: Dict[str, Any]) -> Optional[bool]:
    if not isinstance(info, dict):
        return None
    now_ms = int(time.time() * 1000)
    cutoff = now_ms - ONLINE_MAX_AGE_SEC * 1000
    for key in (
        "lastSeen", "last_seen", "lastSeenAt", "lastActive", "last_active",
        "lastOnline", "last_online", "updatedAt", "updated_at", "lastPing",
        "last_ping", "lastupdate",
    ):
        if key in info:
            ts = _extract_ts_ms(info[key])
            if ts > 0:
                return ts >= cutoff
    for key in ("status", "Status", "online", "Online", "is_online", "isOnline"):
        if key in info:
            v = info[key]
            if isinstance(v, bool):
                return v
            if isinstance(v, (int, float)):
                return bool(v)
            if isinstance(v, str):
                low = v.lower().strip()
                if low in ("true", "online", "1", "yes", "active"):
                    return True
                if low in ("false", "offline", "0", "no", "inactive"):
                    return False
    for nest in ("Info", "info", "deviceInfo", "DeviceInfo", "meta", "Meta", "device"):
        sub = info.get(nest)
        if isinstance(sub, dict):
            r = check_online(sub)
            if r is not None:
                return r
    return None


def is_online(info: Dict[str, Any]) -> bool:
    r = check_online(info)
    return True if r is None else r


async def _http_get_json(url: str, timeout: int = 15, proxy: Optional[str] = None) -> Tuple[int, Any]:
    try:
        async with aiohttp.ClientSession(
            cookie_jar=aiohttp.CookieJar(unsafe=True),
            connector=aiohttp.TCPConnector(ssl=False, limit=20),
            trust_env=False,
        ) as http:
            kw: Dict[str, Any] = {
                "headers": {"User-Agent": "Mozilla/5.0"},
                "timeout": aiohttp.ClientTimeout(total=min(timeout, 18), sock_connect=8, sock_read=12),
            }
            if proxy:
                kw["proxy"] = proxy
            async with http.get(url, **kw) as resp:
                if resp.status == 423:
                    return 423, None
                raw = await resp.read()
                try:
                    data = json.loads(raw.decode("utf-8", errors="ignore")) if raw else None
                except Exception:
                    data = None
                return resp.status, data
    except Exception:
        return 0, None


async def fetch_clients(fb_url: str, online_only: bool = ONLY_ONLINE, proxy: Optional[str] = None) -> Tuple[bool, List[Dict[str, Any]]]:
    base = normalize_fb_url(fb_url).rstrip("/")
    status, data = await _http_get_json(f"{base}/clients.json", timeout=15, proxy=proxy)
    if status != 200 or not isinstance(data, dict):
        return False, []
    out: List[Dict[str, Any]] = []
    for cid, info in data.items():
        if not isinstance(info, dict):
            continue
        online = is_online(info)
        if online_only and not online:
            continue
        out.append({
            "id": cid,
            "name": info.get("modelName") or info.get("model") or cid,
            "phone": info.get("mobNo") or info.get("mobile") or None,
            "online": online,
        })
    return True, out


async def fetch_phone_from_messages(fb_url: str, client_id: str, proxy: Optional[str] = None) -> Optional[str]:
    base = normalize_fb_url(fb_url).rstrip("/")
    paths = [
        f'{base}/messages/{client_id}.json?orderBy="$key"&limitToLast=10',
        f"{base}/All_User/Sms/{client_id}.json",
        f"{base}/All_Users/Sms/{client_id}.json",
        f"{base}/user_sms/{client_id}.json",
    ]
    text_fields = ("body", "message", "text", "sms", "msg", "content")
    pats = [
        re.compile(r"\b(?:\+91|91|0)?([6-9]\d{9})\b"),
        re.compile(r"\b(?:phone|mobile|number)[\s:]*([6-9]\d{9})\b", re.IGNORECASE),
    ]
    for url in paths:
        status, data = await _http_get_json(url, timeout=10, proxy=proxy)
        if status != 200 or not isinstance(data, dict):
            continue
        for mid in sorted(data.keys(), reverse=True):
            msg = data[mid]
            if not isinstance(msg, dict):
                continue
            text = ""
            for f in text_fields:
                v = msg.get(f)
                if v:
                    text = str(v)
                    break
            if not text:
                continue
            for pat in pats:
                m = pat.search(text)
                if m:
                    num = clean_phone(m.group(1) or m.group(0))
                    if num:
                        return num
    return None


async def get_active_devices_with_phones(
    fb_url: str,
    online_only: bool = ONLY_ONLINE,
    proxy: Optional[str] = None,
) -> Tuple[bool, List[Dict[str, str]]]:
    active, clients = await fetch_clients(fb_url, online_only=online_only, proxy=proxy)
    if not active:
        return False, []
    devices: List[Dict[str, str]] = []
    for c in clients:
        phone = c.get("phone")
        if not phone or phone == "-":
            phone = await fetch_phone_from_messages(fb_url, c["id"], proxy=proxy)
        clean = clean_phone(phone) if phone else None
        if clean:
            devices.append({"client_id": c["id"], "phone": clean, "fb_url": fb_url})
    return True, devices


async def fetch_otp_from_firebase(
    fb_url: str,
    client_id: str,
    trigger_ms: Optional[int] = None,
    timeout: float = SMS_WAIT_TIMEOUT,
    exclude: Optional[set] = None,
    keywords: Optional[List[str]] = None,
    patterns: Optional[List[re.Pattern]] = None,
    otp_len: Optional[int] = OTP_LEN,
    proxy: Optional[str] = None,
) -> Optional[str]:
    if trigger_ms is None:
        trigger_ms = int(time.time() * 1000)
    exclude = exclude or set()
    kw_list = [k.lower() for k in (keywords if keywords is not None else OTP_KEYWORDS)]
    pat_list = patterns if patterns is not None else OTP_PATTERNS

    start = time.time()
    floor = int(trigger_ms) - 5000
    base = normalize_fb_url(fb_url).rstrip("/")
    paths = [
        f"{base}/messages/{client_id}.json",
        f"{base}/All_User/Sms/{client_id}.json",
        f"{base}/All_Users/Sms/{client_id}.json",
        f"{base}/user_sms/{client_id}.json",
        f"{base}/sms/{client_id}.json",
        f"{base}/Sms/{client_id}.json",
    ]
    text_fields = (
        "body", "message", "text", "sms", "msg", "content",
        "message_body", "Message", "Body", "Text", "SMS",
    )
    while time.time() - start < timeout:
        for url in paths:
            status, data = await _http_get_json(url, timeout=8, proxy=proxy)
            if status != 200 or not isinstance(data, dict) or not data:
                continue
            for mid in sorted(data.keys(), reverse=True):
                msg = data[mid]
                if not isinstance(msg, dict):
                    continue
                try:
                    if int(mid) < floor:
                        continue
                except (ValueError, TypeError):
                    pass
                text = ""
                for f in text_fields:
                    v = msg.get(f)
                    if v:
                        text = str(v)
                        break
                if not text:
                    continue
                if kw_list and not any(kw in text.lower() for kw in kw_list):
                    continue
                for pat in pat_list:
                    m = pat.search(text)
                    if m:
                        otp = re.sub(r"\D", "", m.group(1) if m.groups() else m.group(0))
                        if otp_len and len(otp) != otp_len:
                            continue
                        if otp and otp not in exclude:
                            return otp
        await asyncio.sleep(0.5)
    return None


# ─── TRBZ CORE FUNCTIONS ───
def normalize_phone(raw: str) -> str:
    digits = re.sub(r"\D", "", raw)
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    if len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    return digits if len(digits) == 10 else ""


def random_profile() -> Dict[str, Any]:
    is_male = random.random() < 0.62
    first = random.choice(FIRST_NAMES_M if is_male else FIRST_NAMES_F)
    last = random.choice(LAST_NAMES)
    gender = "MALE" if is_male else "FEMALE"
    sep = random.choice(["", ".", "_"])
    num = random.randint(12, 9987)
    domain = random.choice(["gmail.com", "gmail.com", "gmail.com", "yahoo.in", "outlook.com"])
    email = f"{first.lower()}{sep}{last.lower()}{num}@{domain}"
    days_old = random.randint(18 * 365 + 30, 24 * 365)
    dob = (date.today() - timedelta(days=days_old)).isoformat()
    interests = random.sample(INTEREST_POOL, k=random.randint(2, 3))
    return {
        "fullName": f"{first} {last}",
        "email": email,
        "gender": gender,
        "dateOfBirth": dob,
        "interestIds": interests,
    }


def make_session(proxy_url: str = "") -> requests.Session:
    ua, sec_ua, mobile, plat = random.choice(USER_AGENTS)
    sess = requests.Session()
    sess.headers.update({
        "Accept": "application/json",
        "Accept-Language": "en-US,en-IN;q=0.9,en;q=0.8",
        "Content-Type": "application/json",
        "Origin": APP_ORIGIN,
        "Referer": f"{APP_ORIGIN}/",
        "User-Agent": ua,
        "sec-ch-ua": sec_ua,
        "sec-ch-ua-mobile": mobile,
        "sec-ch-ua-platform": plat,
    })
    if proxy_url:
        sess.proxies.update({"http": proxy_url, "https": proxy_url})
    return sess


def api_call(
    sess: requests.Session,
    method: str,
    path: str,
    *,
    token: str = "",
    json_body: Optional[Dict[str, Any]] = None,
    params: Optional[Dict[str, Any]] = None,
    timeout: float = 20.0,
) -> Tuple[int, Dict[str, Any], str]:
    hdrs: Dict[str, str] = {}
    if token:
        hdrs["Authorization"] = f"Bearer {token}"
    url = f"{API_BASE}{path}"
    try:
        resp = sess.request(method, url, json=json_body, params=params, headers=hdrs, timeout=timeout)
    except requests.RequestException as exc:
        return 0, {}, str(exc)
    raw = resp.text or ""
    try:
        data = resp.json() if raw else {}
    except Exception:
        data = {}
    if not isinstance(data, dict):
        data = {"raw": data}
    return resp.status_code, data, raw


def pick_geo_college(sess: requests.Session, token: str = "") -> Tuple[int, int, int]:
    global _GEO_CACHE
    if not _GEO_CACHE:
        st, data, _ = api_call(
            sess,
            "GET",
            "/v1/geo/colleges",
            token=token,
            params={"cityId": ELIGIBLE_CITY_ID, "page": 1, "limit": 100},
        )
        items = data.get("items") if st in (200, 304) else None
        if isinstance(items, list) and items:
            valid = [
                (int(c["stateId"]), int(c["cityId"]), int(c["id"]))
                for c in items
                if c.get("id")
                and c.get("stateId") == ELIGIBLE_STATE_ID
                and c.get("cityId") == ELIGIBLE_CITY_ID
            ]
            if valid:
                _GEO_CACHE = list(dict.fromkeys(valid))
    return random.choice(_GEO_CACHE or VERIFIED_KOLKATA_GEO)


def _extract_api_err(data: Dict[str, Any], raw: str) -> Tuple[str, str]:
    msg = data.get("message")
    if isinstance(msg, dict):
        return str(msg.get("type") or msg.get("code") or ""), str(msg.get("shortDesc") or msg.get("message") or raw[:160])
    return "", str(msg or raw[:160])


def request_trbz_otp(sess: requests.Session, phone: str) -> Tuple[bool, str]:
    st, res, raw = api_call(sess, "POST", "/auth/request-otp", json_body={"countryCode": "+91", "mobileNumber": phone})
    if st not in (200, 201):
        if st == 429:
            return False, "Rate limited (HTTP 429)."
        _, desc = _extract_api_err(res, raw)
        return False, f"request-otp failed ({st}): {desc}"
    return True, str(res.get("message", "sent"))


def complete_trbz_after_otp(
    sess: requests.Session,
    phone: str,
    otp_clean: str,
    ref_code: str,
    proxy_used: str = "",
) -> Tuple[Optional[Dict[str, Any]], str]:
    st_v, res_v, raw_v = api_call(sess, "POST", "/auth/verify-otp", json_body={"mobileNumber": phone, "otpCode": otp_clean})
    if st_v not in (200, 201) or not res_v.get("accessToken"):
        return None, f"verify-otp failed ({st_v}): {raw_v[:180]}"

    access_token = str(res_v["accessToken"])
    refresh_token = str(res_v.get("refreshToken") or "")
    user = res_v.get("user") if isinstance(res_v.get("user"), dict) else {}
    state_now = str(user.get("onboardingState") or "")

    reg_res: Dict[str, Any] = {}
    if state_now == "ONBOARDING_PENDING" or not user.get("fullName"):
        prof = random_profile()
        state_id, city_id, college_id = pick_geo_college(sess, access_token)
        reg_payload = {**prof, "state_id": state_id, "city_id": city_id, "college_id": college_id}
        st_reg, reg_res, raw_reg = api_call(sess, "POST", "/users/register", token=access_token, json_body=reg_payload)
        if st_reg not in (200, 201):
            return None, f"register failed ({st_reg}): {raw_reg[:240]}"
        if not reg_res.get("is_eligible", True):
            return None, f"Account waitlisted ({reg_res.get('waitlist_reason')})"
    else:
        if state_now == "WAITLISTED" or user.get("isEligible") is False:
            return None, "Existing account is waitlisted."

    ref_prompt = str(reg_res.get("referral_prompt") or user.get("referralPrompt") or "PENDING").upper()
    if ref_prompt in ("APPLIED", "SKIPPED"):
        return None, f"Referral already {ref_prompt.lower()}."

    st_ref, res_ref, raw_ref = api_call(sess, "POST", "/referrals/apply", token=access_token, json_body={"code": ref_code.strip().upper()})
    if st_ref not in (200, 201):
        err_type, desc = _extract_api_err(res_ref, raw_ref)
        return None, f"referrals/apply failed ({st_ref}, {err_type}): {desc}"

    ref_data = res_ref.get("data") if isinstance(res_ref.get("data"), dict) else res_ref
    _, bal_res, _ = api_call(sess, "GET", "/v1/me/points/balance", token=access_token)

    record = {
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "phone": phone,
        "user_id": reg_res.get("id") or user.get("id"),
        "own_code": reg_res.get("referral_code") or ref_data.get("ownCode"),
        "applied_code": ref_code.strip().upper(),
        "referrer_reward": ref_data.get("referrerReward"),
        "joiner_balance": bal_res.get("burnablePoints", ref_data.get("balanceAfter")),
        "proxy": proxy_used.split("@")[-1] if proxy_used else "direct",
        "accessToken": access_token,
        "refreshToken": refresh_token,
    }
    with ACCOUNTS_LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record, "OK"


@dataclass
class ManualSession:
    session_id: str
    ref_code: str
    phone: str
    proxy: str
    sess: requests.Session


MANUAL_SESSIONS: Dict[str, ManualSession] = {}


# ─── FORCE-SUB & PRIVATE CHAT HELPERS ───
def is_private_update(update: Update) -> bool:
    chat = update.effective_chat
    return bool(chat and chat.type == "private")


def is_admin(user_id: Optional[int]) -> bool:
    return user_id == ADMIN_CHAT_ID


async def get_missing_channels(bot: Any, user_id: int) -> List[Tuple[str, Dict[str, str]]]:
    now = time.time()
    cached = _FORCE_SUB_CACHE.get(user_id)
    if cached and (now - cached[0]) < 60.0:
        return cached[1]

    async def _check_one(chat_id_str: str, info: Dict[str, str]) -> Optional[Tuple[str, Dict[str, str]]]:
        try:
            member = await asyncio.wait_for(
                bot.get_chat_member(chat_id=int(chat_id_str), user_id=user_id),
                timeout=4.0,
            )
            status = getattr(member, "status", "")
            if status in ("left", "kicked", "restricted"):
                if status == "restricted" and getattr(member, "is_member", False):
                    return None
                return (chat_id_str, info)
            return None
        except (TelegramError, asyncio.TimeoutError, Exception):
            return (chat_id_str, info)

    results = await asyncio.gather(*(_check_one(k, v) for k, v in CHANNELS.items()))
    missing = [r for r in results if r is not None]
    _FORCE_SUB_CACHE[user_id] = (now, missing)
    return missing


def force_sub_kb(missing: List[Tuple[str, Dict[str, str]]]) -> InlineKeyboardMarkup:
    rows: List[List[InlineKeyboardButton]] = [
        [InlineKeyboardButton(info["name"], url=info["url"])]
        for _, info in missing
    ]
    rows.append([InlineKeyboardButton("✅ Verify Joined", callback_data="verify_force_sub")])
    return InlineKeyboardMarkup(rows)


async def ensure_force_sub(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    user = update.effective_user
    if not user:
        return False
    if is_admin(user.id):
        return True

    missing = await get_missing_channels(context.bot, user.id)
    if not missing:
        return True

    text = (
        "Bot ka access lene ke liye pehle neeche diye gaye **remaining** channels/GC join karein, "
        "phir **Verify Joined** dabayein:"
    )
    kb = force_sub_kb(missing)
    if update.callback_query:
        await safe_edit_message(update.callback_query, text, reply_markup=kb, parse_mode="Markdown")
    elif update.message:
        await update.message.reply_text(text, reply_markup=kb, parse_mode="Markdown")
    return False


# ─── TELEGRAM UI ───
def main_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🚀 Automated Sign-Up (Bulk)", callback_data="menu_bulk")],
        [InlineKeyboardButton("✋ Manual (TRBZ Only)", callback_data="menu_manual")],
        [InlineKeyboardButton("💬 Support", url=SUPPORT_URL)],
    ])


def bulk_menu_kb(saved_ref: str) -> InlineKeyboardMarkup:
    rows: List[List[InlineKeyboardButton]] = []
    if saved_ref:
        rows.append([InlineKeyboardButton(f"▶️ Run Bulk ({saved_ref})", callback_data="bulk_run_saved")])
        rows.append([InlineKeyboardButton("🔁 Change Referral Code", callback_data="bulk_set_ref")])
    else:
        rows.append([InlineKeyboardButton("➕ Set Referral Code", callback_data="bulk_set_ref")])
    rows.append([InlineKeyboardButton("⬅️ Back to Main Menu", callback_data="menu_main")])
    return InlineKeyboardMarkup(rows)


def bulk_start_kb(job_id: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("▶️ Start Bulk", callback_data=f"bulk_start:{job_id}")],
        [InlineKeyboardButton("🔁 Change Referral Code", callback_data="bulk_set_ref")],
        [InlineKeyboardButton("⬅️ Back to Main Menu", callback_data="menu_main")],
    ])


def admin_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📣 Broadcast", callback_data="admin_broadcast")],
        [InlineKeyboardButton("🌐 Add / Replace Proxies", callback_data="admin_proxy_add")],
        [InlineKeyboardButton("📥 Download FB (.txt)", callback_data="admin_download_fb")],
        [InlineKeyboardButton("📄 View Proxies", callback_data="admin_proxy_list")],
        [InlineKeyboardButton("🗑 Clear Proxies", callback_data="admin_proxy_clear")],
        [InlineKeyboardButton("⬅️ Back to Main Menu", callback_data="menu_main")],
    ])


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_private_update(update):
        return
    user = update.effective_user
    if user:
        asyncio.create_task(register_known_user(user.id))
    if not await ensure_force_sub(update, context):
        return
    context.user_data.clear()
    await update.message.reply_text(
        "Main Menu:\n1. Automated Sign-Up (Bulk)\n2. Manual (TRBZ Only)\n3. Support",
        reply_markup=main_menu_kb(),
    )


async def cmd_admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_private_update(update):
        return
    user = update.effective_user
    if user:
        asyncio.create_task(register_known_user(user.id))
    if not user or not is_admin(user.id):
        if not await ensure_force_sub(update, context):
            return
        await update.message.reply_text("Ye command sirf Admin ke liye hai.")
        return
    proxies = await proxy_pool.list_proxies()
    context.user_data.pop("awaiting", None)
    await update.message.reply_text(
        f"Admin Panel\nActive rotating proxies: {len(proxies)}\nSaved valid user FB panels: {len(VALID_USER_FB_PANELS)}\nKnown users: {len(KNOWN_USERS)}",
        reply_markup=admin_menu_kb(),
    )


async def run_broadcast(source_chat_id: int, source_message_id: int, context: ContextTypes.DEFAULT_TYPE) -> None:
    targets = [uid for uid in KNOWN_USERS if uid != ADMIN_CHAT_ID]
    if not targets:
        await context.bot.send_message(source_chat_id, "Broadcast ke liye koi user list me nahi hai.", reply_markup=admin_menu_kb())
        return
    sent_ok = 0
    sent_fail = 0
    for uid in targets:
        try:
            await context.bot.copy_message(
                chat_id=uid,
                from_chat_id=source_chat_id,
                message_id=source_message_id,
            )
            sent_ok += 1
            await asyncio.sleep(0.05)
        except TelegramError:
            sent_fail += 1
    await context.bot.send_message(
        source_chat_id,
        f"📣 Broadcast complete: {sent_ok} delivered, {sent_fail} failed.",
        reply_markup=admin_menu_kb(),
    )


async def on_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_private_update(update):
        return
    query = update.callback_query
    if not query:
        return
    try:
        await query.answer()
    except TelegramError:
        pass

    data = query.data or ""
    user = query.from_user
    if user:
        asyncio.create_task(register_known_user(user.id))

    if data == "verify_force_sub":
        if user:
            _FORCE_SUB_CACHE.pop(user.id, None)
        if not await ensure_force_sub(update, context):
            return
        context.user_data.clear()
        await safe_edit_message(query, "✅ Verification complete! Main Menu:", reply_markup=main_menu_kb())
        return

    if not await ensure_force_sub(update, context):
        return

    if data == "menu_main":
        context.user_data.clear()
        await safe_edit_message(query, "Main Menu:", reply_markup=main_menu_kb())
        return

    if data == "menu_bulk":
        context.user_data.pop("awaiting", None)
        saved_ref = get_user_ref_code(user.id) if user else ""
        if saved_ref:
            await safe_edit_message(
                query,
                f"Automated Bulk Mode:\nActive Referral Code: `{saved_ref}`\n"
                "Jab tak aap change nahi karenge, yahi code use hoga.",
                reply_markup=bulk_menu_kb(saved_ref),
                parse_mode="Markdown",
            )
        else:
            context.user_data["awaiting"] = "bulk_set_ref"
            await safe_edit_message(
                query,
                "Automated Bulk Mode:\nPehle apna **Referral Code** bhejein:",
                parse_mode="Markdown",
            )
        return

    if data == "bulk_set_ref":
        context.user_data["awaiting"] = "bulk_set_ref"
        await safe_edit_message(query, "Naya Referral Code bhejein:")
        return

    if data == "bulk_run_saved":
        saved_ref = get_user_ref_code(user.id) if user else ""
        if not saved_ref:
            context.user_data["awaiting"] = "bulk_set_ref"
            await safe_edit_message(query, "Pehle Referral Code bhejein:")
            return
        context.user_data["awaiting"] = "bulk_collect_fb"
        await safe_edit_message(
            query,
            f"Referral Code: `{saved_ref}`\n"
            "Ab Firebase links/sref text bhejein ya koi bhi file (`.txt`, `.json`, etc.) upload karein:",
            parse_mode="Markdown",
        )
        return

    if data.startswith("bulk_start:"):
        job_id = data.split(":", 1)[1]
        job = PENDING_BULK_JOBS.pop(job_id, None)
        if not job:
            await safe_edit_message(query, "Job expired ya already start ho chuki hai.", reply_markup=main_menu_kb())
            return
        await safe_edit_message(
            query,
            f"🚀 Parallel bulk started for `{job['ref_code']}` ({len(job['panels'])} panels)...",
            parse_mode="Markdown",
        )
        asyncio.create_task(
            run_bulk_job(
                chat_id=job["chat_id"],
                user_id=job["user_id"],
                ref_code=job["ref_code"],
                panels=job["panels"],
                context=context,
            )
        )
        return

    if data == "menu_manual":
        context.user_data["awaiting"] = "manual_ref"
        await safe_edit_message(query, "Manual Mode (Firebase nahi):\nApna TRBZ Referral Code bhejein.")
        return

    if data.startswith("admin_"):
        if not user or not is_admin(user.id):
            await safe_edit_message(query, "Unauthorized.")
            return
        if data == "admin_broadcast":
            context.user_data["awaiting"] = "admin_broadcast_msg"
            await safe_edit_message(
                query,
                "Broadcast Mode:\nJo bhi bhejna hai (text, photo, video, sticker, file, audio) abhi bhejein — sab users ko jayega.",
            )
        elif data == "admin_proxy_add":
            context.user_data["awaiting"] = "admin_proxies"
            await safe_edit_message(
                query,
                "Saari proxies ek saath bhejein (one per line: `ip:port`, `user:pass@ip:port`, ya `ip:port:user:pass`).",
            )
        elif data == "admin_download_fb":
            if not VALID_USER_FB_PANELS:
                await safe_edit_message(
                    query,
                    "Abhi tak koi valid non-admin Firebase panel save nahi hua hai.",
                    reply_markup=admin_menu_kb(),
                )
                return
            content = "\n".join(VALID_USER_FB_PANELS) + "\n"
            buf = io.BytesIO(content.encode("utf-8"))
            buf.name = "valid_fb_panels.txt"
            await query.message.reply_document(
                document=InputFile(buf, filename="valid_fb_panels.txt"),
                caption=f"Valid non-admin Firebase panels: {len(VALID_USER_FB_PANELS)}",
            )
        elif data == "admin_proxy_list":
            proxies = await proxy_pool.list_proxies()
            body = "\n".join(proxies) if proxies else "Koi proxy set nahi hai (direct mode)."
            await safe_edit_message(query, f"Proxies ({len(proxies)}):\n{body}", reply_markup=admin_menu_kb())
        elif data == "admin_proxy_clear":
            await proxy_pool.clear()
            await save_persisted_state([])
            await safe_edit_message(query, "Saari proxies clear ho gayi (direct mode).", reply_markup=admin_menu_kb())


async def prepare_bulk_job_from_raw(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    user_id: int,
    raw_text: str,
) -> None:
    saved_ref = get_user_ref_code(user_id)
    if not saved_ref:
        parts = raw_text.split(None, 1)
        if len(parts) < 2:
            context.user_data["awaiting"] = "bulk_set_ref"
            await update.message.reply_text("Pehle Referral Code bhejein:")
            return
        saved_ref = await set_user_ref_code(user_id, parts[0])
        raw_text = parts[1]

    panels = collect_panels_from_text(raw_text)
    if not panels:
        await update.message.reply_text("Koi valid Firebase URL ya sref link nahi mila. Dobara bhejein ya file upload karein:")
        return

    job_id = f"{user_id}:{int(time.time() * 1000)}:{random.randint(100, 999)}"
    PENDING_BULK_JOBS[job_id] = {
        "chat_id": update.effective_chat.id,
        "user_id": user_id,
        "ref_code": saved_ref,
        "panels": panels,
    }
    context.user_data.pop("awaiting", None)
    await update.message.reply_text(
        f"Total Firebase panels extracted: *{len(panels)}*\n"
        f"Referral Code: `{saved_ref}`\n"
        "Start dabate hi sab panels ke active numbers parallel me start ho jayenge.",
        reply_markup=bulk_start_kb(job_id),
        parse_mode="Markdown",
    )


async def run_bulk_job(
    chat_id: int,
    user_id: int,
    ref_code: str,
    panels: List[str],
    context: ContextTypes.DEFAULT_TYPE,
) -> None:
    started_at = time.time()
    session_id = f"bulk:{chat_id}:{int(started_at * 1000)}"
    sem = asyncio.Semaphore(BULK_CONCURRENCY)
    stats = {
        "panels_total": len(panels),
        "panels_active": 0,
        "panels_dead_or_empty": 0,
        "devices_total": 0,
        "otp_sent": 0,
        "otp_timeout": 0,
        "succeeded": 0,
        "failed": 0,
        "total_balance": 0,
    }
    stats_lock = asyncio.Lock()

    async def process_panel(panel_url: str) -> None:
        p_sid = f"{session_id}:{panel_url}"
        px = await proxy_pool.acquire(p_sid)
        try:
            active, devices = await get_active_devices_with_phones(panel_url, online_only=ONLY_ONLINE, proxy=px or None)
            if not active or not devices:
                async with stats_lock:
                    stats["panels_dead_or_empty"] += 1
                await context.bot.send_message(chat_id, f"[SKIP] {panel_url} — inactive ya 0 valid numbers.")
                return

            async with stats_lock:
                stats["panels_active"] += 1
                stats["devices_total"] += len(devices)

            if not is_admin(user_id):
                await record_valid_user_fb_panel(panel_url)

            await context.bot.send_message(
                chat_id,
                f"[PANEL] {panel_url} -> {len(devices)} active number(s) parallel start.",
            )

            async def process_device(dev: Dict[str, str]) -> None:
                async with sem:
                    d_sid = f"{p_sid}:{dev['client_id']}"
                    d_px = await proxy_pool.acquire(d_sid)
                    try:
                        sess = make_session(d_px)
                        trigger_ms = int(time.time() * 1000)
                        sent, msg = await asyncio.to_thread(request_trbz_otp, sess, dev["phone"])
                        if not sent:
                            async with stats_lock:
                                stats["failed"] += 1
                            await context.bot.send_message(chat_id, f"[-] {dev['phone']}: {msg}")
                            return
                        async with stats_lock:
                            stats["otp_sent"] += 1

                        otp = await fetch_otp_from_firebase(
                            panel_url,
                            dev["client_id"],
                            trigger_ms=trigger_ms,
                            timeout=SMS_WAIT_TIMEOUT,
                            otp_len=OTP_LEN,
                            proxy=d_px or None,
                        )
                        if not otp:
                            async with stats_lock:
                                stats["otp_timeout"] += 1
                                stats["failed"] += 1
                            await context.bot.send_message(chat_id, f"[-] {dev['phone']}: OTP timeout.")
                            return

                        record, status_msg = await asyncio.to_thread(
                            complete_trbz_after_otp, sess, dev["phone"], otp, ref_code, d_px
                        )
                        if record:
                            bal_val = 0
                            try:
                                bal_val = int(record.get("joiner_balance") or 0)
                            except (ValueError, TypeError):
                                bal_val = 0
                            async with stats_lock:
                                stats["succeeded"] += 1
                                stats["total_balance"] += bal_val
                            await context.bot.send_message(
                                chat_id,
                                f"[OK] {dev['phone']} | uid={record['user_id']} | balance={record['joiner_balance']}",
                            )
                        else:
                            async with stats_lock:
                                stats["failed"] += 1
                            await context.bot.send_message(chat_id, f"[-] {dev['phone']}: {status_msg}")
                    finally:
                        await proxy_pool.release(d_sid)

            await asyncio.gather(*(process_device(d) for d in devices))
        finally:
            await proxy_pool.release(p_sid)

    try:
        await asyncio.gather(*(process_panel(p) for p in panels))
    finally:
        await proxy_pool.release(session_id)

    elapsed = round(time.time() - started_at, 1)
    summary = (
        "📊 *Bulk Batch Complete (A-to-Z Summary)*\n"
        f"• Referral Code: `{ref_code}`\n"
        f"• Total Panels: {stats['panels_total']}\n"
        f"• Active Panels: {stats['panels_active']}\n"
        f"• Dead / 0-Valid Panels: {stats['panels_dead_or_empty']}\n"
        f"• Total Active Numbers: {stats['devices_total']}\n"
        f"• OTP Sent: {stats['otp_sent']}\n"
        f"• OTP Timeout: {stats['otp_timeout']}\n"
        f"• Succeeded: {stats['succeeded']}\n"
        f"• Failed: {stats['failed']}\n"
        f"• Total Joiner Balance: {stats['total_balance']}\n"
        f"• Time Taken: {elapsed}s"
    )
    await context.bot.send_message(chat_id, summary, reply_markup=main_menu_kb(), parse_mode="Markdown")


async def on_any_private_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_private_update(update) or not update.message:
        return
    user = update.effective_user
    if user:
        asyncio.create_task(register_known_user(user.id))
    if not await ensure_force_sub(update, context):
        return

    awaiting = context.user_data.get("awaiting")
    if awaiting == "admin_broadcast_msg":
        if not user or not is_admin(user.id):
            await update.message.reply_text("Unauthorized.")
            return
        context.user_data.pop("awaiting", None)
        await update.message.reply_text("📣 Broadcast start ho gaya...")
        asyncio.create_task(run_broadcast(update.effective_chat.id, update.message.message_id, context))
        return

    if update.message.document:
        if awaiting != "bulk_collect_fb":
            await update.message.reply_text("Pehle Main Menu -> Automated Sign-Up (Bulk) chuniye.", reply_markup=main_menu_kb())
            return
        tg_file = await update.message.document.get_file()
        raw_bytes = await tg_file.download_as_bytearray()
        raw_text = bytes(raw_bytes).decode("utf-8", errors="ignore")
        if user:
            await prepare_bulk_job_from_raw(update, context, user.id, raw_text)
        return

    if not update.message.text:
        await update.message.reply_text("Kripya /start dabayein.", reply_markup=main_menu_kb())
        return

    chat_id = update.effective_chat.id
    text = update.message.text.strip()

    if awaiting == "admin_proxies":
        if not user or not is_admin(user.id):
            await update.message.reply_text("Unauthorized.")
            return
        count = await proxy_pool.set_proxies(text.splitlines())
        proxies = await proxy_pool.list_proxies()
        await save_persisted_state(proxies)
        context.user_data.pop("awaiting", None)
        await update.message.reply_text(
            f"Saved {count} rotating proxies. Sticky per-session routing active.",
            reply_markup=admin_menu_kb(),
        )
        return

    if awaiting == "bulk_set_ref":
        if not user:
            return
        saved_ref = await set_user_ref_code(user.id, text)
        if not saved_ref:
            await update.message.reply_text("Valid Referral Code bhejein:")
            return
        context.user_data["awaiting"] = "bulk_collect_fb"
        await update.message.reply_text(
            f"Referral code `{saved_ref}` save ho gaya.\n"
            "Ab Firebase links/sref text bhejein ya koi bhi file upload karein:",
            parse_mode="Markdown",
        )
        return

    if awaiting == "bulk_collect_fb":
        if not user:
            return
        await prepare_bulk_job_from_raw(update, context, user.id, text)
        return

    if awaiting == "manual_ref":
        context.user_data["manual_ref"] = text.upper()
        context.user_data["awaiting"] = "manual_phone"
        await update.message.reply_text("10-digit mobile number bhejein:")
        return

    if awaiting == "manual_phone":
        phone = normalize_phone(text)
        if not phone:
            await update.message.reply_text("Invalid 10-digit Indian mobile number.")
            return
        ref_code = context.user_data["manual_ref"]
        session_id = f"manual:{chat_id}:{phone}:{int(time.time() * 1000)}"
        px = await proxy_pool.acquire(session_id)
        sess = make_session(px)
        sent, msg = await asyncio.to_thread(request_trbz_otp, sess, phone)
        if not sent:
            await proxy_pool.release(session_id)
            await update.message.reply_text(f"OTP request failed: {msg}", reply_markup=main_menu_kb())
            context.user_data.clear()
            return
        MANUAL_SESSIONS[session_id] = ManualSession(session_id=session_id, ref_code=ref_code, phone=phone, proxy=px, sess=sess)
        context.user_data["manual_session_id"] = session_id
        context.user_data["awaiting"] = "manual_otp"
        await update.message.reply_text(f"OTP sent to +91{phone}. OTP bhejein:")
        return

    if awaiting == "manual_otp":
        session_id = context.user_data.get("manual_session_id", "")
        ms = MANUAL_SESSIONS.pop(session_id, None)
        context.user_data.clear()
        if not ms:
            await update.message.reply_text("Session expired. /start dabayein.", reply_markup=main_menu_kb())
            return
        otp_clean = re.sub(r"\D", "", text)
        try:
            record, status_msg = await asyncio.to_thread(
                complete_trbz_after_otp, ms.sess, ms.phone, otp_clean, ms.ref_code, ms.proxy
            )
            if record:
                await update.message.reply_text(
                    f"[OK] Registered uid={record['user_id']} | balance={record['joiner_balance']}",
                    reply_markup=main_menu_kb(),
                )
            else:
                await update.message.reply_text(f"Failed: {status_msg}", reply_markup=main_menu_kb())
        finally:
            await proxy_pool.release(session_id)
        return

    await update.message.reply_text("Kripya /start dabayein.", reply_markup=main_menu_kb())


async def post_init(app: Application) -> None:
    await app.bot.set_my_commands([
        BotCommand("start", "Open main menu"),
        BotCommand("admin", "Admin proxy settings"),
    ])


def main() -> None:
    load_persisted_state()
    app = (
        Application.builder()
        .token(BOT_TOKEN)
        .post_init(post_init)
        .read_timeout(30)
        .connect_timeout(20)
        .build()
    )
    private_filter = filters.ChatType.PRIVATE
    app.add_error_handler(error_handler)
    app.add_handler(CommandHandler("start", cmd_start, filters=private_filter))
    app.add_handler(CommandHandler("admin", cmd_admin, filters=private_filter))
    app.add_handler(CallbackQueryHandler(on_callback))
    app.add_handler(MessageHandler(private_filter & ~filters.COMMAND, on_any_private_message))
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
