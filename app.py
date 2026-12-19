# -*- coding: utf-8 -*-
# ==============================================================================
#  XIRUS MODZ BR RANK GLORY — Master Web System & Core Automation
#  Brand: XIRUS MODZ | Mode: Battle Royale (BR Rank Glory) | Architecture: AIOHTTP Web
# ==============================================================================
import os
os.environ["PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION"] = "python"
import asyncio
import base64
try:
    import fcntl
except ImportError:
    fcntl = None
import gzip
import hashlib
import hmac
import inspect
import itertools
import json
import os
import random
import re
import secrets
import socket
import ssl
import string
import struct
import sys
import time
import traceback
import uuid
import warnings
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, List, Optional, Tuple

if sys.platform == "win32":
    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
else:
    try:
        import resource
        _soft_fd, _hard_fd = resource.getrlimit(resource.RLIMIT_NOFILE)
        _target_fd = min(65535, _hard_fd) if _hard_fd and _hard_fd > 0 else 65535
        if _soft_fd < _target_fd:
            resource.setrlimit(resource.RLIMIT_NOFILE, (_target_fd, _hard_fd))
    except Exception:
        pass
    try:
        import uvloop
        uvloop.install()
    except Exception:
        pass

warnings.filterwarnings("ignore")
try:
    import urllib3
    urllib3.disable_warnings()
except Exception:
    pass

import aiohttp
import aiohttp.web
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
import httpx
from protobuf_decoder.protobuf_decoder import Parser

import CGUFF_pb2
import CGUTeam_pb2
import thunderFF_pb2
import StartMatch_pb2
import reqClan_pb2
import infoClan_pb2
from message_ids import MESSAGE_ID_TO_NAME
from guest_generator import AccountGenerator, build_login_and_data_payloads
from cluster_router import cluster_router

# ==================== CONFIGURATION ====================
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
WEB_HOST = "0.0.0.0"
WEB_PORT = int(os.environ.get("PORT", 25573))
_INSTANCE_ID = uuid.uuid4().hex[:12]

ACCOUNTS_FILE = os.path.join(CURRENT_DIR, "accounts.json")
TOKEN_CACHE_FILE = os.path.join(CURRENT_DIR, "token_cache.json")
DEVICES_FILE = os.path.join(CURRENT_DIR, "devices.json")
GLORY_FILE = os.path.join(CURRENT_DIR, "glory.json")
CLAN_HISTORY_FILE = os.path.join(CURRENT_DIR, "clan_history.json")
LAUNCH_HISTORY_FILE = os.path.join(CURRENT_DIR, "launch_history.json")
USERS_FILE = os.path.join(CURRENT_DIR, "users.json")
COUPONS_FILE = os.path.join(CURRENT_DIR, "coupons.json")
NOTICES_FILE = os.path.join(CURRENT_DIR, "notices.json")
API_KEYS_FILE = os.path.join(CURRENT_DIR, "api_keys.json")
TEAMS_DIR = os.path.join(CURRENT_DIR, "teams")
BIO_PREFIX_FILE = os.path.join(CURRENT_DIR, "bio_prefix.json")
GUILD_QUEUE_FILE = os.path.join(CURRENT_DIR, "guild_queue.json")
GUILD_CONCURRENT_FILE = os.path.join(CURRENT_DIR, "guild_concurrent.json")
WEB_AUTH_FILE = os.path.join(CURRENT_DIR, "web_auth.json")
TEMPLATES_DIR = os.path.join(CURRENT_DIR, "templates")
ASSETS_DIR = os.path.join(CURRENT_DIR, "assets")

os.makedirs(TEAMS_DIR, exist_ok=True)
os.makedirs(TEMPLATES_DIR, exist_ok=True)
os.makedirs(ASSETS_DIR, exist_ok=True)

TOKEN_CACHE_TTL = 21600
DEFAULT_USERNAME = os.environ.get("DEFAULT_USERNAME", "XIRUS MODZ")
GROUP_FAIL_RETRY_DELAY = 7.0
TEAM_NOT_FULL_RELOGIN_SEC = 20.0
UDP_BLIP_IDLE_TIMEOUT = 45.0
DEFAULT_BIO_PREFIX = os.environ.get("DEFAULT_BIO_PREFIX", "[FF0000]XIRUS MODZ")
DEFAULT_GUEST_PREFIX = "XIRUS MODZ"
_SUPERSCRIPT_DIGITS = "¹²³⁴⁵⁶⁷⁸⁹⁰"


def _generate_xirus_guest_name() -> str:
    """Generate XIRUS MODZ guest nickname where ONLY superscript digits ¹²³⁴⁵⁶⁷⁸⁹⁰ change."""
    d1 = random.choice(_SUPERSCRIPT_DIGITS)
    d2 = random.choice(_SUPERSCRIPT_DIGITS)
    d3 = random.choice(_SUPERSCRIPT_DIGITS)
    pat = random.choice((0, 1, 2))
    if pat == 0:
        return f"xɪʀᴜꜱ{d1}{d2}ᴍᴏᴅᴢ{d3}"
    if pat == 1:
        return f"xɪʀᴜꜱ{d1}ᴍᴏᴅᴢ{d2}{d3}"
    return f"{d1}xɪʀᴜꜱ{d2}ᴍᴏᴅᴢ{d3}"



def _load_launch_history() -> list:
    try:
        with open(LAUNCH_HISTORY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _save_launch_history(rows: list):
    try:
        tmp = LAUNCH_HISTORY_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(rows[-500:], f, ensure_ascii=False, separators=(",", ":"))
        os.replace(tmp, LAUNCH_HISTORY_FILE)
    except Exception:
        pass

# Battle Royale Configuration (Strictly BR Mode)
BR_MODE_ID = 1
BR_MAP_ID = 1

TEAM_MODE = True
TEAM_SIZE = 4
TEAM_BOTS = 4
START_MATCH_INTERVAL = 0.15
NEW_MATCH_DELAY = 0.05
MAX_MATCH_DURATION = 1500
MATCH_IDLE_TIMEOUT = 25.0

# Capacity: 250 concurrent per member, 1 squad, 2000 matches total
MAX_CONCURRENT_PER_MEMBER = 250
MAX_CONCURRENT_SQUAD = 1
MAX_CONCURRENT_MATCHES = 2000

TEAM_PEER_WAIT_TIMEOUT = 5.0
TEAM_CREATE_WAIT = 0.2
TEAM_INVITE_CYCLE_WAIT = 0.2
TEAM_INVITE_MAX_TIME = 30.0
TEAM_HEARTBEAT_INTERVAL = 0.8
TEAM_IDLE_ITERS_TEAM = 120
TEAM_MEMBER_START_DELAY = 0.15
TEAM_FINAL_WAIT = 0.1
TEAM_READY_DELAY = 0.1

# AES & Keystreams
def _unwrap_aes_cfg():
    import hashlib as _hl, hmac as _hm, zlib as _zl
    from Crypto.Cipher import AES as _AE
    _sa = bytes((139, 25, 228, 113, 3, 200, 93, 162, 71, 144, 30, 191, 100, 58, 213, 12))
    _sb = bytes((47, 122, 145, 68, 189, 8, 230, 83, 193, 23, 136, 110, 169, 48, 245, 114))
    _mk = _hl.pbkdf2_hmac("sha256", _sa, _sb, 23, dklen=48)
    _wk, _wi, _mk2 = _mk[:16], _mk[16:32], _mk[32:48]
    _om = _hl.sha256(_wi + _sa).digest() + _hl.sha256(_sb + _wk).digest()
    _enc = bytes((14, 165, 252, 210, 84, 117, 244, 12, 172, 16, 77, 151, 82, 252, 14, 169, 168, 93, 37, 163, 254, 221, 255, 39)) + bytes((117, 251, 58, 181, 124, 51, 61, 174, 62, 69, 18, 192, 239, 67, 91, 159, 89, 254, 120, 167, 238, 254, 62, 196))
    _p = _AE.new(_wk, _AE.MODE_CBC, _wi).decrypt(bytes(b ^ _om[i % len(_om)] for i, b in enumerate(_enc)))
    _ks = _hm.new(_mk2, _sb + _sa, _hl.sha512).digest()
    _l4 = _zl.decompress(bytes(b ^ _ks[i % len(_ks)] for i, b in enumerate(_p[1:1 + _p[0]])))
    _pm = (19, 3, 27, 8, 14, 30, 1, 22, 11, 25, 6, 17, 0, 29, 13, 24, 5, 20, 9, 31, 15, 2, 26, 12, 28, 7, 18, 4, 21, 10, 16, 23)
    _out = bytearray(32)
    for i, pos in enumerate(_pm):
        v = _l4[i] ^ ((i * 29 + 17) & 0xFF)
        r = (i * 3 + 5) & 7
        _out[pos] = ((v >> r) | (v << (8 - r))) & 0xFF
    return bytes(_out[:16]), bytes(_out[16:])

AES_KEY, AES_IV = _unwrap_aes_cfg()
del _unwrap_aes_cfg
KEYSTREAM = bytes([
    0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37, 0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37,
    0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37, 0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30
])

HEX_KEY = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"
API_KEY = HEX_KEY.encode()

REGION_LANG = {
    "ME": "ar", "IND": "hi", "ID": "id", "VN": "vi", "TH": "th", "BD": "bn",
    "PK": "ur", "TW": "zh", "RU": "ru", "SAC": "es", "BR": "pt", "NA": "en",
    "SG": "en", "US": "en"
}

REGION_CLIENT_URLS = {
    "IND": "https://clientbp.freefireind.in",
    "BR": "https://client.us.freefiremobile.com",
    "US": "https://client.us.freefiremobile.com",
    "NA": "https://client.us.freefiremobile.com",
    "SAC": "https://client.us.freefiremobile.com",
    "SG": "https://client.us.freefiremobile.com",
}


def _default_client_url(region: str = "BD") -> str:
    return REGION_CLIENT_URLS.get(str(region or "BD").upper(), "https://clientbp.ppmainecoonghj.com")


def _normalize_server_url(url: Optional[str], region: str = "BD") -> str:
    reg = str(region or "BD").upper()
    u = str(url or "").strip().rstrip("/")
    if reg == "IND":
        if not u or "client.ind.freefiremobile.com" in u or "ppmainecoonghj.com" in u:
            return "https://clientbp.freefireind.in"
    return u or _default_client_url(reg)


_sessions: Dict[str, dict] = {}
_team_states: Dict[str, dict] = {}
_global_match_counter: Dict[str, int] = {}
_global_match_lock = asyncio.Lock()


# ==================== TERMINAL OUTPUT & LOGGING ====================
class Colors:
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    BLUE = "\033[94m"
    MAGENTA = "\033[95m"
    CYAN = "\033[96m"
    WHITE = "\033[97m"
    RESET = "\033[0m"


def print_colored(text: str, color: str = Colors.WHITE):
    print(f"{color}{text}{Colors.RESET}", flush=True)


def print_success(text: str):
    print_colored(f"[XIRUS MODZ OK] {text}", Colors.GREEN)


def print_error(text: str):
    print_colored(f"[XIRUS MODZ ERR] {text}", Colors.RED)


def print_warning(text: str):
    print_colored(f"[XIRUS MODZ WARN] {text}", Colors.YELLOW)


def print_info(text: str):
    print_colored(f"[XIRUS MODZ INFO] {text}", Colors.CYAN)


# ==================== GROUP TIMER STORAGE (early definition for BotState) ====================
def load_group_timers() -> dict:
    try:
        timer_file = os.path.join(CURRENT_DIR, "group_timers.json")
        if os.path.exists(timer_file):
            with open(timer_file, "r", encoding="utf-8") as f:
                d = json.load(f)
            return d if isinstance(d, dict) else {}
    except Exception:
        pass
    return {}


def save_group_timers(timers: dict):
    try:
        tmp = os.path.join(CURRENT_DIR, "group_timers.json") + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(timers, f, ensure_ascii=False, indent=2)
        os.replace(tmp, os.path.join(CURRENT_DIR, "group_timers.json"))
    except Exception:
        pass


def load_guild_queue() -> list:
    try:
        if os.path.exists(GUILD_QUEUE_FILE):
            with open(GUILD_QUEUE_FILE, "r", encoding="utf-8") as f:
                d = json.load(f)
            return d if isinstance(d, list) else []
    except Exception:
        pass
    return []


def save_guild_queue(queue: list):
    try:
        tmp = GUILD_QUEUE_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(queue[-200:], f, ensure_ascii=False, indent=2)
        os.replace(tmp, GUILD_QUEUE_FILE)
    except Exception:
        pass


def load_max_concurrent_guilds() -> int:
    try:
        if os.path.exists(GUILD_CONCURRENT_FILE):
            with open(GUILD_CONCURRENT_FILE, "r", encoding="utf-8") as f:
                d = json.load(f)
            val = int(d.get("max_concurrent_guilds", 5) or 5)
            return max(1, val)
    except Exception:
        pass
    try:
        env_v = int(os.environ.get("MAX_CONCURRENT_GUILDS", "5") or 5)
        return max(1, env_v)
    except Exception:
        return 5


def save_max_concurrent_guilds(val: int):
    try:
        tmp = GUILD_CONCURRENT_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"max_concurrent_guilds": max(1, int(val))}, f, ensure_ascii=False, indent=2)
        os.replace(tmp, GUILD_CONCURRENT_FILE)
    except Exception:
        pass


# ==================== BOT STATE ====================
class BotState:
    def __init__(self):
        self.accounts: Dict[str, dict] = {}
        self.account_credentials: Dict[str, dict] = {}
        self.account_workers: Dict[str, asyncio.Task] = {}
        self.auth_to_game_id: Dict[str, str] = {}
        self.game_to_auth_id: Dict[str, str] = {}
        self.writers: Dict[str, list] = {}
        self.logs: List[dict] = []
        self.request_logs: List[dict] = []
        self.launch_requests: List[dict] = _load_launch_history()
        self.day_key = datetime.now().strftime("%Y-%m-%d")
        self.launches_today = 0
        self.matches_completed_today = 0
        self.matches_started_today = 0
        self.total_matches = 0
        self.matches_started = 0
        self.total_exp_gained = 0
        self.create_progress: List[str] = []
        self.creating = False
        self.create_meta: Dict[str, Any] = {
            "active": False,
            "step": 0,
            "done": 0,
            "total": 4,
            "region": "BD",
            "clan_id": "",
            "started_at": 0.0,
            "stage_text": "Idle",
        }
        self.start_time = time.time()
        self.paused: set = set()
        self.on_match_complete_cb = None
        self.group_timers: Dict[str, dict] = load_group_timers()
        self.max_concurrent_guilds: int = load_max_concurrent_guilds()
        self.guild_queue: List[dict] = load_guild_queue()
        self.running_guilds: Dict[str, dict] = {}
        self._queue_lock = asyncio.Lock()
        self._api_key_lock = asyncio.Lock()
        self._timer_tasks: Dict[str, asyncio.Task] = {}
        self.guild_join_feedback: Dict[str, dict] = {}

    def record_join_feedback(self, clan_id: str, ok: bool, err: str = "", reset: bool = False):
        cid = str(clan_id or "").strip()
        if not cid or not cid.isdigit():
            return
        if reset or cid not in self.guild_join_feedback:
            self.guild_join_feedback[cid] = {"ok": 0, "fail": 0, "errors": [], "updated_at": time.time()}
        rec = self.guild_join_feedback[cid]
        rec["updated_at"] = time.time()
        if ok:
            rec["ok"] = int(rec.get("ok", 0)) + 1
            # Clear transient network/timeout errors once a request succeeds
            rec["errors"] = [e for e in (rec.get("errors") or []) if br_engine._clan_is_permanent_err(e)]
        else:
            rec["fail"] = int(rec.get("fail", 0)) + 1
            err_clean = str(err or "").strip()
            if err_clean and err_clean not in rec["errors"]:
                rec["errors"].append(err_clean)

    def log(self, msg: str, level: str = "info"):
        try:
            text = str(msg)
            # Keep Match # numbering strictly cumulative (all matches started) even after reconnects
            if "[MATCH FOUND]" in text and "| Match #" in text:
                m_mf = re.search(r"\[MATCH FOUND\]\s+(\d+)\b.*?\|\s+Match #(\d+)\s+\((\d+/\d+)\)", text)
                if m_mf:
                    _mf_uid = m_mf.group(1)
                    _cum_disp = int(_BOT_TOTAL_STARTED.get(_mf_uid, 0))
                    if _cum_disp > int(m_mf.group(2)):
                        text = text.replace(f"| Match #{m_mf.group(2)} ", f"| Match #{_cum_disp} ", 1)
            t = datetime.now().strftime("%H:%M:%S")
            self.logs.append({"t": time.time(), "time": t, "message": text, "level": level})
            if len(self.logs) > 600:
                self.logs = self.logs[-600:]
            if "rejected join:" in text:
                m = re.search(r"Guild\s+(\d+)\s+rejected join:\s*(.+)$", text)
                if m:
                    self.record_join_feedback(m.group(1), False, m.group(2))
            elif "Joined / requested Guild" in text:
                m = re.search(r"Guild\s+(\d+)", text)
                if m:
                    self.record_join_feedback(m.group(1), True)
            lvl = (level or "info").lower()
            color = Colors.CYAN if lvl == "info" else (Colors.GREEN if lvl in ("success", "ok") else (Colors.RED if lvl == "error" else Colors.YELLOW))
            print_colored(f"[{t}] [XIRUS MODZ-{lvl.upper()}] {text}", color)
        except Exception:
            pass

    def _roll_daily_counters(self):
        today = datetime.now().strftime("%Y-%m-%d")
        if today != self.day_key:
            self.day_key = today
            self.launches_today = 0
            self.matches_completed_today = 0
            self.matches_started_today = 0

    def record_launch(self, guild_id: str, count: int, region: str):
        self._roll_daily_counters()
        self.launches_today += 1
        self.log(f"[LAUNCH] Guild {guild_id} queued ({count} bots, {region})", "success")

    def record_request(self, method: str, path: str, source: str, status: int, duration_ms: int):
        self.request_logs.append({
            "t": time.time(),
            "time": datetime.now().strftime("%H:%M:%S"),
            "method": method,
            "path": path,
            "source": source,
            "status": int(status),
            "duration_ms": int(duration_ms),
        })
        if len(self.request_logs) > 400:
            self.request_logs = self.request_logs[-400:]

    def record_launch_request(self, guild_id: str, count: int, region: str, response: dict, source: str = "api"):
        now = datetime.now()
        self.launch_requests.append({
            "t": time.time(),
            "time": now.strftime("%H:%M:%S"),
            "date": now.strftime("%Y-%m-%d"),
            "date_time": now.strftime("%m-%d-%Y %H:%M:%S"),
            "method": "POST",
            "path": "/api/v1/launch",
            "source": "web" if source == "web" else "api",
            "status": 200,
            "duration_ms": 0,
            "guild_id": str(guild_id),
            "count": int(count),
            "region": str(region),
            "response": response,
            "kind": "request",
        })
        if len(self.launch_requests) > 500:
            self.launch_requests = self.launch_requests[-500:]
        _save_launch_history(self.launch_requests)

    def _resolve_uid(self, uid: Any) -> str:
        s = str(uid)
        if s in self.accounts:
            return s
        mapped = self.auth_to_game_id.get(s)
        if mapped and mapped in self.accounts:
            return mapped
        mapped2 = self.game_to_auth_id.get(s)
        if mapped2 and mapped2 in self.accounts:
            return mapped2
        return mapped or s

    def get_account(self, uid: Any) -> dict:
        if not uid:
            return {}
        return self.accounts.get(self._resolve_uid(uid), {})

    def register_account(self, uid, nickname, region="BD", level=1, exp=0,
                         likes=0, token=None, auth_uid=None, group_id=None, clan_id=None):
        uid = str(uid)
        auth_s = str(auth_uid) if auth_uid else None
        existing = dict(self.accounts.get(uid, {}))
        if auth_s and auth_s != uid and auth_s in self.accounts:
            old_rec = self.accounts.pop(auth_s)
            for k, v in old_rec.items():
                existing.setdefault(k, v)
        if auth_s:
            self.auth_to_game_id[auth_s] = uid
            self.game_to_auth_id[uid] = auth_s
            if auth_s in self.paused:
                self.paused.add(uid)
        prev_status = existing.get("status")
        cur_status = prev_status if prev_status in ("PAUSED", "IN_MATCH", "SEARCHING", "IN_TEAM") else "ONLINE"
        self.accounts[uid] = {
            "uid": uid,
            "account_id": uid,
            "nickname": nickname,
            "region": region,
            "level": level,
            "exp": exp,
            "likes": likes,
            "token": token or existing.get("token"),
            "auth_uid": auth_s or existing.get("auth_uid"),
            "group_id": group_id or existing.get("group_id"),
            "clan_id": clan_id or existing.get("clan_id"),
            "status": cur_status,
            "current_exp": exp,
            "initial_exp": existing.get("initial_exp", exp),
            "gained_exp": existing.get("gained_exp", 0),
            "matches": existing.get("matches", 0),
            "matches_played": existing.get("matches", 0),
            "matches_started": max(int(existing.get("matches_started", 0) or 0), int(_BOT_TOTAL_STARTED.get(uid, 0) or 0)),
            "active_matches": max(int(existing.get("active_matches", 0) or 0), int((getattr(br_engine, "_match_counters", {}) or {}).get(uid, 0) or 0)) if "br_engine" in globals() else existing.get("active_matches", 0),
            "last_match_time": existing.get("last_match_time", "Ready"),
            "is_paused": (cur_status == "PAUSED"),
            "updated_at": time.time(),
        }

    def update_status(self, uid, status, matches=None):
        key = self._resolve_uid(uid)
        if key in self.accounts:
            self.accounts[key]["status"] = status
            if matches is not None:
                self.accounts[key]["active_matches"] = int(matches)
            self.accounts[key]["is_paused"] = (status == "PAUSED")
            self.accounts[key]["updated_at"] = time.time()

    def update_exp(self, uid, exp, level=None):
        key = self._resolve_uid(uid)
        if key in self.accounts:
            a = self.accounts[key]
            old = a.get("current_exp", 0)
            if exp > old:
                diff = exp - old
                a["gained_exp"] = a.get("gained_exp", 0) + diff
                self.total_exp_gained += diff
            a["current_exp"] = exp
            a["exp"] = exp
            if level:
                a["level"] = level
            a["updated_at"] = time.time()

    def increment_match(self, uid):
        self._roll_daily_counters()
        self.total_matches += 1
        self.matches_completed_today += 1
        key = self._resolve_uid(uid)
        if key in self.accounts:
            m = self.accounts[key].get("matches", 0) + 1
            self.accounts[key]["matches"] = m
            self.accounts[key]["matches_played"] = m
            self.accounts[key]["last_match_time"] = datetime.now().strftime("%H:%M:%S")
            self.accounts[key]["updated_at"] = time.time()

    def increment_match_started(self):
        self._roll_daily_counters()
        self.matches_started += 1
        self.matches_started_today += 1

    def is_paused(self, uid: str) -> bool:
        s = str(uid)
        key = self._resolve_uid(s)
        alt = self.game_to_auth_id.get(key)
        return (s in self.paused) or (key in self.paused) or (bool(alt) and alt in self.paused)

    def toggle_pause(self, uid: str, state: Optional[bool] = None) -> bool:
        s = str(uid)
        key = self._resolve_uid(s)
        alt = self.game_to_auth_id.get(key)
        if state is None:
            state = not self.is_paused(s)
        targets = {x for x in (s, key, alt) if x}
        if state:
            self.paused.update(targets)
            self.update_status(key, "PAUSED")
        else:
            self.paused.difference_update(targets)
            self.update_status(key, "ONLINE")
        return state

    def register_writer(self, uid, w):
        self.writers.setdefault(str(uid), []).append(w)

    def unregister_writer(self, uid, w):
        try:
            self.writers.get(str(uid), []).remove(w)
        except Exception:
            pass

    def close_writers_for_account(self, uid):
        for w in list(self.writers.get(str(uid), [])):
            try:
                w.close()
            except Exception:
                pass
        self.writers[str(uid)] = []


bot_state = BotState()

import br_engine
from squad_pool import SquadWorkerPool
br_engine.set_bot_state(bot_state)
squad_pool = SquadWorkerPool()

# Track intentionally stopped / permanently banned UIDs, cumulative started matches, and single-worker tokens
_INTENTIONALLY_STOPPED_UIDS: set = set()
_BANNED_UIDS: set = set()
_SQUAD_LAST_FULL_AT: Dict[str, float] = {}
_SQUAD_LAST_RELOGIN_AT: Dict[str, float] = {}
_SQUAD_LAST_MATCH_TOTAL: Dict[str, int] = {}
_BOT_REVIVE_COOLDOWN: Dict[str, float] = {}
_BOT_TOTAL_STARTED: Dict[str, int] = {}
_ACTIVE_WORKER_TOKEN: Dict[str, str] = {}


def _mark_uids_stopped(uids):
    for u in (uids or ()):
        s = str(u or "").strip()
        if s:
            _INTENTIONALLY_STOPPED_UIDS.add(s)
            _ACTIVE_WORKER_TOKEN.pop(s, None)


def _clear_uids_stopped(uids):
    for u in (uids or ()):
        s = str(u or "").strip()
        if s:
            _INTENTIONALLY_STOPPED_UIDS.discard(s)
            _BANNED_UIDS.discard(s)


def _cleanup_stale_match_counters(keys, reset_cumulative: bool = True):
    try:
        mc = getattr(br_engine, "_match_counters", None)
        if isinstance(mc, dict):
            for k in (keys or ()):
                if k:
                    mc.pop(str(k), None)
        if reset_cumulative:
            for k in (keys or ()):
                if k:
                    _BOT_TOTAL_STARTED.pop(str(k), None)
    except Exception:
        pass


def _next_cumulative_match_no(uid_key: str) -> int:
    k = str(uid_key or "").strip()
    if not k:
        return 1
    nxt = int(_BOT_TOTAL_STARTED.get(k, 0)) + 1
    _BOT_TOTAL_STARTED[k] = nxt
    try:
        resolved = bot_state._resolve_uid(k)
        if resolved in bot_state.accounts:
            bot_state.accounts[resolved]["matches_started"] = nxt
    except Exception:
        pass
    return nxt


def _spawn_single_direct_worker(uid_s: str, password: str, region: str, clan_id: str, group_id: str) -> Optional[asyncio.Task]:
    """Guarantee at most ONE direct asyncio worker task per UID (eliminates duplicate-login TCP kick loops)."""
    u = str(uid_s or "").strip()
    if not u or not password:
        return None
    existing = bot_state.account_workers.get(u)
    if existing is not None and not existing.done():
        return existing
    tok = uuid.uuid4().hex
    _ACTIVE_WORKER_TOKEN[u] = tok
    _clear_uids_stopped((u,))
    task = asyncio.create_task(br_engine.account_loop_guest(
        u, password, region_override=region, clan_override=clan_id, group_id=group_id
    ))
    setattr(task, "_xirus_tok", tok)
    _attach_worker_queue_hook(task)
    bot_state.account_workers[u] = task
    return task


# ==================== XIRUS MODZ RUNTIME HOOKS (ONLY IN app.py) ====================
def _install_xirus_runtime_hooks():
    """Hook br_engine & guest_generator in memory without modifying any other file."""
    # 1. Brand terminal prefix in br_engine
    try:
        def _xirus_pb(tag, t, color=br_engine.Colors.WHITE):
            try:
                if not isinstance(br_engine.bot_state, br_engine._StubState):
                    return
                t_str = datetime.now().strftime("%H:%M:%S")
                print(f"{color}[{t_str}] [XIRUS MODZ{tag}] {t}{br_engine.Colors.RESET}", flush=True)
            except Exception:
                pass
        br_engine._pb = _xirus_pb
    except Exception:
        pass

    # 2. Retry group after 7s on group fail (instant on 20s auto-relogin); keep UDP blip tolerance high
    try:
        if float(getattr(br_engine, "MATCH_IDLE_TIMEOUT", 25.0) or 25.0) < UDP_BLIP_IDLE_TIMEOUT:
            br_engine.MATCH_IDLE_TIMEOUT = UDP_BLIP_IDLE_TIMEOUT
    except Exception:
        pass

    try:
        if not getattr(br_engine, "_xirus_group_retry_patched", False):
            _orig_trigger_restart = br_engine._trigger_squad_restart

            async def _xirus_trigger_squad_restart(ts: dict, reason: str = "Squad restart", relogin: bool = False):
                low = str(reason or "").lower()
                is_auto_relogin = "auto relogin" in low or "watchdog" in low
                is_group_fail = (not is_auto_relogin) and any(
                    k in low for k in (
                        "incomplete squad",
                        "member dropped",
                        "team wait",
                        "create_team",
                        "group fail",
                        "group creation",
                        "invite fail",
                    )
                )
                if is_group_fail:
                    do_wait = False
                    async with ts["lock"]:
                        cur_ep = int(ts.get("epoch", 0))
                        last_ep = int(ts.get("_xirus_retry_epoch", -1))
                        if last_ep != cur_ep:
                            ts["_xirus_retry_epoch"] = cur_ep
                            do_wait = True
                    if do_wait:
                        bot_state.log(
                            f"[XIRUS MODZ] Group failed ({reason}) -> retrying group in {int(GROUP_FAIL_RETRY_DELAY)}s...",
                            "warning",
                        )
                        await asyncio.sleep(GROUP_FAIL_RETRY_DELAY)
                return await _orig_trigger_restart(ts, reason=reason, relogin=relogin)

            br_engine._trigger_squad_restart = _xirus_trigger_squad_restart
            br_engine._xirus_group_retry_patched = True
    except Exception:
        pass

    # 2b. Single-worker token guard on br_engine.account_loop_guest (NEVER spawns duplicate workers!)
    try:
        if not getattr(br_engine, "_xirus_worker_guard_patched", False):
            _orig_account_loop_guest = br_engine.account_loop_guest

            async def _xirus_account_loop_guest(uid, password, region_override=None, clan_override=None, group_id=None):
                uid_s = str(uid or "").strip()
                cur_task = asyncio.current_task()
                my_tok = getattr(cur_task, "_xirus_tok", None)
                if not my_tok:
                    my_tok = uuid.uuid4().hex
                    if cur_task is not None:
                        setattr(cur_task, "_xirus_tok", my_tok)
                    _ACTIVE_WORKER_TOKEN[uid_s] = my_tok

                while True:
                    if _ACTIVE_WORKER_TOKEN.get(uid_s) != my_tok:
                        return
                    if uid_s in _INTENTIONALLY_STOPPED_UIDS or uid_s in _BANNED_UIDS:
                        return
                    try:
                        await _orig_account_loop_guest(
                            uid,
                            password,
                            region_override=region_override,
                            clan_override=clan_override,
                            group_id=group_id,
                        )
                    except asyncio.CancelledError:
                        # Always honor task cancellation cleanly (never revive inside a cancelled task -> zero duplicate workers)
                        raise
                    except Exception as exc:
                        if _ACTIVE_WORKER_TOKEN.get(uid_s) != my_tok or uid_s in _INTENTIONALLY_STOPPED_UIDS:
                            return
                        bot_state.log(
                            f"[XIRUS MODZ] Worker {uid_s} network/runtime error ({exc}) -> reconnecting in 2s...",
                            "warning",
                        )
                        await asyncio.sleep(2.0)
                        continue

                    if _ACTIVE_WORKER_TOKEN.get(uid_s) != my_tok or uid_s in _INTENTIONALLY_STOPPED_UIDS:
                        return
                    live_acc = bot_state.get_account(uid_s)
                    if str(live_acc.get("status") or "").upper() == "ERROR":
                        recent_logs = bot_state.logs[-15:]
                        if any("permanently banned" in str(x.get("message", "")).lower() and uid_s in str(x.get("message", "")) for x in recent_logs):
                            _BANNED_UIDS.add(uid_s)
                            return
                    # If _orig_account_loop_guest returned normally due to internal CancelledError catch, check token before retrying
                    if _ACTIVE_WORKER_TOKEN.get(uid_s) != my_tok or uid_s in _INTENTIONALLY_STOPPED_UIDS:
                        return
                    bot_state.log(
                        f"[XIRUS MODZ] Worker {uid_s} session paused/ended -> reconnecting in 2s...",
                        "warning",
                    )
                    await asyncio.sleep(2.0)

            br_engine.account_loop_guest = _xirus_account_loop_guest
            br_engine._xirus_worker_guard_patched = True
    except Exception:
        pass

    # 2c. Wrap br_engine.play_game: cumulative match numbering (never resets to #1 on reconnect) + 2s internet blip tolerance
    try:
        if not getattr(br_engine, "_xirus_play_game_patched", False):
            _orig_play_game = br_engine.play_game

            async def _xirus_play_game(server_ip_port, thunder, sharma, udp_key, match_code, account_id,
                                       player_region, client_version, key, iv, match_index,
                                       on_match_complete=None, bot_uid=None, remote_mode=False):
                stat_k = str(bot_uid or account_id)
                cum_no = _next_cumulative_match_no(stat_k)
                return await _orig_play_game(
                    server_ip_port, thunder, sharma, udp_key, match_code, account_id,
                    player_region, client_version, key, iv,
                    match_index=cum_no,
                    on_match_complete=on_match_complete,
                    bot_uid=bot_uid,
                    remote_mode=remote_mode,
                )

            br_engine.play_game = _xirus_play_game
            br_engine._xirus_play_game_patched = True
    except Exception:
        pass

    # 3. Patch guest name generation so ONLY superscript digits ¹²³⁴⁵⁶⁷⁸⁹⁰ vary
    try:
        br_engine.GEN_NAME_PREFIX = "xɪʀᴜꜱ"
        br_engine._gen_name = _generate_xirus_guest_name
        if hasattr(br_engine, "_gen_majreg") and not getattr(br_engine, "_xirus_majreg_patched", False):
            _orig_br_majreg = br_engine._gen_majreg
            def _xirus_br_majreg(nick, access_tok, open_id, pwd, host, ob):
                return _orig_br_majreg(_generate_xirus_guest_name(), access_tok, open_id, pwd, host, ob)
            br_engine._gen_majreg = _xirus_br_majreg
            br_engine._xirus_majreg_patched = True
    except Exception:
        pass

    try:
        import guest_generator as _gg_mod
        if not getattr(_gg_mod, "_xirus_name_patched", False):
            _last_xirus_names = []
            _majreg_keys = []
            try:
                _majreg_keys.append((AES_KEY, AES_IV))
            except Exception:
                pass
            _std_k = bytes([89, 103, 38, 116, 99, 37, 68, 69, 117, 104, 54, 37, 90, 99, 94, 56])
            _std_iv = bytes([54, 111, 121, 90, 68, 114, 50, 50, 69, 51, 121, 99, 104, 106, 77, 37])
            if (_std_k, _std_iv) not in _majreg_keys:
                _majreg_keys.append((_std_k, _std_iv))

            def _rewrite_majreg_payload(raw_data):
                if not isinstance(raw_data, (bytes, bytearray)) or len(raw_data) < 32 or (len(raw_data) % 16) != 0:
                    return raw_data, None
                raw_b = bytes(raw_data)
                for _k, _iv in _majreg_keys:
                    try:
                        dec = unpad(AES.new(_k, AES.MODE_CBC, _iv).decrypt(raw_b), AES.block_size)
                        if len(dec) < 4 or dec[0] != 0x0A:
                            continue
                        str_len, pos = decode_varint(dec, 1)
                        if str_len is None or str_len <= 0 or str_len > 64 or pos + str_len > len(dec):
                            continue
                        cur_nick = dec[pos:pos + str_len].decode("utf-8", errors="strict")
                        if "xɪʀᴜꜱ" in cur_nick and "ᴍᴏᴅᴢ" in cur_nick:
                            return raw_b, cur_nick
                        new_nick = _generate_xirus_guest_name()
                        nb = new_nick.encode("utf-8")
                        new_dec = b"\x0a" + encode_varint(len(nb)) + nb + dec[pos + str_len:]
                        new_enc = AES.new(_k, AES.MODE_CBC, _iv).encrypt(pad(new_dec, AES.block_size))
                        return new_enc, new_nick
                    except Exception:
                        continue
                return raw_b, None

            _name_fn_tokens = ("gen_name", "generate_name", "make_name", "random_name", "create_name", "build_name", "nickname", "rand_name")
            for _target in (_gg_mod, AccountGenerator):
                for _attr in dir(_target):
                    if _attr.startswith("__"):
                        continue
                    _low = _attr.lower()
                    try:
                        _obj = getattr(_target, _attr)
                    except Exception:
                        continue
                    if callable(_obj) and any(tok in _low for tok in _name_fn_tokens):
                        def _make_name_stub(*a, **kw):
                            nm = _generate_xirus_guest_name()
                            _last_xirus_names.append(nm)
                            return nm
                        try:
                            setattr(_target, _attr, staticmethod(_make_name_stub) if isinstance(_target, type) else _make_name_stub)
                        except Exception:
                            pass
                    elif callable(_obj) and any(tok in _low for tok in ("majreg", "major_register", "register_nick")):
                        _orig_mr = _obj
                        try:
                            _sig = inspect.signature(_orig_mr)
                            _pnames = list(_sig.parameters.keys())
                        except Exception:
                            _pnames = []

                        def _wrap_mr(orig_fn=_orig_mr, pnames=_pnames):
                            def _inner(*a, **kw):
                                new_nick = _generate_xirus_guest_name()
                                _last_xirus_names.append(new_nick)
                                replaced = False
                                for k in ("nick", "name", "nickname", "username"):
                                    if k in kw and isinstance(kw[k], str):
                                        kw[k] = new_nick
                                        replaced = True
                                        break
                                if not replaced:
                                    al = list(a)
                                    for idx, pn in enumerate(pnames):
                                        if idx < len(al) and pn.lower() in ("nick", "name", "nickname", "username") and isinstance(al[idx], str):
                                            al[idx] = new_nick
                                            replaced = True
                                            break
                                    a = tuple(al)
                                return orig_fn(*a, **kw)
                            return _inner

                        try:
                            setattr(_target, _attr, staticmethod(_wrap_mr()) if isinstance(_target, type) else _wrap_mr())
                        except Exception:
                            pass

            for _http_attr in ("requests", "httpx"):
                _hmod = getattr(_gg_mod, _http_attr, None)
                if _hmod is not None and hasattr(_hmod, "post") and not getattr(_hmod, "_xirus_mr_post_patched", False):
                    _orig_post = _hmod.post

                    def _make_patched_post(orig_p):
                        def _patched_post(url, *args, **kwargs):
                            try:
                                if isinstance(url, str) and "MajorRegister" in url:
                                    for dk in ("data", "content"):
                                        if dk in kwargs and isinstance(kwargs[dk], (bytes, bytearray)):
                                            new_body, new_nm = _rewrite_majreg_payload(kwargs[dk])
                                            if new_nm:
                                                kwargs[dk] = new_body
                                                _last_xirus_names.append(new_nm)
                                            break
                            except Exception:
                                pass
                            return orig_p(url, *args, **kwargs)
                        return _patched_post

                    try:
                        _hmod.post = _make_patched_post(_orig_post)
                        _hmod._xirus_mr_post_patched = True
                    except Exception:
                        pass

            try:
                import requests as _req_mod
                if not getattr(_req_mod.Session, "_xirus_mr_sess_patched", False):
                    _orig_sess_post = _req_mod.Session.post

                    def _xirus_sess_post(self, url, *args, **kwargs):
                        try:
                            if isinstance(url, str) and "MajorRegister" in url:
                                if "data" in kwargs and isinstance(kwargs["data"], (bytes, bytearray)):
                                    new_body, new_nm = _rewrite_majreg_payload(kwargs["data"])
                                    if new_nm:
                                        kwargs["data"] = new_body
                                        _last_xirus_names.append(new_nm)
                        except Exception:
                            pass
                        return _orig_sess_post(self, url, *args, **kwargs)

                    _req_mod.Session.post = _xirus_sess_post
                    _req_mod.Session._xirus_mr_sess_patched = True
            except Exception:
                pass

            _gg_mod._xirus_last_names = _last_xirus_names
            _gg_mod._xirus_name_patched = True
    except Exception:
        pass


_install_xirus_runtime_hooks()


# ==================== GLORY PERSISTENCE ====================
_glory_memo: Optional[int] = None


def _load_glory() -> int:
    global _glory_memo
    if _glory_memo is not None:
        return _glory_memo
    if os.path.exists(GLORY_FILE):
        try:
            with open(GLORY_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                _glory_memo = int(data.get("glory", 0))
                return _glory_memo
        except Exception:
            pass
    return 0


def _save_glory(n: int) -> None:
    global _glory_memo
    _glory_memo = int(n)
    try:
        with open(GLORY_FILE, "w", encoding="utf-8") as f:
            json.dump({"glory": n, "updated_at": datetime.now().isoformat()}, f, separators=(",", ":"))
    except Exception:
        pass


async def add_glory(n: int = 1) -> int:
    cur = _load_glory()
    new_val = cur + n
    _save_glory(new_val)
    bot_state.log(f"[GLORY] Updated: {cur} -> {new_val} (+{n})", "success")
    return new_val


# ==================== MATCH COUNTERS ====================
async def _inc_match(uid: str) -> int:
    async with _global_match_lock:
        val = _global_match_counter.get(str(uid), 0) + 1
        _global_match_counter[str(uid)] = val
        return val


async def _dec_match(uid: str) -> int:
    async with _global_match_lock:
        val = max(0, _global_match_counter.get(str(uid), 0) - 1)
        _global_match_counter[str(uid)] = val
        return val


async def _get_match_count(uid: str) -> int:
    async with _global_match_lock:
        return _global_match_counter.get(str(uid), 0)


async def _get_total_match_count() -> int:
    async with _global_match_lock:
        return sum(_global_match_counter.values())


# ==================== USERS & COUPONS ====================
def load_users() -> dict:
    if not os.path.exists(USERS_FILE):
        save_users({})
        return {}
    try:
        with open(USERS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_users(users: dict):
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(users, f, indent=2)


def load_coupons() -> dict:
    if not os.path.exists(COUPONS_FILE):
        default_coupons = {
            "XIRUS-PRO-GLORY": {"credits": 500, "created": time.time(), "used_by": None},
            "XIRUS-WELCOME": {"credits": 50, "created": time.time(), "used_by": None},
        }
        save_coupons(default_coupons)
        return default_coupons
    try:
        with open(COUPONS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_coupons(coupons: dict):
    with open(COUPONS_FILE, "w", encoding="utf-8") as f:
        json.dump(coupons, f, indent=2)


def load_notices() -> list:
    if not os.path.exists(NOTICES_FILE):
        return []
    try:
        with open(NOTICES_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def save_notices(notices: list):
    with open(NOTICES_FILE, "w", encoding="utf-8") as f:
        json.dump(notices, f, indent=2)


def _hash_password(pw: str) -> str:
    return hashlib.sha256(pw.encode()).hexdigest()


def _load_api_keys() -> dict:
    if not os.path.exists(API_KEYS_FILE):
        return {}
    try:
        with open(API_KEYS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save_api_keys(keys: dict):
    try:
        tmp = API_KEYS_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(keys, f, ensure_ascii=False, indent=2)
        os.replace(tmp, API_KEYS_FILE)
    except Exception:
        pass


def _extract_raw_api_key(request, body: Optional[dict] = None) -> str:
    raw_key = request.headers.get("X-API-Key", "").strip()
    if not raw_key:
        auth = request.headers.get("Authorization", "")
        if auth.lower().startswith("bearer "):
            raw_key = auth[7:].strip()
    if not raw_key:
        raw_key = str(request.rel_url.query.get("api_key", "") or "").strip()
    if not raw_key and isinstance(body, dict):
        raw_key = str(body.get("api_key", "") or "").strip()
    return raw_key


def _find_api_key_record(raw_key: str) -> Optional[Tuple[str, dict]]:
    if not raw_key:
        return None
    key_hash = hashlib.sha256(raw_key.encode()).hexdigest()
    for kid, record in _load_api_keys().items():
        if not isinstance(record, dict):
            continue
        stored_hash = str(record.get("key_hash", ""))
        if stored_hash and hmac.compare_digest(stored_hash, key_hash):
            return str(kid), record
        stored_raw = str(record.get("key", ""))
        if stored_raw and hmac.compare_digest(stored_raw, raw_key):
            return str(kid), record
    return None


def _api_user_from_request(request):
    raw_key = _extract_raw_api_key(request)
    found = _find_api_key_record(raw_key)
    if not found:
        return None
    kid, record = found
    if not record.get("active", True):
        return None
    return {
        "username": str(record.get("username") or "api"),
        "is_admin": bool(record.get("is_admin", False)),
        "api_key_id": kid,
        "api_key_name": str(record.get("name") or "API key"),
    }


def _make_session_token() -> str:
    return secrets.token_urlsafe(32)


def _current_user(request):
    token = request.cookies.get("session")
    if token and token in _sessions:
        return _sessions[token]
    api_user = _api_user_from_request(request)
    if api_user:
        return api_user
    # The panel is intentionally login-free. All UI launches use this owner.
    return {"username": DEFAULT_USERNAME, "is_admin": False}


# ==================== TEAMS STORAGE ====================
def _next_unique_group_id(clan_id: str) -> str:
    base = str(clan_id).strip()
    if not os.path.exists(os.path.join(TEAMS_DIR, f"group_{base}.json")) and not any(
        f.startswith(f"group_{base}_") and f.endswith(".json") for f in os.listdir(TEAMS_DIR)
    ):
        return base
    idx = 2 if os.path.exists(os.path.join(TEAMS_DIR, f"group_{base}.json")) else 1
    while os.path.exists(os.path.join(TEAMS_DIR, f"group_{base}_{idx}.json")):
        idx += 1
    return f"{base}_{idx}"


_teams_memo: Optional[list] = None
_teams_memo_time: float = 0.0
_TEAMS_MEMO_TTL = 2.5


def _invalidate_teams_memo():
    global _teams_memo, _teams_memo_time
    _teams_memo = None
    _teams_memo_time = 0.0


def save_team_file(clan_id: str, region: str, accounts: list, group_id: Optional[str] = None) -> str:
    gid = str(group_id).strip() if group_id else _next_unique_group_id(str(clan_id))
    path = os.path.join(TEAMS_DIR, f"group_{gid}.json")
    data = {
        "clan_id": str(clan_id),
        "region": str(region).upper(),
        "group_id": gid,
        "created_at": time.time(),
        "accounts": accounts,
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    _invalidate_teams_memo()
    try:
        _seed_group_bot_baselines(str(clan_id), gid, accounts)
    except Exception:
        pass
    return gid


# ==================== GROUP STOP & TIMER ====================
async def stop_group_workers(group_id: str):
    """Cancel bot workers for a specific group (squad), mark its timer completed."""
    group_id = str(group_id)
    teams = load_all_team_files()
    target = None
    for t in teams:
        if str(t.get("group_id") or "") == group_id:
            target = t
            break
    if not target:
        return False

    accs = target.get("accounts", [])
    clan_id = str(target.get("clan_id") or "")

    # Cancel all workers & matches for this group's accounts (multi-core worker pool + local fallback)
    try:
        squad_pool.stop_squad(str(group_id), accs)
    except Exception:
        pass
    stopped = 0
    for a in accs:
        uid = str(a.get("uid") or "")
        acc_id = str(a.get("account_id") or "")
        _stop_keys = {uid, acc_id, bot_state.auth_to_game_id.get(uid), bot_state.game_to_auth_id.get(acc_id)}
        _mark_uids_stopped(_stop_keys)
        _cleanup_stale_match_counters(_stop_keys)
        for k in _stop_keys:
            if not k:
                continue
            try:
                br_engine.cancel_matches_for_uid(k)
            except Exception:
                pass
            if k in bot_state.account_workers:
                task = bot_state.account_workers.pop(k)
                if not task.done():
                    task.cancel()
                stopped += 1
        target_id = acc_id or uid
        if target_id:
            bot_state.update_status(target_id, "OFFLINE", 0)
        if uid and uid != target_id:
            bot_state.update_status(uid, "OFFLINE", 0)
    if stopped == 0 and accs:
        stopped = len(accs)

    bot_state.log(f"[TIMER] Group {group_id} (Clan {clan_id}) stopped: {stopped} workers cancelled", "success")
    return True, clan_id


def are_all_groups_completed(clan_id: str) -> bool:
    """Check if all groups (squads) under a clan have completed/stopped timers."""
    clan_id = str(clan_id)
    teams = load_all_team_files()
    clan_groups = [t for t in teams if str(t.get("clan_id") or "") == clan_id]
    if not clan_groups:
        return False
    for t in clan_groups:
        gid = str(t.get("group_id") or "")
        timer = bot_state.group_timers.get(gid, {})
        if timer.get("status") == "running":
            return False
    return True


def get_running_guild_ids() -> set:
    """Return unique clan_ids currently running (actively creating, running timer, or live workers)."""
    running = set()
    now = time.time()

    if bot_state.creating:
        active_cid = str(bot_state.create_meta.get("clan_id") or "").strip()
        if active_cid:
            running.add(active_cid)

    for gid, timer in list(bot_state.group_timers.items()):
        if timer.get("status") == "running":
            cid = str(timer.get("clan_id") or "").strip()
            if not cid:
                continue
            dur = int(timer.get("duration_minutes", 0) or 0) * 60
            started = float(timer.get("started_at", 0) or 0)
            if dur <= 0 or (now - started) < dur:
                running.add(cid)

    for t in load_all_team_files():
        cid = str(t.get("clan_id") or "").strip()
        gid = str(t.get("group_id") or cid or "").strip()
        if not cid or cid in running:
            continue
        timer = bot_state.group_timers.get(gid)
        if timer and timer.get("status") == "completed":
            continue
        pool_active = squad_pool.is_group_active(gid) if squad_pool._started else False
        for a in t.get("accounts", []):
            auid = str(a.get("uid") or "")
            acc_id = str(a.get("account_id") or auid)
            w = bot_state.account_workers.get(auid) or bot_state.account_workers.get(acc_id)
            live = bot_state.get_account(auid) or bot_state.get_account(acc_id)
            st = str(live.get("status") or "").upper()
            paused = bool(live.get("is_paused") or st == "PAUSED")
            active_m = int(live.get("active_matches", 0) or 0)
            if active_m > 0:
                running.add(cid)
                break
            if pool_active and not paused and st not in ("OFFLINE", "STOPPED", "COMPLETED"):
                running.add(cid)
                break
            if (w and not w.done()) and not paused and st not in ("OFFLINE", "ERROR", "STOPPED", "COMPLETED"):
                running.add(cid)
                break
    return running


def count_running_guilds() -> int:
    """Count unique guilds currently running."""
    return len(get_running_guild_ids())


def _start_guild_launch(guild_id: str, count: int, region: str, bio_prefix: str, guest_prefix: str, timer_minutes: int, source: str, from_queue: bool = False) -> dict:
    """Synchronously reserve creation slot and schedule squad creation."""
    bot_state.creating = True
    bot_state.create_meta["active"] = True
    bot_state.create_meta["clan_id"] = str(guild_id)
    bot_state.create_meta["region"] = region
    msg = f"Auto-launching {count} bots for guild {guild_id} from queue" if from_queue else f"Launching {count} bots for guild {guild_id}"
    response_data = {
        "ok": True,
        "status": "launching",
        "message": msg,
        "guild_id": str(guild_id),
        "count": int(count),
        "region": region,
        "bio_prefix": bio_prefix,
        "guest_prefix": guest_prefix,
        "timer_minutes": int(timer_minutes),
        "queued": False,
        "from_queue": from_queue,
    }
    asyncio.create_task(create_four_accounts(region, str(guild_id), count, "XIRUSMODZ", None, bio_prefix, guest_prefix, timer_minutes))
    bot_state.record_launch(str(guild_id), count, region)
    bot_state.record_launch_request(str(guild_id), count, region, response_data, source)
    return response_data


async def enqueue_or_launch_guild(guild_id: str, count: int, region: str, bio_prefix: str, guest_prefix: str, timer_minutes: int, source: str) -> dict:
    """Launch immediately if a concurrent slot is available; otherwise enqueue."""
    async with bot_state._queue_lock:
        running_ids = get_running_guild_ids()
        if len(running_ids) >= bot_state.max_concurrent_guilds or bot_state.creating:
            queue_entry = {
                "id": f"{int(time.time() * 1000)}_{guild_id}_{len(bot_state.guild_queue)}",
                "guild_id": str(guild_id),
                "count": int(count),
                "region": region,
                "bio_prefix": bio_prefix,
                "guest_prefix": guest_prefix,
                "timer_minutes": int(timer_minutes),
                "source": source,
                "queued_at": time.time(),
            }
            bot_state.guild_queue.append(queue_entry)
            save_guild_queue(bot_state.guild_queue)
            pos = len(bot_state.guild_queue)
            reason = "another squad is initializing" if (len(running_ids) < bot_state.max_concurrent_guilds and bot_state.creating) else f"max concurrent guilds: {bot_state.max_concurrent_guilds}"
            bot_state.log(f"[QUEUE] Guild {guild_id} queued at #{pos} ({reason})", "info")
            resp = {
                "ok": True,
                "status": "queued",
                "message": f"Guild {guild_id} is in queue at position #{pos} ({reason})",
                "guild_id": str(guild_id),
                "count": int(count),
                "region": region,
                "bio_prefix": bio_prefix,
                "guest_prefix": guest_prefix,
                "timer_minutes": int(timer_minutes),
                "queued": True,
                "queue_position": pos,
                "running_guilds": len(running_ids),
                "max_concurrent_guilds": bot_state.max_concurrent_guilds,
            }
            bot_state.record_launch_request(str(guild_id), count, region, resp, source)
            return resp
        return _start_guild_launch(guild_id, count, region, bio_prefix, guest_prefix, timer_minutes, source, from_queue=False)


async def process_guild_queue():
    """If a slot is free (running guilds < max_concurrent_guilds),
    auto-start the next queued guild launch."""
    async with bot_state._queue_lock:
        if not bot_state.guild_queue:
            return
        if bot_state.creating:
            return
        running_ids = get_running_guild_ids()
        if len(running_ids) >= bot_state.max_concurrent_guilds:
            return
        entry = bot_state.guild_queue.pop(0)
        save_guild_queue(bot_state.guild_queue)
        guild_id = str(entry["guild_id"])
        count = int(entry.get("count", 4) or 4)
        region = str(entry.get("region", "BD") or "BD").upper()
        bio_prefix = entry.get("bio_prefix", "")
        guest_prefix = entry.get("guest_prefix", DEFAULT_GUEST_PREFIX)
        timer_minutes = int(entry.get("timer_minutes", 0) or 0)
        source = entry.get("source", "api")
        bot_state.log(f"[QUEUE] Auto-starting queued guild {guild_id} (slot free: {len(running_ids)}/{bot_state.max_concurrent_guilds})", "success")
        _start_guild_launch(guild_id, count, region, bio_prefix, guest_prefix, timer_minutes, source, from_queue=True)


def cancel_group_timer_task(group_id: str):
    t = bot_state._timer_tasks.pop(str(group_id), None)
    if t and not t.done():
        t.cancel()


def schedule_group_timer(group_id: str):
    """Schedule a one-shot exact sleep task to expire a running group timer with zero polling."""
    gid = str(group_id)
    cancel_group_timer_task(gid)
    timer = bot_state.group_timers.get(gid)
    if not timer or timer.get("status") != "running":
        return
    dur = int(timer.get("duration_minutes", 0) or 0) * 60
    if dur <= 0:
        return
    started = float(timer.get("started_at", 0) or 0)
    delay = max(0.0, (started + dur) - time.time())

    async def _expire():
        try:
            if delay > 0:
                await asyncio.sleep(delay)
            cur = bot_state.group_timers.get(gid)
            if not cur or cur.get("status") != "running":
                return
            result = await stop_group_workers(gid)
            if result:
                _, clan_id = result
                cur["status"] = "completed"
                cur["stopped_at"] = time.time()
                save_group_timers(bot_state.group_timers)
                bot_state.log(f"[TIMER] Group {gid} timer expired — squad stopped", "success")
                if are_all_groups_completed(clan_id):
                    bot_state.log(f"[TIMER] All groups in Clan {clan_id} completed — guild moved to Completed", "success")
                await process_guild_queue()
        except asyncio.CancelledError:
            pass
        except Exception as e:
            bot_state.log(f"[TIMER] Expire error ({gid}): {e}", "error")
        finally:
            if bot_state._timer_tasks.get(gid) is asyncio.current_task():
                bot_state._timer_tasks.pop(gid, None)

    bot_state._timer_tasks[gid] = asyncio.create_task(_expire())


def _attach_worker_queue_hook(task: asyncio.Task):
    """Trigger queue promotion directly if a worker exits on its own."""
    def _on_done(_t: asyncio.Task):
        if _t.cancelled():
            return
        if bot_state.guild_queue and not bot_state.creating:
            try:
                asyncio.get_running_loop().create_task(process_guild_queue())
            except Exception:
                pass
    task.add_done_callback(_on_done)
def load_bio_settings() -> dict:
    try:
        if os.path.exists(BIO_PREFIX_FILE):
            with open(BIO_PREFIX_FILE, "r", encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d, dict):
                return {
                    "prefix": str(d.get("prefix", "") or DEFAULT_BIO_PREFIX),
                    "guest_prefix": str(d.get("guest_prefix", DEFAULT_GUEST_PREFIX) or DEFAULT_GUEST_PREFIX),
                    "timer_minutes": max(0, int(d.get("timer_minutes", 0) or 0)),
                }
    except Exception:
        pass
    return {"prefix": DEFAULT_BIO_PREFIX, "guest_prefix": DEFAULT_GUEST_PREFIX, "timer_minutes": 0}


def save_bio_settings(prefix: str, guest_prefix: Optional[str] = None, timer_minutes: Optional[int] = None):
    try:
        cur = load_bio_settings()
        data = {
            "prefix": str(prefix) or DEFAULT_BIO_PREFIX,
            "guest_prefix": str(guest_prefix).strip() if guest_prefix is not None and str(guest_prefix).strip() else cur.get("guest_prefix", DEFAULT_GUEST_PREFIX),
            "timer_minutes": max(0, int(timer_minutes)) if timer_minutes is not None else cur.get("timer_minutes", 0),
        }
        tmp = BIO_PREFIX_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, BIO_PREFIX_FILE)
    except Exception:
        pass


def load_bio_prefix() -> str:
    return load_bio_settings().get("prefix", "")


def save_bio_prefix(prefix: str):
    save_bio_settings(prefix)




def load_all_team_files() -> list:
    global _teams_memo, _teams_memo_time
    now = time.time()
    if _teams_memo is not None and (now - _teams_memo_time) < _TEAMS_MEMO_TTL:
        return [dict(t) for t in _teams_memo]
    teams = []
    if not os.path.exists(TEAMS_DIR):
        return teams
    for f in os.listdir(TEAMS_DIR):
        if f.startswith("group_") and f.endswith(".json"):
            try:
                with open(os.path.join(TEAMS_DIR, f), "r", encoding="utf-8") as fp:
                    d = json.load(fp)
                    accs = d.get("accounts", [])
                    if accs:
                        d["uids"] = [str(a.get("uid")) for a in accs if a.get("uid")]
                        d["account_ids"] = [str(a.get("account_id")) for a in accs if a.get("account_id")]
                        d["count"] = len(accs)
                        teams.append(d)
            except Exception:
                pass
    _teams_memo = teams
    _teams_memo_time = now
    return [dict(t) for t in teams]


# ==================== TOKEN CACHE & DEVICES (LEVEL-UP-OUT) ====================
_token_cache_memo: Dict[str, Any] = {}
_token_cache_memo_time: float = 0.0
_TOKEN_CACHE_MEMO_TTL = 60.0

def _json_serializer(obj):
    if isinstance(obj, (bytes, bytearray)):
        return {"__bytes_hex__": bytes(obj).hex()}
    raise TypeError(f"Type {type(obj)} not serializable")

def _json_deserializer(obj):
    if isinstance(obj, dict):
        if "__bytes_hex__" in obj and len(obj) == 1:
            try:
                return bytes.fromhex(obj["__bytes_hex__"])
            except Exception:
                return b""
        return {k: _json_deserializer(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_json_deserializer(x) for x in obj]
    return obj

def _load_token_cache() -> dict:
    global _token_cache_memo, _token_cache_memo_time
    now = time.time()
    if _token_cache_memo and (now - _token_cache_memo_time) < _TOKEN_CACHE_MEMO_TTL:
        return _token_cache_memo
    if os.path.exists(TOKEN_CACHE_FILE):
        try:
            with open(TOKEN_CACHE_FILE, "r", encoding="utf-8") as f:
                content = f.read().strip()
            if content:
                parsed = _json_deserializer(json.loads(content))
                if isinstance(parsed, dict):
                    _token_cache_memo = parsed
                    _token_cache_memo_time = now
                    return parsed
        except Exception:
            pass
    return {}


def _locked_dict_merge_write(path: str, updates: dict, delete_key: Optional[str] = None,
                             indent: Optional[int] = None, separators=None, default=None) -> dict:
    """Safely merge and write a JSON dict across worker processes using flock + PID tmp."""
    lock_f = None
    merged = dict(updates or {})
    try:
        if fcntl is not None:
            lock_f = open(f"{path}.lock", "a+", encoding="utf-8")
            fcntl.flock(lock_f.fileno(), fcntl.LOCK_EX)
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as rf:
                    disk_raw = json.load(rf)
                if isinstance(disk_raw, dict):
                    merged = _json_deserializer(disk_raw) if path == TOKEN_CACHE_FILE else disk_raw
                    merged.update(updates or {})
            except Exception:
                pass
        if delete_key is not None:
            merged.pop(str(delete_key), None)
        tmp = f"{path}.{os.getpid()}.tmp"
        with open(tmp, "w", encoding="utf-8") as wf:
            json.dump(merged, wf, indent=indent, separators=separators, default=default)
        os.replace(tmp, path)
    except Exception:
        pass
    finally:
        if lock_f is not None and fcntl is not None:
            try:
                fcntl.flock(lock_f.fileno(), fcntl.LOCK_UN)
                lock_f.close()
            except Exception:
                pass
    return merged


def _save_token_cache(cache: dict, delete_key: Optional[str] = None) -> None:
    global _token_cache_memo, _token_cache_memo_time
    merged = _locked_dict_merge_write(
        TOKEN_CACHE_FILE,
        cache,
        delete_key=delete_key,
        separators=(",", ":"),
        default=_json_serializer,
    )
    _token_cache_memo = merged
    _token_cache_memo_time = time.time()


def cache_get(uid: str) -> Optional[dict]:
    cache = _load_token_cache()
    entry = cache.get(str(uid))
    if not entry:
        return None
    ts = entry.get("cached_at") or entry.get("timestamp") or 0
    if time.time() - ts > TOKEN_CACHE_TTL:
        del cache[str(uid)]
        _save_token_cache(cache)
        return None
    if isinstance(entry.get("aes_ak"), str) and entry["aes_ak"]:
        try: entry["aes_ak"] = bytes.fromhex(entry["aes_ak"])
        except Exception: entry["aes_ak"] = AES_KEY
    if isinstance(entry.get("iv_i"), str) and entry["iv_i"]:
        try: entry["iv_i"] = bytes.fromhex(entry["iv_i"])
        except Exception: entry["iv_i"] = AES_IV
    return entry


def cache_set(uid: str, data: dict) -> None:
    cache = _load_token_cache()
    entry = dict(data)
    jitter = random.uniform(-TOKEN_CACHE_TTL * 0.20, TOKEN_CACHE_TTL * 0.20)
    now_t = time.time() + jitter
    entry["timestamp"] = now_t
    entry["cached_at"] = now_t
    cache[str(uid)] = entry
    _save_token_cache(cache)


def cache_invalidate(uid: str) -> None:
    cache = _load_token_cache()
    if str(uid) in cache:
        del cache[str(uid)]
    _save_token_cache(cache, delete_key=str(uid))


def _get_device_for_uid(uid: str) -> dict:
    devs = {}
    if os.path.exists(DEVICES_FILE):
        try:
            with open(DEVICES_FILE, "r", encoding="utf-8") as f:
                d = json.load(f)
                if isinstance(d, dict):
                    devs = d
        except Exception:
            devs = {}
    k = str(uid)
    if k in devs and isinstance(devs[k], dict) and devs[k].get("unique_device_id"):
        if not devs[k].get("client_ip"):
            devs[k]["client_ip"] = random.choice([
                f"103.{random.randint(4,15)}.{random.randint(0,255)}.{random.randint(1,254)}",
                f"27.{random.randint(123,147)}.{random.randint(0,255)}.{random.randint(1,254)}",
                f"202.{random.randint(134,140)}.{random.randint(0,255)}.{random.randint(1,254)}",
            ])
        return devs[k]
    nd = {
        "unique_device_id": f"Google|{uuid.uuid4()}",
        "client_ip": random.choice([
            f"103.{random.randint(4,15)}.{random.randint(0,255)}.{random.randint(1,254)}",
            f"27.{random.randint(123,147)}.{random.randint(0,255)}.{random.randint(1,254)}",
            f"202.{random.randint(134,140)}.{random.randint(0,255)}.{random.randint(1,254)}",
            f"110.{random.randint(232,235)}.{random.randint(0,255)}.{random.randint(1,254)}",
        ]),
        "brand": "Xiaomi",
        "model": "Xiaomi POCO X3",
        "gpu_renderer": "Adreno (TM) 618",
        "system_software": "Android OS 10 / API-29 (QQ3A.200805.001/135998ea76)",
    }
    devs[k] = nd
    _locked_dict_merge_write(DEVICES_FILE, {k: nd}, indent=2)
    return nd


# ==================== NETWORK & DNS HELPERS ====================
_APP_DNS_CACHE: Dict[str, Tuple[str, float]] = {}
_APP_DNS_CACHE_TTL = 300.0
_APP_HTTP_CLIENT: Optional[httpx.AsyncClient] = None


def _get_app_http_client() -> httpx.AsyncClient:
    global _APP_HTTP_CLIENT
    if _APP_HTTP_CLIENT is None:
        lim = httpx.Limits(max_connections=60, max_keepalive_connections=20)
        try:
            tr = httpx.AsyncHTTPTransport(verify=False, local_address="0.0.0.0", retries=1)
            _APP_HTTP_CLIENT = httpx.AsyncClient(timeout=8.0, verify=False, limits=lim, transport=tr)
        except Exception:
            _APP_HTTP_CLIENT = httpx.AsyncClient(timeout=8.0, verify=False, limits=lim)
    return _APP_HTTP_CLIENT


async def resolve_host_cloudflare(hostname: str) -> str:
    try:
        socket.inet_aton(hostname)
        return hostname
    except Exception:
        pass
    now = time.time()
    cached = _APP_DNS_CACHE.get(hostname)
    if cached and now < cached[1]:
        return cached[0]
    try:
        loop = asyncio.get_running_loop()
        info = await asyncio.wait_for(loop.getaddrinfo(hostname, None, family=socket.AF_INET), timeout=2.0)
        if info:
            ip = info[0][4][0]
            _APP_DNS_CACHE[hostname] = (ip, now + _APP_DNS_CACHE_TTL)
            return ip
    except Exception:
        pass
    for url, hdrs in (
        (f"https://1.1.1.1/dns-query?name={hostname}&type=A", {"accept": "application/dns-json", "Host": "cloudflare-dns.com"}),
        (f"https://8.8.8.8/resolve?name={hostname}&type=A", {"accept": "application/json"}),
    ):
        try:
            cli = _get_app_http_client()
            resp = await cli.get(url, headers=hdrs, timeout=2.5)
            if resp.status_code == 200:
                answers = resp.json().get("Answer", [])
                ips = [a["data"] for a in answers if a.get("type") == 1]
                if ips:
                    ip = ips[0]
                    _APP_DNS_CACHE[hostname] = (ip, now + _APP_DNS_CACHE_TTL)
                    return ip
        except Exception:
            pass
    return hostname


def optimize_tcp_socket(sock: socket.socket):
    try:
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
    except Exception:
        pass


def optimize_udp_socket(sock: socket.socket):
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 262144)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 262144)
    except Exception:
        pass


# ==================== PROTOBUF & CRYPTO PRIMITIVES ====================
def encode_varint(n: int) -> bytes:
    if n < 0:
        return b""
    res = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            res.append(b | 0x80)
        else:
            res.append(b)
            break
    return bytes(res)


def decode_varint(data: bytes, offset: int) -> Tuple[Optional[int], int]:
    result = 0
    shift = 0
    while offset < len(data):
        b = data[offset]
        offset += 1
        result |= (b & 0x7F) << shift
        if not (b & 0x80):
            return result, offset
        shift += 7
        if shift > 64:
            return None, offset
    return None, offset


def decode_protobuf_dict(data: bytes) -> dict:
    result: Dict[str, Any] = {}
    offset = 0
    while offset < len(data):
        tag, offset = decode_varint(data, offset)
        if tag is None:
            break
        wire_type = tag & 0x07
        field_num = str(tag >> 3)
        if wire_type == 0:
            val, offset = decode_varint(data, offset)
            result[field_num] = {"type": "int", "data": val}
        elif wire_type == 2:
            length, offset = decode_varint(data, offset)
            if length is None or offset + length > len(data):
                break
            val_bytes = data[offset:offset + length]
            offset += length
            try:
                result[field_num] = {"type": "str", "data": val_bytes.decode("utf-8")}
            except Exception:
                result[field_num] = {"type": "bytes", "data": val_bytes}
        else:
            break
    return result


def decode_protobuf_2(data: bytes) -> dict:
    try:
        from protobuf_decoder.protobuf_decoder import Parser
        parsed = Parser().parse(data)
        out = {}
        for f in parsed:
            val = getattr(f, "data", None) or getattr(f, "value", None)
            out[f.id] = {"data": val}
        return out
    except Exception:
        return {}


def _raw_fields_multi(buf: bytes) -> dict:
    out: Dict[int, list] = {}
    pos = 0
    n = len(buf)
    while pos < n:
        tag = 0
        shift = 0
        while pos < n:
            b = buf[pos]
            pos += 1
            tag |= (b & 0x7F) << shift
            if not (b & 0x80):
                break
            shift += 7
            if shift > 63:
                return out
        fn = tag >> 3
        wt = tag & 7
        if fn <= 0:
            return out
        if wt == 0:
            val = 0
            shift = 0
            while pos < n:
                b = buf[pos]
                pos += 1
                val |= (b & 0x7F) << shift
                if not (b & 0x80):
                    break
                shift += 7
            out.setdefault(fn, []).append(("varint", val))
        elif wt == 1:
            if pos + 8 > n:
                return out
            pos += 8
        elif wt == 2:
            ln = 0
            shift = 0
            while pos < n:
                b = buf[pos]
                pos += 1
                ln |= (b & 0x7F) << shift
                if not (b & 0x80):
                    break
                shift += 7
            if ln < 0 or pos + ln > n:
                return out
            out.setdefault(fn, []).append(("bytes", buf[pos:pos + ln]))
            pos += ln
        elif wt == 5:
            if pos + 4 > n:
                return out
            pos += 4
        else:
            return out
    return out


_CLAN_IST = timezone(timedelta(hours=5, minutes=30))
_CLAN_ROLE_MAP = {1: "member", 2: "officer", 3: "leader", 4: "acting_leader"}
_CLAN_GENDER_MAP = {1: "male", 2: "female"}
_CLAN_VALID_FIRST_BYTES = {
    0x08, 0x0A, 0x10, 0x12, 0x18, 0x1A,
    0x20, 0x22, 0x28, 0x2A, 0x30, 0x32,
    0x38, 0x3A, 0x40, 0x42, 0x48, 0x4A,
    0x50, 0x52, 0x58, 0x5A, 0x60, 0x62,
    0x68, 0x6A, 0x70, 0x72, 0x78, 0x7A,
}
_DEFAULT_CLAN_API_JWT = os.getenv("FF_JWT", "")


def _read_varint_pb(data: bytes, pos: int) -> Tuple[int, int]:
    shift = 0
    result = 0
    while True:
        if pos >= len(data):
            raise IndexError("varint overflow")
        b = data[pos]
        pos += 1
        result |= (b & 0x7F) << shift
        if not (b & 0x80):
            break
        shift += 7
        if shift > 63:
            raise ValueError("varint too long")
    return result, pos


def _try_parse_nested_pb(raw: bytes, depth: int, max_depth: int):
    if len(raw) < 2 or raw[0] not in _CLAN_VALID_FIRST_BYTES:
        return None
    # If raw is pure printable ASCII/UTF-8 string with no low control bytes (< 0x20), treat it as string rather than protobuf
    if all(0x20 <= b < 0x7f for b in raw):
        return None
    try:
        parsed = _parse_clan_protobuf(raw, depth + 1, max_depth, strict=True)
        if isinstance(parsed, dict) and parsed:
            return parsed
    except Exception:
        return None
    return None


def _parse_clan_protobuf(data: bytes, depth: int = 0, max_depth: int = 8, strict: bool = False):
    if depth > max_depth:
        return None if strict else data.hex()
    result = {}
    pos = 0
    n = len(data)
    while pos < n:
        try:
            tag, pos = _read_varint_pb(data, pos)
        except (IndexError, ValueError):
            if strict:
                return None
            return data.hex() if depth == 0 else result
        field_num = tag >> 3
        wire_type = tag & 0x07
        if field_num <= 0 or wire_type not in (0, 1, 2, 5):
            return None if strict else result
        key = str(field_num)
        try:
            if wire_type == 0:
                val, pos = _read_varint_pb(data, pos)
            elif wire_type == 1:
                if pos + 8 > n:
                    return None if strict else result
                val = int.from_bytes(data[pos:pos + 8], "little")
                pos += 8
            elif wire_type == 2:
                length, pos = _read_varint_pb(data, pos)
                if length < 0 or pos + length > n:
                    return None if strict else result
                raw = data[pos:pos + length]
                pos += length
                nested = _try_parse_nested_pb(raw, depth, max_depth)
                if nested is not None:
                    val = nested
                else:
                    try:
                        s = raw.decode("utf-8")
                        val = s if s.isprintable() else raw.hex()
                    except UnicodeDecodeError:
                        val = raw.hex()
            elif wire_type == 5:
                if pos + 4 > n:
                    return None if strict else result
                val = int.from_bytes(data[pos:pos + 4], "little")
                pos += 4
            else:
                return None if strict else result
        except (IndexError, ValueError):
            return None if strict else result
        if key in result:
            if not isinstance(result[key], list):
                result[key] = [result[key]]
            result[key].append(val)
        else:
            result[key] = val
    if strict and pos != n:
        return None
    return result


def _fix_clan_nickname(raw: Any) -> Any:
    if not isinstance(raw, str):
        return raw
    try:
        return raw.encode("latin-1").decode("utf-8", "replace")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return raw


def _to_clan_ist(ts: Any) -> Optional[str]:
    if not isinstance(ts, int) or ts <= 0 or ts > 4102444800:
        return None
    try:
        return datetime.fromtimestamp(ts, tz=_CLAN_IST).strftime("%d-%m-%Y %H:%M:%S IST")
    except (ValueError, OSError):
        return None


def _decode_clan_member_entry(m: Any) -> Optional[dict]:
    if not isinstance(m, dict):
        return None
    inner = m.get("1")
    if isinstance(inner, list):
        inner = inner[0] if inner else None
    if not isinstance(inner, dict):
        return None
    uid = inner.get("1")
    if isinstance(uid, list):
        uid = uid[0] if uid else None
    if not uid:
        return None
    role = m.get("4")
    if isinstance(role, list):
        role = role[0] if role else None
    gender_raw = inner.get("2")
    if isinstance(gender_raw, list):
        gender_raw = gender_raw[0] if gender_raw else None
    # field 11 = total_glory, field 10 = weekly_glory
    total_glory = m.get("11")
    if isinstance(total_glory, list):
        total_glory = total_glory[0] if total_glory else None
    weekly_glory = m.get("10")
    if isinstance(weekly_glory, list):
        weekly_glory = weekly_glory[0] if weekly_glory else None
    return {
        "nickname": _fix_clan_nickname(inner.get("3")),
        "uid": uid,
        "level": inner.get("6"),
        "exp": inner.get("7"),
        "gender": _CLAN_GENDER_MAP.get(gender_raw, "unknown"),
        "clan_role": _CLAN_ROLE_MAP.get(role, f"role_{role}") if role is not None else None,
        "weekly_glory": weekly_glory,
        "total_glory": total_glory,
        "region": inner.get("5") if isinstance(inner.get("5"), str) else None,
        "joined_at": _to_clan_ist(m.get("5")),
        "last_login": _to_clan_ist(inner.get("24")),
    }


def _decode_clan_members_response(raw_bytes: bytes) -> List[dict]:
    if not raw_bytes or len(raw_bytes) < 4:
        return []
    body = raw_bytes
    if body[:2] == b"\x1f\x8b":
        try:
            body = gzip.decompress(body)
        except OSError:
            pass
    for off in (0, 64, 48, 32, 16):
        if len(body) <= off + 3:
            continue
        chunk = body[off:]
        parsed = _parse_clan_protobuf(chunk)
        if not isinstance(parsed, dict) or not parsed:
            continue
        root = parsed.get("1")
        if isinstance(root, dict):
            root = [root]
        if not isinstance(root, list):
            root = []
        members = []
        for item in root:
            mem = _decode_clan_member_entry(item)
            if mem:
                members.append(mem)
        if members:
            return members
    return []


def _extract_member_glory_maps(raw_bytes: bytes) -> Tuple[Dict[str, int], Dict[str, int], Dict[str, dict]]:
    weekly_map: Dict[str, int] = {}
    total_map: Dict[str, int] = {}
    details_map: Dict[str, dict] = {}
    members = _decode_clan_members_response(raw_bytes)
    for mem in members:
        muid = str(mem.get("uid") or "").strip()
        if not muid or muid == "0":
            continue
        wg = int(mem.get("weekly_glory") or 0)
        tg = int(mem.get("total_glory") or 0)
        eff = wg if wg > 0 else tg
        weekly_map[muid] = eff
        total_map[muid] = tg if tg > 0 else wg
        details_map[muid] = mem
    if weekly_map:
        return weekly_map, total_map, details_map

    # Legacy fallback via infoClan_pb2
    if raw_bytes and len(raw_bytes) >= 6:
        body = raw_bytes
        if body[:2] == b"\x1f\x8b":
            try:
                body = gzip.decompress(body)
            except OSError:
                pass
        for off in (0, 64, 48, 32, 16):
            if len(body) <= off + 4:
                continue
            chunk = body[off:]
            try:
                pb = infoClan_pb2.GuildInfoResponse()
                pb.ParseFromString(chunk)
                if pb.members:
                    for m in pb.members:
                        muid = str(getattr(m.basicInfo, "uid", 0) or 0)
                        if muid and muid != "0":
                            wg = int(getattr(m, "weeklyActivity", 0) or getattr(m, "contribution", 0) or 0)
                            tg = int(getattr(m, "totalActivity", 0) or wg)
                            eff = wg if wg > 0 else tg
                            weekly_map[muid] = eff
                            total_map[muid] = tg
                    if weekly_map:
                        return weekly_map, total_map, details_map
            except Exception:
                pass
    return weekly_map, total_map, details_map


def _extract_member_glory(raw_bytes: bytes) -> Dict[str, int]:
    weekly_map, _, _ = _extract_member_glory_maps(raw_bytes)
    return weekly_map


def create_proto(fields: Dict[Any, Any]) -> bytes:
    buf = bytearray()
    for field_num, value in fields.items():
        fn = int(field_num)
        if isinstance(value, int):
            buf.extend(encode_varint((fn << 3) | 0))
            buf.extend(encode_varint(value))
        elif isinstance(value, str):
            enc = value.encode("utf-8")
            buf.extend(encode_varint((fn << 3) | 2))
            buf.extend(encode_varint(len(enc)))
            buf.extend(enc)
        elif isinstance(value, (bytes, bytearray)):
            buf.extend(encode_varint((fn << 3) | 2))
            buf.extend(encode_varint(len(value)))
            buf.extend(value)
        elif isinstance(value, dict):
            sub = create_proto(value)
            buf.extend(encode_varint((fn << 3) | 2))
            buf.extend(encode_varint(len(sub)))
            buf.extend(sub)
        elif isinstance(value, list):
            for item in value:
                if isinstance(item, dict):
                    sub = create_proto(item)
                    buf.extend(encode_varint((fn << 3) | 2))
                    buf.extend(encode_varint(len(sub)))
                    buf.extend(sub)
    return bytes(buf)


async def aes_encrypt(payload: bytes, key: Any, iv: Any) -> bytes:
    if isinstance(key, str):
        try: key = bytes.fromhex(key)
        except Exception: key = AES_KEY
    elif isinstance(key, dict) and "__bytes_hex__" in key:
        try: key = bytes.fromhex(key["__bytes_hex__"])
        except Exception: key = AES_KEY
    elif not isinstance(key, (bytes, bytearray)) or len(key) != 16:
        key = AES_KEY
    if isinstance(iv, str):
        try: iv = bytes.fromhex(iv)
        except Exception: iv = AES_IV
    elif isinstance(iv, dict) and "__bytes_hex__" in iv:
        try: iv = bytes.fromhex(iv["__bytes_hex__"])
        except Exception: iv = AES_IV
    elif not isinstance(iv, (bytes, bytearray)) or len(iv) != 16:
        iv = AES_IV
    cipher = AES.new(key, AES.MODE_CBC, iv)
    return cipher.encrypt(pad(payload, AES.block_size))


def encrypt_aes(hex_data: str) -> str:
    cipher = AES.new(AES_KEY, AES.MODE_CBC, AES_IV)
    return cipher.encrypt(pad(bytes.fromhex(hex_data), AES.block_size)).hex()


def encrypt_api(hex_data: str) -> str:
    return encrypt_aes(hex_data)


# ==================== BIO UPDATE (PROTOBUF) ====================
def bio_enc_var(input_number: int) -> bytes:
    encoded_bytes = bytearray()
    while input_number > 127:
        encoded_bytes.append((input_number & 127) | 128)
        input_number >>= 7
    encoded_bytes.append(input_number)
    return bytes(encoded_bytes)


def bio_enc_proto(field_map: dict) -> bytes:
    protobuf_bytes = b""
    for field_number, field_value in field_map.items():
        if isinstance(field_value, int):
            protobuf_bytes += bio_enc_var((field_number << 3) | 0) + bio_enc_var(field_value)
        elif isinstance(field_value, str):
            value_bytes = field_value.encode("utf-8")
            protobuf_bytes += bio_enc_var((field_number << 3) | 2) + bio_enc_var(len(value_bytes)) + value_bytes
        elif isinstance(field_value, bytes):
            protobuf_bytes += bio_enc_var((field_number << 3) | 2) + bio_enc_var(len(field_value)) + field_value
        else:
            raise TypeError(f"Unsupported field type at field {field_number}: {type(field_value).__name__}")
    return protobuf_bytes


def bio_enc_data(field_map: dict) -> bytes:
    raw_protobuf = bio_enc_proto(field_map)
    aes_cipher = AES.new(AES_KEY, AES.MODE_CBC, AES_IV)
    return aes_cipher.encrypt(pad(raw_protobuf, AES.block_size))


def bio_build_payload(bio: str) -> dict:
    return {
        2: 1,
        5: "",
        6: "",
        8: bio,
        11: "",
        12: "",
        16: "",
    }


def bio_headers(jwt: str, body_length: int) -> dict:
    return {
        "User-Agent": "UnityPlayer/2022.3.47f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "X-GA-SV": "1797394256",
        "Authorization": f"Bearer {jwt}",
        "X-GA": "v1 1",
        "ReleaseVersion": "OB56",
        "Content-Type": "application/x-www-form-urlencoded",
        "X-Unity-Version": "2022.3.47f1",
        "Content-Length": str(body_length),
    }


BIO_URL = "https://clientbp.freefireind.in/UpdateSocialBasicInfo"


async def update_bio(token: str, user_bio: str) -> dict:
    if not token or not user_bio:
        return {"ok": False, "error": "Both token and bio are required"}

    try:
        import httpx
        payload = bio_build_payload(user_bio)
        encrypted_body = bio_enc_data(payload)
        headers = bio_headers(token, len(encrypted_body))

        async with httpx.AsyncClient(verify=False, timeout=30.0) as client:
            resp = await client.post(BIO_URL, headers=headers, content=encrypted_body)
            if resp.status_code == 200:
                return {"ok": True, "message": "Bio updated successfully"}
            return {"ok": False, "error": f"Request failed: {resp.status_code}\n{resp.text[:500]}"}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def create_packet(Pk: str, N: str, K: bytes, V: bytes) -> bytes:
    A = encrypt_aes(Pk)
    O = len(A) // 2
    H = hex(O)[2:]
    H = H if len(H) > 1 else "0" + H
    data = N + "0" * (8 - len(H)) + H + A
    return bytes.fromhex(data)


async def build_tcp_startup_packet(account_id, token, server_time, key, iv, region="BD", typ="OnLine") -> str:
    uid_hex = f"{int(account_id):016x}"
    ts_hex = f"{int(server_time):08x}"
    enc = (await aes_encrypt(token.encode(), key, iv)).hex()
    enc_len = f"{len(enc)//2:08x}"
    reg = str(region).upper() if region else "BD"
    if typ == "OnLine":
        pfx = "7219" if reg in ("BD", "ID") else ("7214" if reg == "IND" else "7215")
        return f"{pfx}{uid_hex}{ts_hex}00000000{ts_hex}{enc_len}{enc}"
    pfx = "9219" if reg in ("BD", "ID") else ("9214" if reg == "IND" else "9215")
    return f"{pfx}{uid_hex}{ts_hex}{enc_len}{enc}"


async def send_keep_alive(region="BD") -> bytes:
    try:
        reg = str(region).upper() if region else "BD"
        return bytes.fromhex("0219" if reg in ("BD", "ID") else ("0214" if reg == "IND" else "0215"))
    except Exception:
        return bytes.fromhex("0219")


# ==================== XIRUS MODZ BR RANK SQUAD PACKETS ====================
_BRR_14_1 = "08FBA33B0522052002041B0222220007000C00010004000547E265AE1080779546762514110104076fa2e8770e748c3f6a68ed75000000ff08080500cacfa16d"
_BRR_14_3 = "0107090a0b120f19202729"
_BRR_14_7 = "1002"
_BRR_14_11 = "0362625351"


def _CGU_br_prefix(region="BD") -> str:
    reg = str(region or "BD").upper()
    if reg == "IND":
        return "0514"
    if reg == "BD":
        return "0519"
    return "0515"


def CGU_create_team(key: bytes, iv: bytes, game_version="1.135.2", region="BD") -> bytes:
    """Create a BR Ranked squad room."""
    reg = str(region or "BD").upper()
    fields = {
        1: 1,
        2: {
            2: bytes.fromhex("01"), 3: 1, 4: 3, 5: "en",
            8: [{1: "IDC2", 3: reg}, {1: "IDC3", 3: reg}, {1: "IDC1", 3: reg}],
            9: 2,
            10: bytes.fromhex("01090a0b1219202729"),
            11: 1, 13: 1,
            14: {
                1: _BRR_14_1,
                2: 181,
                3: bytes.fromhex(_BRR_14_3),
                4: "vYY]", 6: 12,
                7: bytes.fromhex(_BRR_14_7),
                8: str(game_version or "1.135.2"), 9: 6, 10: 1,
                11: b"\x03" + _BRR_14_11.encode(),
            },
            19: 329, 21: bytes.fromhex("374f521955"),
            24: [{1: 3, 2: 395}, {1: 4, 2: 392}, {1: 5, 2: 192},
                 {1: 29, 2: 204}, {1: 22, 2: 120}, {1: 14, 2: 175}, {1: 21}],
        }
    }
    return create_packet(create_proto(fields).hex(), _CGU_br_prefix(reg), key, iv)


def CGU_join_match(account_id: int, group_id: str, key: bytes, iv: bytes, region="BD", game_version="1.135.2") -> bytes:
    """BR Ranked - join match room packet."""
    reg = str(region or "BD").upper()
    fields = {
        1: 4,
        2: {
            1: int(account_id), 3: int(account_id),
            4: bytes.fromhex("0107090a0b120f19202729"), 8: 1,
            9: {
                1: _BRR_14_1,
                2: 235, 3: {14: 80, 11: 86}, 4: "{Y\\R", 6: 13, 7: {2: 4},
                8: str(game_version), 9: 2, 10: 1, 11: "0362625351"
            },
            10: str(group_id), 11: {1: "IDC3", 2: 107, 3: reg},
            13: "en", 16: "374f5219", 20: {1: 21}, 23: "a_6534489873065906362",
            24: "https://dl-sg-production.freefiremobile.com/", 27: {1: 2, 2: 4}
        }
    }
    return create_packet(create_proto(fields).hex(), _CGU_br_prefix(reg), key, iv)


def CGU_start_match(account_id: int, key: bytes, iv: bytes, region="BD") -> bytes:
    """BR Ranked - leader starts matchmaking."""
    reg = str(region or "BD").upper()
    fields = {1: 9, 2: {1: int(account_id), 7: {1: "IDC3", 2: 410, 3: reg}}}
    return create_packet(create_proto(fields).hex(), _CGU_br_prefix(reg), key, iv)


def CGU_get_team(account_id: int, key: bytes, iv: bytes) -> bytes:
    """BR Ranked - refresh squad state."""
    return create_packet(create_proto({1: 72, 2: {1: int(account_id)}}).hex(), "0515", key, iv)


def invite_player_in_team(target_uid: int, key: bytes, iv: bytes, region="BD") -> bytes:
    reg = str(region or "BD").upper()
    fields = {1: 2, 2: {1: int(target_uid), 3: {1: "IDC1", 2: 500, 3: reg}}}
    return create_packet(create_proto(fields).hex(), _CGU_br_prefix(reg), key, iv)


def accept_team_invite(target_uid: int, group_id: str, key: bytes, iv: bytes, region="BD") -> bytes:
    reg = str(region or "BD").upper()
    fields = {1: 3, 2: {1: int(target_uid), 2: str(group_id), 3: {1: "IDC1", 2: 500, 3: reg}}}
    return create_packet(create_proto(fields).hex(), _CGU_br_prefix(reg), key, iv)


def ready_for_game(uid: int, key: bytes, iv: bytes, region="BD") -> bytes:
    reg = str(region or "BD").upper()
    fields = {1: 5, 2: {1: int(uid), 2: 1, 3: {1: "IDC1", 2: 500, 3: reg}}}
    return create_packet(create_proto(fields).hex(), _CGU_br_prefix(reg), key, iv)


def team_fresh(account_id: int, key: bytes, iv: bytes) -> bytes:
    fields = {1: 17, 2: {1: int(account_id)}}
    return create_packet(create_proto(fields).hex(), "0515", key, iv)


def start_match_team(account_id: int, key: bytes, iv: bytes, region="BD") -> bytes:
    return CGU_start_match(account_id, key, iv, region)


# ==================== BATTLE ROYALE START PACKET ====================
BR_HEX = (
    "080112ac0d0a0101100f3a0a0a04494443311a0242443a0a0a04494443321a0242443a0a0a04494443331a024244"
    "40064a0901090a0b1219202729580162bd0c0a800130384642413333423433323244433232303230333230303132"
    "32323130303031303038453030303330303841303032344235383634394234313330324437423434363736323531"
    "34303030313034303765306130643834383065373438633366366161303439643430303030303066663038306130"
    "353031636163666131366410c6011ab9037e585c541303054d51000b5c545102560057050309525a085207085303"
    "0057550101545600000b051204014f7d5c4045491a051d04191009034c01567c77025a6842627e7a63494477675b"
    "79770e7708647b007c7c081302447b5d635174567c4f7f677f76565074744c5a7b515c5a5b515063450812535f5d"
    "4c1e63791d754541044c646a6640014346504b594564134b7849470b6c7e7d5b466a1e46090d1104024908595078"
    "5761007e7e45067e410f5e0066567e427f520502734b000c130a494502601c5362621e6a0b71426f5a405343795a"
    "49197b1a5a4840790c13034c197349517642174051597f5c6f4342435e5a030008644a05435c790e1b084c606973"
    "791e40646217505d687b484c7f707a185269057943400005081302004d0700640a007370405d714943584261057a"
    "6655016c70797c6a7f7c0c16034f701a015563610475431b015e0558670553401a5a037413771b66000f16054956"
    "4a7f50477b697304606c0541696876046346561e464a047f74750c1300054d447705135059437e5579435e65674a"
    "434500074a7b0240597c4f700d12054e5a4746597b5e5f5b704250405c1e64745041537b61451a08616a44052204"
    "7b5f5d5d300c3a1a1101404b4202020201041511647b7163746e7c5b57725d5550534207312e3133322e39480650"
    "015ab1050362625351"
)


async def start_game_battle_royale(region: str, client_version: str, writer: asyncio.StreamWriter, key: bytes, iv: bytes):
    packet = bytes.fromhex(BR_HEX)
    try:
        proto = CGUFF_pb2.StartMatch()
        proto.ParseFromString(packet)
        if hasattr(proto, "main") and hasattr(proto.main, "region_list") and len(proto.main.region_list) > 0:
            proto.main.region_list[0].region = region
            if len(proto.main.region_list) > 1:
                proto.main.region_list[1].region = region
        if hasattr(proto, "main") and hasattr(proto.main, "client_version"):
            proto.main.client_version.remote_version = client_version
        packet = proto.SerializeToString()
    except Exception:
        pass

    enc = (await aes_encrypt(packet, key, iv)).hex()
    plen = len(enc) // 2
    hl = hex(plen)[2:]
    hl = hl if len(hl) > 1 else "0" + hl
    reg = str(region or "BD").upper()
    pfx = "0319" if reg == "BD" else ("0314" if reg == "IND" else "0315")
    final = bytes.fromhex(pfx + "0" * (8 - len(hl)) + hl + enc)
    writer.write(final)
    await writer.drain()
    bot_state.log(f"[SEARCH] BR Search Sent ({plen}B | Region: {reg})", "info")


# ==================== CLAN / GUILD JOIN ====================
def _create_clan_payload(clan_id: str) -> Optional[bytes]:
    try:
        raw = encode_varint(0x08) + encode_varint(int(clan_id))
        return AES.new(AES_KEY, AES.MODE_CBC, AES_IV).encrypt(pad(raw, AES.block_size))
    except Exception:
        return None


def _build_clan_headers(jwt_token: str, host: str, server_time: int = 0) -> Dict[str, str]:
    return {
        "User-Agent": "UnityPlayer/2022.3.47f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "Authorization": f"Bearer {jwt_token}",
        "Content-Type": "application/x-www-form-urlencoded",
        "X-GA": "v1 1",
        "X-GA-SV": str(int(server_time or time.time())),
        "ReleaseVersion": "OB56",
        "X-Unity-Version": "2022.3.47f1",
        "Host": host,
    }


async def join_clan(jwt_token: str, clan_id: str, region: str = "BD", server_url: Optional[str] = None, server_time: int = 0) -> Tuple[bool, str]:
    try:
        reg = str(region or "BD").upper()
        payload = _create_clan_payload(clan_id)
        if not payload:
            return False, "Payload construction failed"
        primary = _normalize_server_url(server_url, reg)
        urls = [primary]
        reg_def = _default_client_url(reg)
        if reg_def and reg_def not in urls:
            urls.append(reg_def)
        if reg == "IND" and "https://client.ind.freefiremobile.com" not in urls:
            urls.append("https://client.ind.freefiremobile.com")

        hc = _get_app_http_client()
        last_err = ""
        for burl in urls:
            host = burl.replace("https://", "").replace("http://", "").split("/")[0]
            url = f"{burl.rstrip('/')}/RequestJoinClan"
            hdrs = _build_clan_headers(jwt_token, host, server_time)
            for _att in range(2):
                try:
                    resp = await hc.post(url, headers=hdrs, content=payload, timeout=15.0)
                    body_err = br_engine._decode_clan_error_text(resp.content)
                    if resp.status_code == 200 and not any(k in body_err.upper() for k in ("BR_CLAN_", "NF_CLAN_", "ERR_")):
                        bot_state.log(f"[CLAN] Join Request Sent for Guild {clan_id} ({reg})", "success")
                        return True, ""
                    err_msg = body_err or f"HTTP {resp.status_code}"
                    last_err = err_msg
                    if "ALREADY_IN" in err_msg.upper():
                        return True, err_msg
                    if resp.status_code == 400 and br_engine._clan_is_permanent_err(err_msg):
                        return False, err_msg
                    if resp.status_code < 500:
                        break
                except Exception as exc:
                    exc_cls = type(exc).__name__
                    exc_txt = str(exc).strip()
                    last_err = f"{exc_cls}: {exc_txt}" if exc_txt else exc_cls
                if _att == 0:
                    await asyncio.sleep(0.5)

        # Fallback through configured proxies if direct egress hit network/5xx failure
        try:
            import requests as _req
            from guest_generator import load_guest_gen_proxies, _parse_proxy_dict
            for p_spec in load_guest_gen_proxies()[:2]:
                p_dict = _parse_proxy_dict(p_spec)
                if not p_dict:
                    continue
                burl = urls[0]
                host = burl.replace("https://", "").replace("http://", "").split("/")[0]
                url = f"{burl.rstrip('/')}/RequestJoinClan"
                hdrs = _build_clan_headers(jwt_token, host, server_time)
                def _post_proxy():
                    return _req.post(url, headers=hdrs, data=payload, proxies=p_dict, timeout=12, verify=False)
                pr = await asyncio.to_thread(_post_proxy)
                p_err = br_engine._decode_clan_error_text(pr.content)
                if pr.status_code == 200 and not any(k in p_err.upper() for k in ("BR_CLAN_", "NF_CLAN_", "ERR_")):
                    bot_state.log(f"[CLAN] Join Request Sent via proxy for Guild {clan_id} ({reg})", "success")
                    return True, ""
                p_msg = p_err or f"HTTP {pr.status_code}"
                last_err = p_msg
                if "ALREADY_IN" in p_msg.upper():
                    return True, p_msg
                if pr.status_code == 400 and br_engine._clan_is_permanent_err(p_msg):
                    return False, p_msg
        except Exception:
            pass
        return False, last_err or "RequestJoinClan unreachable"
    except Exception as e:
        return False, str(e)


# ==================== UDP MATCH RUNNER (BATTLE ROYALE) ====================
async def uleb_encode(n: int) -> bytes:
    res = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            res.append(b | 0x80)
        else:
            res.append(b)
            break
    return bytes(res)


async def zigzag_encode_signed(n: int) -> bytes:
    val = (n << 1) ^ (n >> 31)
    return await uleb_encode(val & 0xFFFFFFFF)


async def has_ssan_zig(n: int) -> bytes:
    return await uleb_encode(n)


async def tea_enc(v0: int, v1: int, k0: int, k1: int, k2: int, k3: int) -> Tuple[int, int]:
    delta = 0x9E3779B9
    s = 0
    MASK = 0xFFFFFFFF
    for _ in range(32):
        s = (s + delta) & MASK
        v0 = (v0 + ((((v1 << 4) & MASK) + k0) ^ ((v1 + s) & MASK) ^ (((v1 >> 5) & MASK) + k1))) & MASK
        v1 = (v1 + ((((v0 << 4) & MASK) + k2) ^ ((v0 + s) & MASK) ^ (((v0 >> 5) & MASK) + k3))) & MASK
    return v0, v1


async def tea_cbc_encrypt(padded: bytes, key_bytes: bytes) -> bytes:
    k = struct.unpack(">4I", key_bytes[:16])
    blocks = [padded[i:i + 8] for i in range(0, len(padded), 8)]
    out = bytearray()
    iv0 = iv1 = 0
    for blk in blocks:
        v0, v1 = struct.unpack(">2I", blk)
        v0 ^= iv0
        v1 ^= iv1
        ev0, ev1 = await tea_enc(v0, v1, *k)
        out += struct.pack(">2I", ev0, ev1)
        iv0, iv1 = ev0, ev1
    return bytes(out)


async def crc7_buff(crc: int, buf: bytes) -> int:
    for b in buf:
        crc ^= b
        for _ in range(8):
            if crc & 1:
                crc = (crc >> 1) ^ 0x8C
            else:
                crc >>= 1
    return crc & 0x7F


async def sv_frame(msg_key: int, layout: list, so: int, cmd: int, oid: Optional[int], flags: int,
                   content: bytes, key: bytes, encrypted: bool = True) -> bytes:
    hdr = bytearray([msg_key, 0, cmd & 0xFF, (cmd >> 8) & 0xFF])
    if oid is not None:
        hdr.append(oid & 0xFF)
    hdr.append(flags & 0xFF)
    tot = len(content)
    hdr.extend([tot & 0xFF, (tot >> 8) & 0xFF])
    raw = bytes(hdr) + content
    pad_len = (8 - (len(raw) % 8)) % 8
    padded = raw + bytes([pad_len] * pad_len) if pad_len else raw
    body = await tea_cbc_encrypt(padded, key) if encrypted else padded
    pkt = bytearray([0x5A, 0, len(body) & 0xFF, (len(body) >> 8) & 0xFF]) + body
    pkt[1] = await crc7_buff(0, pkt[2:])
    return bytes(pkt)


async def build_hello_packet(text: str, key: bytes, match_code: Any) -> str:
    content = text.encode("utf-8")
    pkt = await sv_frame(0x5B, [1, 2], 0, 1, 0, 0, content, key, encrypted=True)
    return pkt.hex()


async def build_match_startup_packets(token: str, udp_key: str, match_code: Any, account_id: Any,
                                      block_val: Any, server_ip="", region="BD",
                                      client_version="1.135.2", access_token="",
                                      client_version_code="2019121492") -> Tuple[str, str]:
    token = token.strip()
    key_bytes = bytes.fromhex(udp_key)
    code_digits = [int(ch) for ch in str(match_code).strip() if ch.isdigit()] or [3, 0, 1, 4, 2]
    thunder_jwt = token[:660] if len(token) > 660 else token
    sharma_jwt = token[660:] if len(token) > 660 else ""
    eth = thunder_jwt.encode() if isinstance(thunder_jwt, str) else thunder_jwt
    esh = sharma_jwt.encode() if isinstance(sharma_jwt, str) else sharma_jwt
    p447_0_body = await has_ssan_zig(len(eth)) + eth + b"\x00\x00"
    clean_acc = access_token.strip().encode() if isinstance(access_token, str) else (access_token or b"")
    p447_1_body = b"\x00" + await has_ssan_zig(len(clean_acc)) + clean_acc + await has_ssan_zig(437) + (b"\x00" * 437)

    reg = str(region or "BD").upper()
    cc2 = "IN" if reg == "IND" else (reg[:2] or "ID")
    client_launch_ticks = int((time.time() - 45.0) * 10000000) + 621355968000000000
    cv = str(client_version or "1.135.2")
    cvc = str(client_version_code or "2019121492")
    mid = bytes.fromhex("0000000000000102020101") + await has_ssan_zig(len(cc2)) + cc2.encode()
    mid += bytes.fromhex("0002030001000004")
    mid += await has_ssan_zig(len(cv)) + cv.encode()
    mid += await has_ssan_zig(len(cvc)) + cvc.encode()
    mid += b"\x00"
    mid += bytes.fromhex("000000000000010000000000000000000000000100000000000100020000000200")
    mid += await has_ssan_zig(client_launch_ticks) + b"\x02\x00"
    clean_ip = server_ip.split(":")[0] if server_ip else "0.0.0.0"
    mid += await has_ssan_zig(len(clean_ip)) + clean_ip.encode()
    mid += await has_ssan_zig(len(esh)) + esh

    acc_int = int(account_id) if str(account_id).isdigit() else 0
    blk_int = int(block_val) if str(block_val).isdigit() else 0
    tg = (
        await uleb_encode(acc_int) + await uleb_encode(blk_int) +
        await uleb_encode(1) + await uleb_encode(BR_MODE_ID) +
        await uleb_encode(blk_int) + await uleb_encode(BR_MAP_ID) + mid
    )

    process_0 = await sv_frame(0x5E, code_digits, 2, 447, 0, 1, p447_0_body, key_bytes)
    process_1 = await sv_frame(0x5E, code_digits, 2, 447, 1, 1, p447_1_body, key_bytes)
    loading = await sv_frame(0x5A, code_digits, 2, 448, 2, 1, tg, key_bytes)
    return f"{process_0.hex()}|{process_1.hex()}", loading.hex()


async def play_game(server_ip_port: str, thunder: str, sharma: str, udp_key: str, match_code: Any,
                    account_id: Any, player_region: str, client_version: str,
                    key: bytes, iv: bytes, match_index: int, on_match_complete=None):
    """
    Asynchronous UDP match session for Free Fire Battle Royale.
    Delivers handshake, anti-AFK fire, ping, detects match finish, and increments glory.
    """
    t0 = time.time()
    sock = None
    uid_str = str(account_id)
    completed = False
    stop_event = asyncio.Event()

    try:
        if ":" not in server_ip_port:
            bot_state.log(f"[MATCH #{match_index}] Invalid server: {server_ip_port}", "error")
            return
        ip, port_s = server_ip_port.split(":", 1)
        port = int(port_s)
        rip = await resolve_host_cloudflare(ip)
        loop = asyncio.get_event_loop()

        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.bind(("0.0.0.0", 0))
        except Exception:
            pass
        optimize_udp_socket(sock)
        sock.setblocking(False)

        udp_key_bytes = bytes.fromhex(udp_key)
        hello_hex = await build_hello_packet(f"{account_id}_2585", udp_key_bytes, match_code)
        await loop.sock_sendto(sock, bytes.fromhex(hello_hex), (rip, port))

        bot_state.log(f"[MATCH #{match_index}] UDP Handshake -> {server_ip_port} (DNS: {rip})", "info")

        # Deliver thunder (CMD 447 splits) and sharma (CMD 448)
        await asyncio.sleep(0.3)
        for idx_t, t_hex in enumerate(str(thunder).split("|")):
            if t_hex:
                await loop.sock_sendto(sock, bytes.fromhex(t_hex), (rip, port))
                await asyncio.sleep(0.01)
        await asyncio.sleep(0.2)
        await loop.sock_sendto(sock, bytes.fromhex(sharma), (rip, port))
        bot_state.log(f"[MATCH #{match_index}] Startup Packets Delivered", "success")

        # UDP KeepAlive Ping loop
        async def keepalive_loop():
            while not stop_event.is_set():
                try:
                    ping_pkt = await sv_frame(0x6D, [1, 2], 0, 1, 0, 0, b"\x01", udp_key_bytes)
                    await loop.sock_sendto(sock, ping_pkt, (rip, port))
                except Exception:
                    pass
                await asyncio.sleep(3.0)

        # Anti-AFK Fire action loop
        async def anti_afk_loop():
            while not stop_event.is_set():
                try:
                    await asyncio.sleep(random.uniform(2.0, 4.0))
                    fire_pkt = await sv_frame(0x68, [1, 2], 0, 104, 0, 0, b"\x01\x00", udp_key_bytes)
                    await loop.sock_sendto(sock, fire_pkt, (rip, port))
                except Exception:
                    pass

        ping_task = asyncio.create_task(keepalive_loop())
        afk_task = asyncio.create_task(anti_afk_loop())

        last_activity = time.time()
        while time.time() - t0 < MAX_MATCH_DURATION:
            if bot_state.is_paused(uid_str):
                break
            try:
                resp, _ = await asyncio.wait_for(loop.sock_recvfrom(sock, 65535), timeout=2.0)
                if resp:
                    last_activity = time.time()
                    if len(resp) > 8:
                        # Inspect frame CMD
                        cmd = resp[2] | (resp[3] << 8) if len(resp) >= 4 else 0
                        if cmd in [103, 107]:
                            bot_state.log(f"[MATCH #{match_index}] Server Match Finished! (CMD: {cmd})", "success")
                            completed = True
                            await add_glory(1)
                            break
            except asyncio.TimeoutError:
                if time.time() - last_activity > MATCH_IDLE_TIMEOUT:
                    bot_state.log(f"[MATCH #{match_index}] Natural Match Complete (Idle Timeout)", "success")
                    completed = True
                    await add_glory(1)
                    break
            except Exception:
                await asyncio.sleep(0.5)

        stop_event.set()
        ping_task.cancel()
        afk_task.cancel()

    except Exception as e:
        bot_state.log(f"[MATCH #{match_index}] Match error: {e}", "error")
    finally:
        stop_event.set()
        if sock:
            try:
                sock.close()
            except Exception:
                pass
        await _dec_match(uid_str)
        if completed:
            bot_state.increment_match(uid_str)
            if on_match_complete:
                try:
                    asyncio.create_task(on_match_complete())
                except Exception:
                    pass
        rem = await _get_match_count(uid_str)
        bot_state.update_status(uid_str, "IN_MATCH" if rem > 0 else "ONLINE", rem)


# ==================== AUTHENTICATION & LOGIN WORKFLOW (LEVEL-UP-OUT) ====================
_VER_CACHE: Optional[Tuple[str, str, str]] = None
_VER_CACHE_TIME: float = 0.0

async def _get_version_config_cached() -> Tuple[str, str, str]:
    global _VER_CACHE, _VER_CACHE_TIME
    if _VER_CACHE and (time.time() - _VER_CACHE_TIME) < 7200.0:
        return _VER_CACHE
    try:
        cli = _get_app_http_client()
        r = await cli.get(
            "https://version.ggwhitehawk.com/live/ver.php"
            "?version=1.135.1&lang=hi&device=android&channel=android"
            "&appstore=googleplay&region=BD&whitelist_version=1.3.0&whitelist_sp_version=1.0.0"
        )
        if r.status_code == 200:
                d = r.json()
                rel = d.get("latest_release_version") or "OB56"
                cv = d.get("remote_version") or "1.135.2"
                su = d.get("server_url") or "https://loginbp.ppmainecoonghj.com/"
                _VER_CACHE = (rel, cv, su)
                _VER_CACHE_TIME = time.time()
                return _VER_CACHE
    except Exception:
        pass
    return ("OB56", "1.135.2", "https://loginbp.ppmainecoonghj.com/")


def _extract_raw_key_iv(resp_bytes: bytes, offset: int = 0) -> Tuple[bytes, bytes]:
    try:
        buf = resp_bytes[offset:]
        pos = 0
        raw_fields = {}
        while pos < len(buf):
            tag, pos = decode_varint(buf, pos)
            if tag is None:
                break
            fn, wt = tag >> 3, tag & 7
            if wt == 0:
                _, pos = decode_varint(buf, pos)
            elif wt == 2:
                ln, pos = decode_varint(buf, pos)
                if ln is None or pos + ln > len(buf):
                    break
                raw_fields[fn] = buf[pos:pos + ln]
                pos += ln
            elif wt == 1:
                pos += 8
            elif wt == 5:
                pos += 4
            else:
                break
        for kf, vf in ((22, 23), (24, 25), (6, 7)):
            k = raw_fields.get(kf)
            v = raw_fields.get(vf)
            if isinstance(k, (bytes, bytearray)) and len(k) == 16 and isinstance(v, (bytes, bytearray)) and len(v) == 16:
                return bytes(k), bytes(v)
    except Exception:
        pass
    return AES_KEY, AES_IV


async def get_payload(access_token: str, open_id: str, platform: Any, version: str,
                      lang_code="en", region="BD", uid_hint: Optional[str] = None) -> Tuple[bytes, bytes]:
    dev = _get_device_for_uid(str(uid_hint or open_id))
    return build_login_and_data_payloads(
        access_token, open_id, platform, version, lang_code=lang_code, region=region,
        client_ip=dev.get("client_ip"), device_id=dev.get("unique_device_id")
    )


async def gl_major_login(payload: bytes, login_url: str, release_version: str) -> Optional[Any]:
    url = f"{login_url.rstrip('/')}/MajorLogin"
    hdrs = {
        "Host": "loginbp.ppmainecoonghj.com",
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "Authorization": "Bearer ",
        "Content-Type": "application/x-www-form-urlencoded",
        "ReleaseVersion": release_version,
        "User-Agent": "UnityPlayer/2022.3.47f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
        "X-GA": "v1 1",
        "X-GA-SV": str(int(time.time())),
        "X-Unity-Version": "2022.3.47f1",
    }
    _BAN_STATUS = {2, 3, 8, 9, 10, 14, 15}
    _BAN_WORDS = ("protection bypass", "ban", "suspend", "frozen", "freeze", "terminated", "block", "disabled", "restricted")
    try:
        ssl_ctx = ssl.create_default_context()
        ssl_ctx.check_hostname = False
        ssl_ctx.verify_mode = ssl.CERT_NONE
        conn = aiohttp.TCPConnector(family=socket.AF_INET, ssl=ssl_ctx)
        async with aiohttp.ClientSession(connector=conn, timeout=aiohttp.ClientTimeout(total=12)) as s:
            async with s.post(url, headers=hdrs, data=payload) as r:
                if r.status != 200:
                    return None
                resp_bytes = await r.read()
                low_raw = resp_bytes.decode("latin1", errors="ignore").lower()
                if any(w in low_raw for w in ("protection bypass", "suspended", "account banned")):
                    return "BANNED"
                best = None
                best_score = -1
                best_off = 0
                for off in [0, 64, 48, 32, 80, 16, 128, 8, 96, 60, 56, 40, 24, 20]:
                    if off >= len(resp_bytes):
                        continue
                    cb = resp_bytes[off:]
                    cand = decode_protobuf_dict(cb)
                    if not cand:
                        continue
                    keys = set(cand.keys())
                    has_jwt = ("8" in keys) or (8 in keys)
                    has_url = ("10" in keys) or (10 in keys)
                    if not has_jwt:
                        st = cand.get("2", {}).get("data") if isinstance(cand.get("2"), dict) else cand.get("2")
                        msg = cand.get("5", {}).get("data") if isinstance(cand.get("5"), dict) else cand.get("5")
                        if st in _BAN_STATUS or (msg and any(w in str(msg).lower() for w in _BAN_WORDS)):
                            return "BANNED"
                    score = len(cand) + (100 if has_jwt else 0) + (50 if has_url else 0)
                    if score > best_score:
                        best = cand
                        best_score = score
                        best_off = off
                    if has_jwt and has_url:
                        break
                if best:
                    ak, iv = _extract_raw_key_iv(resp_bytes, best_off)
                    best["__AES_AK__"] = ak
                    best["__IV_I__"] = iv
                return best
    except Exception:
        return None


async def gl_get_login_data(payload: bytes, jwt_token: str, server_url: str, release_version: str) -> Optional[dict]:
    _base = (server_url or "https://clientbp.ppmainecoonghj.com").rstrip("/")
    url = f"{_base}/GetLoginData"
    _host = _base.replace("https://", "").replace("http://", "").split("/")[0] or "clientbp.ppmainecoonghj.com"
    hdrs = {
        "Host": _host,
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "Authorization": f"Bearer {jwt_token}",
        "Content-Type": "application/x-www-form-urlencoded",
        "ReleaseVersion": release_version,
        "User-Agent": "UnityPlayer/2022.3.47f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
        "X-GA": "v1 1",
        "X-GA-SV": str(int(time.time())),
        "X-Unity-Version": "2022.3.47f1",
    }
    try:
        ssl_ctx = ssl.create_default_context()
        ssl_ctx.check_hostname = False
        ssl_ctx.verify_mode = ssl.CERT_NONE
        conn = aiohttp.TCPConnector(family=socket.AF_INET, ssl=ssl_ctx)
        async with aiohttp.ClientSession(connector=conn, timeout=aiohttp.ClientTimeout(total=10)) as s:
            async with s.post(url, headers=hdrs, data=payload) as r:
                if r.status != 200:
                    return None
                content = await r.read()
                for off in [0, 64, 48, 32, 80, 16, 128, 8]:
                    if off >= len(content):
                        continue
                    cand = decode_protobuf_dict(content[off:])
                    if cand and len(cand) >= 3:
                        return cand
        return None
    except Exception:
        return None


async def process_account_uid_pass(uid: str, password: str, region_override: Optional[str] = None) -> Optional[Any]:
    cached = cache_get(str(uid))
    if cached:
        return cached

    region = (region_override or "BD").upper()

    # Fast-path: Check accounts.json for freshly generated account token
    if os.path.exists(ACCOUNTS_FILE):
        try:
            with open(ACCOUNTS_FILE, "r", encoding="utf-8") as f:
                acc_list = json.load(f)
                if isinstance(acc_list, list):
                    for acc in acc_list:
                        if str(acc.get("uid")) == str(uid) and acc.get("jwt_token"):
                            ak = acc.get("aes_ak")
                            if isinstance(ak, str) and ak:
                                try: ak = bytes.fromhex(ak)
                                except Exception: ak = AES_KEY
                            elif not isinstance(ak, (bytes, bytearray)):
                                ak = AES_KEY
                            iv = acc.get("iv_i")
                            if isinstance(iv, str) and iv:
                                try: iv = bytes.fromhex(iv)
                                except Exception: iv = AES_IV
                            elif not isinstance(iv, (bytes, bytearray)):
                                iv = AES_IV
                            account_data = {
                                "uid": str(uid),
                                "password": password or str(acc.get("password")),
                                "account_id": str(acc.get("account_id") or uid),
                                "nickname": acc.get("name") or _generate_xirus_guest_name(),
                                "region": (region_override or acc.get("region") or region).upper(),
                                "level": int(acc.get("level", 2) or 2),
                                "exp": int(acc.get("exp", 48) or 48),
                                "likes": int(acc.get("likes", 0) or 0),
                                "token": acc["jwt_token"],
                                "server_url": acc.get("server_url") or "https://clientbp.ppmainecoonghj.com",
                                "functional_addrs": acc.get("functional_addrs") or "202.81.106.94:39698",
                                "informational_addrs": acc.get("informational_addrs") or "202.81.106.13:39800",
                                "access_token": acc.get("access_token", ""),
                                "aes_ak": ak,
                                "iv_i": iv,
                                "server_time": int(acc.get("server_time") or time.time()),
                            }
                            cache_set(str(uid), account_data)
                            return account_data
        except Exception:
            pass

    release_v, app_version, login_url = await _get_version_config_cached()
    _BAN_CODES = {1013, 1014, 1015, 10013, 10014, 10015, 4026531857}
    _BAN_WORDS = ("ban", "suspend", "frozen", "freeze", "terminated", "blocked", "disabled", "restricted")

    try:
        # 1. Grant Token (LEVEL-UP-OUT path with ban check)
        access_token = open_id = None
        platform = 4
        cli = _get_app_http_client()
        if True:
            hdrs_grant = {
                "Host": "100067.connect.garena.com",
                "User-Agent": "Dalvik/2.1.0 (Linux; U; Android 12; SM-G998B Build/SP1A.210812.016)",
                "Content-Type": "application/x-www-form-urlencoded",
                "Accept-Encoding": "gzip, deflate, br",
                "Connection": "close",
            }
            grant_data = {
                "uid": str(uid),
                "password": password,
                "response_type": "token",
                "client_type": "2",
                "client_secret": HEX_KEY,
                "client_id": "100067",
            }
            for attempt in range(4):
                resp = await cli.post("https://100067.connect.garena.com/oauth/guest/token/grant", headers=hdrs_grant, data=grant_data)
                if resp.status_code == 403:
                    return "BANNED"
                if resp.status_code == 200:
                    rj = resp.json()
                    open_id = rj.get("open_id")
                    access_token = rj.get("access_token")
                    platform = rj.get("platform", 4)
                    if open_id and access_token:
                        break
                    ec = rj.get("error_code") or rj.get("code") or rj.get("errno")
                    em = str(rj.get("error_message") or rj.get("msg") or "").lower()
                    if (ec in _BAN_CODES) or any(w in em for w in _BAN_WORDS):
                        return "BANNED"
                if resp.status_code == 429:
                    await asyncio.sleep(1.5 * (attempt + 1))
                    continue
                await asyncio.sleep(0.4)

            if not (open_id and access_token):
                return None

            # 2. Persistent Device + MajorLogin & GetLoginData Payloads
            dev = _get_device_for_uid(str(uid))
            major_payload, login_payload = build_login_and_data_payloads(
                access_token, open_id, platform, app_version, region=region,
                client_ip=dev.get("client_ip"), device_id=dev.get("unique_device_id")
            )
            res_json = await gl_major_login(major_payload, login_url, release_v)
            if res_json == "BANNED":
                return "BANNED"
            if not res_json:
                return None

            def _gd(rj, k):
                v = rj.get(str(k))
                if isinstance(v, dict) and "data" in v:
                    return v["data"]
                if k in rj and not isinstance(rj[k], dict):
                    return rj[k]
                return None

            jwt_token = _gd(res_json, 8)
            region_res = _gd(res_json, 2) or region
            server_url_raw = _normalize_server_url(_gd(res_json, 10), region_res)
            account_id = _gd(res_json, 1)
            server_time = _gd(res_json, 21)
            aes_ak = res_json.get("__AES_AK__") or AES_KEY
            iv_i = res_json.get("__IV_I__") or AES_IV

            if not jwt_token:
                return None

            # 3. GetLoginData (real functional_addrs, informational_addrs, level, exp, nickname)
            ld_res = await gl_get_login_data(login_payload, jwt_token, server_url_raw, release_v)
            def _gf(k, d=None):
                if not ld_res:
                    return d
                v = ld_res.get(str(k))
                if isinstance(v, dict) and "data" in v:
                    return v["data"]
                return v if v is not None else d

            nickname = _gf(4) or _generate_xirus_guest_name()
            level = int(_gf(6, 1) or 1)
            exp = int(_gf(7, 0) or 0)
            likes = int(_gf(8, 0) or 0)
            func_addrs = _gf(14) or "202.81.106.94:39698"
            info_addrs = _gf(32) or "202.81.106.13:39800"

            account_data = {
                "uid": str(uid),
                "password": password,
                "account_id": str(account_id or uid),
                "nickname": nickname,
                "region": str(region_res or region).upper(),
                "level": level,
                "exp": exp,
                "likes": likes,
                "token": jwt_token,
                "server_url": server_url_raw,
                "functional_addrs": func_addrs,
                "informational_addrs": info_addrs,
                "access_token": access_token,
                "aes_ak": aes_ak,
                "iv_i": iv_i,
                "server_time": int(server_time) if (server_time and str(server_time).isdigit()) else int(time.time()),
            }

            cache_set(str(uid), account_data)
            return account_data

    except Exception as e:
        bot_state.log(f"Login error for {uid}: {e}", "error")
        return None


async def refresh_account_profile(account_data_or_uid: Any):
    try:
        uid = account_data_or_uid.get("uid") if isinstance(account_data_or_uid, dict) else str(account_data_or_uid)
        bot_state.log(f"Refreshing account profile: {uid}", "info")
    except Exception:
        pass


# ==================== ACCOUNT WORKER & SQUAD COORDINATION ====================
async def run_account_worker(account_data: dict, auth_uid: str, region_override: Optional[str] = None,
                             clan_override: Optional[str] = None, group_id: str = "default"):
    uid_str = str(account_data["uid"])
    account_id = str(account_data.get("account_id") or uid_str)
    region = (region_override or account_data.get("region") or "BD").upper()

    bot_state.register_account(
        uid=uid_str,
        nickname=account_data.get("nickname", _generate_xirus_guest_name()),
        region=region,
        level=account_data.get("level", 1),
        exp=account_data.get("exp", 0),
        likes=account_data.get("likes", 0),
        token=account_data.get("token"),
        auth_uid=auth_uid,
    )

    # Auto Join Clan / Guild if specified
    clan_id = clan_override or os.environ.get("AUTO_JOIN_CLAN_ID", "")
    if clan_id and account_data.get("token"):
        asyncio.create_task(join_clan(account_data["token"], clan_id))

    # Initialize Team Group State
    if group_id not in _team_states:
        _team_states[group_id] = {
            "lock": asyncio.Lock(),
            "members_lock": asyncio.Lock(),
            "peers": {},
            "members": set(),
            "leader_uid": None,
            "group_id": group_id,
            "team_code": None,
            "status": "LOBBY",
        }

    team_state = _team_states[group_id]
    key = account_data.get("aes_ak", AES_KEY)
    iv = account_data.get("iv_i", AES_IV)

    play_matches = []

    # Team coordinator for Squad Leader
    async def _team_coordinator(writer: asyncio.StreamWriter):
        try:
            deadline = time.time() + TEAM_PEER_WAIT_TIMEOUT
            while time.time() < deadline:
                async with team_state["lock"]:
                    n = len(team_state["peers"])
                if n >= TEAM_BOTS or bot_state.is_paused(uid_str):
                    break
                await asyncio.sleep(0.05)

            async with team_state["lock"]:
                is_leader = (team_state["leader_uid"] == uid_str)
                peers_copy = dict(team_state["peers"])

            if not is_leader:
                return

            bot_state.log(f"[TEAM {group_id}] {uid_str} is Squad Leader! Creating BR squad...", "success")
            await asyncio.sleep(TEAM_READY_DELAY)

            # Send XIRUS MODZ BR Ranked Create Team Packet
            pkt = CGU_create_team(key, iv, region=region)
            if not writer.is_closing():
                writer.write(pkt)
                await writer.drain()

            await asyncio.sleep(TEAM_CREATE_WAIT)

            # Invite other 3 bots in group
            invite_targets = [int(p["account_id"]) for u, p in peers_copy.items() if u != uid_str and str(p.get("account_id")).isdigit()]
            for tuid in invite_targets:
                try:
                    inv = invite_player_in_team(tuid, key, iv, region=region)
                    if not writer.is_closing():
                        writer.write(inv)
                        await writer.drain()
                    bot_state.log(f"[TEAM {group_id}] Invited bot UID {tuid}", "info")
                except Exception:
                    pass
                await asyncio.sleep(0.02)

            # Loop sending ready and match start without spamming active search
            last_start_at = 0.0
            while not bot_state.is_paused(uid_str):
                if (time.time() - last_start_at) >= 3.0:
                    try:
                        rdy = ready_for_game(int(account_id), key, iv, region=region)
                        if not writer.is_closing():
                            writer.write(rdy)
                            await writer.drain()
                        await asyncio.sleep(0.15)
                        # Start BR Match
                        sm = CGU_start_match(int(account_id), key, iv, region=region)
                        if not writer.is_closing():
                            writer.write(sm)
                            await writer.drain()
                            last_start_at = time.time()
                            bot_state.log(f"[TEAM {group_id}] BR Match Search Started by Leader {uid_str}", "info")
                    except Exception:
                        pass
                await asyncio.sleep(0.5)

        except asyncio.CancelledError:
            pass
        except Exception as e:
            bot_state.log(f"Coordinator error: {e}", "error")

    # Gateway TCP Loop & Match Listener
    ka_task = None
    coord_task = None
    writer = None
    try:
        addrs = str(account_data.get("functional_addrs") or "202.81.106.94:39698").strip()
        if ":" in addrs:
            server_host, sport_s = addrs.split(":", 1)
            server_port = int(sport_s)
        else:
            server_host = addrs
            server_port = 39698

        rip = await resolve_host_cloudflare(server_host)
        reader, writer = await asyncio.wait_for(asyncio.open_connection(rip, server_port, family=socket.AF_INET), timeout=8.0)
        bot_state.register_writer(uid_str, writer)
        optimize_tcp_socket(writer.get_extra_info("socket"))

        # Send TCP Online startup token packet (XIRUS MODZ core logic)
        tcp_online = await build_tcp_startup_packet(
            account_id=account_id,
            token=account_data.get("token") or "",
            server_time=account_data.get("server_time") or int(time.time()),
            key=key,
            iv=iv,
            region=region,
            typ="OnLine"
        )
        writer.write(bytes.fromhex(tcp_online))
        await writer.drain()

        # Send initial keepalive
        ka = await send_keep_alive(region)
        if ka:
            writer.write(ka)
            await writer.drain()

        bot_state.log(f"[GATEWAY] Connected: {uid_str} (IP: {rip}:{server_port})", "success")
        bot_state.update_status(uid_str, "ONLINE")

        async def _keepalive_loop():
            while not bot_state.is_paused(uid_str):
                await asyncio.sleep(3.0)
                try:
                    if writer and not writer.is_closing():
                        ka_pkt = await send_keep_alive(region)
                        if ka_pkt:
                            writer.write(ka_pkt)
                            await writer.drain()
                except Exception:
                    break

        ka_task = asyncio.create_task(_keepalive_loop())

        async with team_state["lock"]:
            team_state["peers"][uid_str] = {"writer": writer, "account_id": account_id}
            if team_state["leader_uid"] is None or uid_str < str(team_state["leader_uid"]):
                team_state["leader_uid"] = uid_str

        # Launch Squad Coordinator if leader
        coord_task = asyncio.create_task(_team_coordinator(writer))

        # Main read loop (with Free Fire TCP frame reassembly)
        recv_buf = bytearray()
        async def _read_next_frame():
            while True:
                if len(recv_buf) >= 5:
                    if recv_buf[1] == 0:
                        flen = int.from_bytes(recv_buf[2:5], "big")
                        total_len = 5 + flen
                        if 0 < flen <= 65536:
                            while len(recv_buf) < total_len:
                                more = await asyncio.wait_for(reader.read(8192), timeout=2.0)
                                if not more:
                                    return b""
                                recv_buf.extend(more)
                            frame = bytes(recv_buf[:total_len])
                            del recv_buf[:total_len]
                            return frame
                    frame = bytes(recv_buf)
                    recv_buf.clear()
                    return frame
                if recv_buf:
                    try:
                        more = await asyncio.wait_for(reader.read(8192), timeout=0.15)
                        if not more:
                            return b""
                        recv_buf.extend(more)
                        continue
                    except asyncio.TimeoutError:
                        frame = bytes(recv_buf)
                        recv_buf.clear()
                        return frame
                chunk = await asyncio.wait_for(reader.read(8192), timeout=1.0)
                if not chunk:
                    return b""
                recv_buf.extend(chunk)

        while not bot_state.is_paused(uid_str):
            try:
                data = await _read_next_frame()
            except asyncio.TimeoutError:
                continue
            if not data:
                break

            hex_data = data.hex()

            # Handle Team Invite (CMD 0500)
            if hex_data.startswith("05") and len(data) > 10:
                try:
                    # Accept invite if received from leader
                    if team_state["leader_uid"] != uid_str:
                        acc = accept_team_invite(int(team_state["leader_uid"] or 0), group_id, key, iv, region=region)
                        if not writer.is_closing():
                            writer.write(acc)
                            await writer.drain()
                        rdy = ready_for_game(int(account_id), key, iv, region=region)
                        if not writer.is_closing():
                            writer.write(rdy)
                            await writer.drain()
                        bot_state.log(f"[TEAM {group_id}] {uid_str} Accepted Squad Invite", "success")
                except Exception:
                    pass
                continue

            # Handle Match Found (CMD 0300)
            if hex_data.startswith("0300") and len(data) >= 150:
                bot_state.log(f"[MATCH FOUND] Gateway dispatched match to {uid_str}!", "success")
                try:
                    body = data[5:]
                    dec = decode_protobuf_dict(body)
                    r5 = dec.get("5", {}).get("data", {}) if isinstance(dec.get("5"), dict) else {}
                    server_ip_port = r5.get("2", {}).get("data")
                    udp_key = r5.get("3", {}).get("data")
                    token = r5.get("4", {}).get("data")
                    match_code = dec.get("42", {}).get("data") or r5.get("42", {}).get("data") or "30142"
                    block_val = r5.get("1", {}).get("data") or 0

                    if server_ip_port and udp_key and token:
                        thunder, sharma = await build_match_startup_packets(
                            token=token,
                            udp_key=udp_key,
                            match_code=match_code,
                            account_id=account_id,
                            block_val=block_val,
                            server_ip=server_ip_port,
                            region=region,
                            client_version="1.135.2",
                        )

                        match_index = await _inc_match(uid_str)
                        bot_state.increment_match_started()
                        bot_state.update_status(uid_str, "IN_MATCH", await _get_match_count(uid_str))

                        new_match = asyncio.create_task(play_game(
                            server_ip_port=server_ip_port,
                            thunder=thunder,
                            sharma=sharma,
                            udp_key=udp_key,
                            match_code=match_code,
                            account_id=account_id,
                            player_region=region,
                            client_version="1.135.2",
                            key=key,
                            iv=iv,
                            match_index=match_index,
                            on_match_complete=lambda: refresh_account_profile(account_data),
                        ))
                        play_matches.append(new_match)
                except Exception as me:
                    bot_state.log(f"Match parsing error: {me}", "error")

        if coord_task and not coord_task.done():
            coord_task.cancel()
        if ka_task and not ka_task.done():
            ka_task.cancel()
        if writer and not writer.is_closing():
            writer.close()
            try:
                await writer.wait_closed()
            except Exception:
                pass

    except Exception as e:
        bot_state.log(f"Worker session error for {uid_str}: {e}", "error")
    finally:
        bot_state.update_status(uid_str, "OFFLINE")
        async with team_state["lock"]:
            team_state["peers"].pop(uid_str, None)


async def account_loop_guest(uid: str, password: str, region_override: Optional[str] = None,
                             clan_override: Optional[str] = None, group_id: str = "default"):
    uid_str = str(uid)
    bot_state.account_workers[uid_str] = asyncio.current_task()
    while True:
        try:
            bot_state.update_status(uid_str, "CONNECTING")
            ad = await process_account_uid_pass(uid_str, password, region_override)
            if ad == "BANNED":
                bot_state.update_status(uid_str, "ERROR")
                bot_state.log(f"[BANNED] Account {uid_str} banned — stopping worker", "error")
                break
            if not ad:
                bot_state.log(f"Login failed for {uid_str}. Retrying in 2s...", "warning")
                await asyncio.sleep(2)
                continue

            bot_state.log(f"[AUTHENTICATED] {uid_str} ({ad.get('nickname')}) | Group: {group_id}", "success")
            await run_account_worker(ad, uid_str, region_override, clan_override, group_id=group_id)
            await asyncio.sleep(0.15)

        except asyncio.CancelledError:
            bot_state.update_status(uid_str, "OFFLINE")
            break
        except Exception as e:
            bot_state.log(f"Loop error for {uid_str}: {e}", "error")
            await asyncio.sleep(1.5)


# ==================== FOUR-ACCOUNT SQUAD CREATION ====================
async def create_four_accounts(region: str, clan_id: str, count: int = 4, password_prefix: str = "XIRUSMODZ", owner_username: Optional[str] = None, bio_prefix: str = "", guest_prefix: str = DEFAULT_GUEST_PREFIX, timer_minutes: int = 0):
    bot_state.creating = True
    bot_state.create_progress = []
    bot_state.create_meta = {
        "active": True,
        "step": 1,
        "done": 0,
        "total": count,
        "region": region,
        "clan_id": str(clan_id),
        "started_at": time.time(),
        "stage_text": f"XIRUS MODZ · Connecting to {region}...",
    }

    def _prog(s: str):
        bot_state.create_progress.append(s)
        bot_state.create_meta["stage_text"] = str(s)
        low = str(s).lower()
        if any(k in low for k in ("generated", "active guest", "account ", "saving", "token")):
            bot_state.create_meta["step"] = max(2, bot_state.create_meta.get("step", 2))
        m = re.search(r"(\d+)\s*/\s*(\d+)", str(s))
        if m:
            try:
                bot_state.create_meta["done"] = min(count, int(m.group(1)))
                bot_state.create_meta["step"] = 2
            except Exception:
                pass
        bot_state.log(s, "info")

    try:
        loop = asyncio.get_running_loop()
        accounts: List[dict] = []
        seen_uids = set()
        attempt = 0
        max_retry_attempts = 20

        while len(accounts) < count and attempt < max_retry_attempts:
            attempt += 1
            need = count - len(accounts)
            _prog(f"[XIRUS MODZ] Generating bots {len(accounts)}/{count} ({region}, attempt #{attempt})...")
            bot_state.create_meta["step"] = 2
            bot_state.create_meta["done"] = len(accounts)
            bot_state.create_meta["stage_text"] = f"Generating accounts · {len(accounts)} / {count}"

            try:
                import guest_generator as _gg_chk
                _prev_names_len = len(getattr(_gg_chk, "_xirus_last_names", []))
            except Exception:
                _gg_chk = None
                _prev_names_len = 0

            try:
                batch = await loop.run_in_executor(
                    None,
                    lambda n_need=need: AccountGenerator.generate_batch(
                        count=n_need,
                        region=region,
                        prefix="xɪʀᴜꜱ",
                        active_mode=True,
                        callback=_prog,
                    )
                )
            except asyncio.CancelledError:
                raise
            except Exception as gen_exc:
                bot_state.log(f"[XIRUS MODZ] Group generation error: {gen_exc}", "error")
                batch = []

            captured_names = []
            if _gg_chk is not None:
                try:
                    captured_names = list(getattr(_gg_chk, "_xirus_last_names", [])[_prev_names_len:])
                except Exception:
                    captured_names = []

            if batch:
                for b_idx, a in enumerate(batch):
                    uid_k = str(a.get("uid") or "").strip()
                    if not uid_k or uid_k in seen_uids:
                        continue
                    seen_uids.add(uid_k)
                    cur_nm = str(a.get("name") or a.get("nickname") or "").strip()
                    if ("xɪʀᴜꜱ" not in cur_nm or "ᴍᴏᴅᴢ" not in cur_nm):
                        if b_idx < len(captured_names):
                            a["name"] = captured_names[b_idx]
                        else:
                            a["name"] = _generate_xirus_guest_name()
                    accounts.append(a)
                    bot_state.create_meta["done"] = min(count, len(accounts))
                    bot_state.create_meta["stage_text"] = f"Generated {len(accounts)} / {count} bots"

            if len(accounts) < count:
                _prog(f"[XIRUS MODZ] Group incomplete ({len(accounts)}/{count}) -> retrying in {int(GROUP_FAIL_RETRY_DELAY)}s...")
                bot_state.create_meta["stage_text"] = f"Group failed ({len(accounts)}/{count}) · retrying in {int(GROUP_FAIL_RETRY_DELAY)}s..."
                await asyncio.sleep(GROUP_FAIL_RETRY_DELAY)

        if len(accounts) < count:
            _prog(f"[XIRUS MODZ] Account generation stopped ({len(accounts)}/{count}). Please retry.")
            bot_state.create_meta["active"] = False
            return []

        bot_state.create_meta["done"] = len(accounts)
        bot_state.create_meta["step"] = 3
        bot_state.create_meta["stage_text"] = f"Preparing squad for guild {clan_id}..."

        # Pre-seed session cache with active tokens and real session keys
        pool_cached_entries = []
        for a in accounts:
            uid_s = str(a["uid"])
            tok_val = a.get("jwt_token") or a.get("token")
            if not tok_val:
                continue
            ak_val = a.get("aes_ak")
            if isinstance(ak_val, str) and ak_val:
                try: ak_val = bytes.fromhex(ak_val)
                except Exception: ak_val = AES_KEY
            elif not isinstance(ak_val, (bytes, bytearray)):
                ak_val = AES_KEY

            iv_val = a.get("iv_i")
            if isinstance(iv_val, str) and iv_val:
                try: iv_val = bytes.fromhex(iv_val)
                except Exception: iv_val = AES_IV
            elif not isinstance(iv_val, (bytes, bytearray)):
                iv_val = AES_IV

            st_val = int(a.get("server_time") or time.time())
            nick_clean = str(a.get("name") or a.get("nickname") or _generate_xirus_guest_name())

            entry = {
                "uid": uid_s,
                "password": str(a["password"]),
                "account_id": str(a.get("account_id") or uid_s),
                "nickname": nick_clean,
                "region": region,
                "level": int(a.get("level", 2) or 2),
                "exp": int(a.get("exp", 48) or 48),
                "likes": 0,
                "token": tok_val,
                "server_url": _normalize_server_url(a.get("server_url"), region),
                "functional_addrs": a.get("functional_addrs") or ("" if str(region).upper() == "IND" else "202.81.106.94:39698"),
                "informational_addrs": a.get("informational_addrs") or ("" if str(region).upper() == "IND" else "202.81.106.13:39800"),
                "access_token": a.get("access_token"),
                "auth_type": "guest",
                "auth_uid": uid_s,
                "auth_password": str(a["password"]),
                "release_version": "OB56",
                "client_version": "1.135.2",
                "aes_ak": ak_val,
                "iv_i": iv_val,
                "server_time": st_val,
            }
            _existing_c = br_engine.cache_get(uid_s) or cache_get(uid_s)
            if not entry.get("access_token") and isinstance(_existing_c, dict) and _existing_c.get("access_token"):
                entry["access_token"] = _existing_c["access_token"]
            if entry.get("access_token"):
                cache_set(uid_s, entry)
                br_engine.cache_set(uid_s, entry)
                pool_cached_entries.append(entry)

        cid_str = str(clan_id or "").strip()

        # Quick bounded pre-sync (max 5s) so Before Glory is locked cleanly before first match finishes
        if cid_str and cid_str.isdigit():
            try:
                bot_state.create_meta["stage_text"] = f"Syncing guild {cid_str} glory..."
                await asyncio.wait_for(fetch_clan_info_live(cid_str, region=region, force=True), timeout=5.0)
            except Exception:
                pass

        # Save to team file
        team_accounts = [
            {
                "uid": str(a["uid"]),
                "password": str(a["password"]),
                "account_id": str(a.get("account_id", "")),
                "nickname": str(a.get("name") or a.get("nickname") or _generate_xirus_guest_name()),
                "jwt_token": str(a.get("jwt_token") or a.get("token") or ""),
                "server_url": _normalize_server_url(a.get("server_url"), region),
                "functional_addrs": str(a.get("functional_addrs") or ""),
                "informational_addrs": str(a.get("informational_addrs") or ""),
                "server_time": int(a.get("server_time") or time.time()),
                "aes_ak": a.get("aes_ak", ""),
                "iv_i": a.get("iv_i", ""),
                "is_generated": True,
            }
            for a in accounts
        ]
        gid = save_team_file(clan_id, region, team_accounts)
        _prog(f"[XIRUS MODZ] Saved Team {gid} ({len(accounts)} bots)")

        if timer_minutes and int(timer_minutes) > 0:
            bot_state.group_timers[str(gid)] = {
                "group_id": str(gid),
                "clan_id": str(clan_id),
                "region": region,
                "count": count,
                "started_at": time.time(),
                "duration_minutes": int(timer_minutes),
                "status": "running",
                "bio_prefix": bio_prefix or DEFAULT_BIO_PREFIX,
                "guest_prefix": guest_prefix or DEFAULT_GUEST_PREFIX,
            }
            save_group_timers(bot_state.group_timers)
            schedule_group_timer(str(gid))
            _prog(f"[TIMER] Group {gid} (Clan {clan_id}) timer set for {timer_minutes} minutes")
        elif str(gid) in bot_state.group_timers:
            bot_state.group_timers.pop(str(gid), None)
            save_group_timers(bot_state.group_timers)

        bio_prefix = str(bio_prefix or "").strip() or load_bio_prefix() or DEFAULT_BIO_PREFIX

        async def _run_bio_phase():
            if not bio_prefix:
                return
            _prog(f"[BIO] Applying bio '{bio_prefix}' to {len(accounts)} bots...")
            async def _apply_bio_to_account(acc):
                uid_s = str(acc["uid"])
                tok_val = acc.get("jwt_token") or acc.get("token")
                if not tok_val:
                    return
                try:
                    res = await update_bio(tok_val, bio_prefix)
                    if res.get("ok"):
                        _prog(f"   [BIO OK] {uid_s}: bio set")
                    else:
                        _prog(f"   [BIO ERR] {uid_s}: {res.get('error', 'unknown')}")
                except Exception as e:
                    _prog(f"   [BIO EXC] {uid_s}: {e}")
            bio_tasks = [asyncio.create_task(_apply_bio_to_account(a)) for a in accounts]
            if bio_tasks:
                await asyncio.gather(*bio_tasks, return_exceptions=True)

        async def _run_pre_join_phase():
            if not (cid_str and cid_str.isdigit()):
                return
            bot_state.guild_join_feedback[cid_str] = {"ok": 0, "fail": 0, "errors": [], "updated_at": time.time()}
            _prog(f"[CLAN] Joining Guild {cid_str} ({region}) for {len(accounts)} bots...")
            async def _pre_join_account(idx_b, acc):
                uid_s = str(acc["uid"])
                tok_val = acc.get("jwt_token") or acc.get("token")
                if not tok_val:
                    return
                await asyncio.sleep(idx_b * 0.35)
                ok_j, err_j = await join_clan(
                    tok_val,
                    cid_str,
                    region=region,
                    server_url=acc.get("server_url"),
                    server_time=int(acc.get("server_time") or time.time()),
                )
                if not ok_j and not br_engine._clan_is_permanent_err(err_j):
                    await asyncio.sleep(1.2)
                    ok_j, err_j = await join_clan(
                        tok_val,
                        cid_str,
                        region=region,
                        server_url=acc.get("server_url"),
                        server_time=int(acc.get("server_time") or time.time()),
                    )
                if ok_j:
                    bot_state.record_join_feedback(cid_str, True)
                    br_engine._clan_state_add(f"{uid_s}:{cid_str}")
                    _prog(f"   [CLAN OK] {uid_s} joined Guild {cid_str}")
                else:
                    err_clean = str(err_j or "").strip()
                    bot_state.record_join_feedback(cid_str, False, err_clean)
                    _prog(f"   [CLAN WARN] {uid_s} -> {err_clean or 'will retry in worker'}")

            await asyncio.gather(*(_pre_join_account(idx_b, a) for idx_b, a in enumerate(accounts)), return_exceptions=True)
            try:
                hist = _load_clan_history()
                ch_fb = hist.setdefault(cid_str, {
                    "initial_total_glory": None,
                    "initial_weekly_glory": None,
                    "started_at": time.time(),
                    "history": [],
                    "last_info": {},
                })
                ch_fb["join_feedback"] = dict(bot_state.guild_join_feedback.get(cid_str) or {})
                hist[cid_str] = ch_fb
                _save_clan_history(hist)
            except Exception:
                pass

        await asyncio.gather(_run_pre_join_phase(), _run_bio_phase(), return_exceptions=True)

        # Launch workers for each bot (multi-core worker pool when started, direct asyncio fallback otherwise)
        _prog(f"[LAUNCH] Launching {len(accounts)} XIRUS MODZ BR Glory bot workers...")
        pool_accounts = []
        for i, a in enumerate(accounts):
            uid_s = str(a["uid"])
            acc_id_s = str(a.get("account_id") or uid_s)
            nick_s = str(a.get("name") or a.get("nickname") or _generate_xirus_guest_name())
            lvl_i = int(a.get("level", 2) or 2)
            exp_i = int(a.get("exp", 48) or 48)
            tok_s = a.get("jwt_token") or a.get("token")
            bot_state.register_account(
                uid=acc_id_s,
                nickname=nick_s,
                region=region,
                level=lvl_i,
                exp=exp_i,
                likes=0,
                token=tok_s,
                auth_uid=uid_s,
                group_id=gid,
                clan_id=str(clan_id),
            )
            bot_state.update_status(acc_id_s, "CONNECTING", 0)
            pool_accounts.append({
                "uid": uid_s,
                "account_id": acc_id_s,
                "password": str(a["password"]),
                "nickname": nick_s,
                "level": lvl_i,
                "exp": exp_i,
                "token": tok_s,
            })
            _clear_uids_stopped((uid_s, acc_id_s))
            if not squad_pool._started:
                _spawn_single_direct_worker(uid_s, a["password"], region, clan_id, gid)
                _prog(f"   [OK] Bot {i+1}/{len(accounts)} active ({nick_s} · {uid_s})")

        if squad_pool._started and pool_accounts:
            wid = squad_pool.start_squad(gid, str(clan_id), region, pool_accounts, pool_cached_entries)
            _prog(f"   [OK] Squad #{gid} ({len(pool_accounts)} bots) assigned to CPU core worker #{wid}")

        bot_state.create_meta["stage_text"] = f"Team ready · {len(accounts)}/{count} bots live!"
        _prog(f"[READY] All {len(accounts)} XIRUS MODZ BR Rank Glory bots active & matchmaking!")
        if cid_str and cid_str.isdigit():
            try:
                asyncio.create_task(fetch_clan_info_live(cid_str, region=region, force=True))
            except Exception:
                pass
        return accounts

    except asyncio.CancelledError:
        _prog("[XIRUS MODZ] Squad creation cancelled.")
        raise
    except Exception as e:
        _prog(f"[ERR] Error during squad creation: {e}")
        return []
    finally:
        bot_state.creating = False
        bot_state.create_meta["active"] = False
        bot_state.create_meta["clan_id"] = ""
        async def _delayed_queue_kick():
            await asyncio.sleep(0.8)
            await process_guild_queue()
        try:
            asyncio.get_running_loop().create_task(_delayed_queue_kick())
        except Exception:
            pass


async def launch_custom_accounts(region: str, clan_id: str, custom_accounts: List[dict], bio_prefix: str = ""):
    """Login user-provided UID/password accounts, seed exact guild glory baselines, join guild, and start workers."""
    total = len(custom_accounts)
    bot_state.creating = True
    bot_state.create_progress = []
    bot_state.create_meta = {
        "active": True,
        "step": 1,
        "done": 0,
        "total": total,
        "region": region,
        "clan_id": str(clan_id),
        "started_at": time.time(),
        "stage_text": f"XIRUS MODZ · Logging in 0 / {total} custom IDs...",
    }

    def _prog(s: str):
        bot_state.create_progress.append(s)
        bot_state.create_meta["stage_text"] = str(s)
        bot_state.log(s, "info")

    try:
        cid_str = str(clan_id or "").strip()
        logged_accounts: List[dict] = []
        pool_cached_entries = []
        pending = list(custom_accounts)
        attempt = 0

        while pending and attempt < 5:
            attempt += 1
            still_failed = []
            for item in pending:
                uid_s = str(item.get("uid") or "").strip()
                pwd_s = str(item.get("password") or "").strip()
                if not uid_s or not pwd_s:
                    continue
                _prog(f"[XIRUS MODZ] Logging in UID {uid_s} ({len(logged_accounts)}/{total})...")
                ad = await br_engine.process_account_uid_pass(uid_s, pwd_s, region_hint=region)
                if not ad or ad == "BANNED":
                    bot_state.log(f"[XIRUS MODZ] Login failed for UID {uid_s} ({'BANNED' if ad == 'BANNED' else 'error'})", "warning")
                    still_failed.append(item)
                    continue
                if region:
                    ad["region"] = region
                cache_set(uid_s, ad)
                br_engine.cache_set(uid_s, ad)
                pool_cached_entries.append(ad)
                logged_accounts.append({
                    "uid": uid_s,
                    "password": pwd_s,
                    "account_id": str(ad.get("account_id") or uid_s),
                    "nickname": str(ad.get("nickname") or f"XIRUS_{uid_s[-4:]}"),
                    "jwt_token": str(ad.get("token") or ""),
                    "server_url": _normalize_server_url(ad.get("server_url"), region),
                    "functional_addrs": str(ad.get("functional_addrs") or ""),
                    "informational_addrs": str(ad.get("informational_addrs") or ""),
                    "server_time": int(ad.get("server_time") or time.time()),
                    "aes_ak": ad["aes_ak"].hex() if isinstance(ad.get("aes_ak"), (bytes, bytearray)) else str(ad.get("aes_ak") or ""),
                    "iv_i": ad["iv_i"].hex() if isinstance(ad.get("iv_i"), (bytes, bytearray)) else str(ad.get("iv_i") or ""),
                    "level": int(ad.get("level", 2) or 2),
                    "exp": int(ad.get("exp", 48) or 48),
                    "is_generated": False,
                })
                bot_state.create_meta["done"] = len(logged_accounts)
                bot_state.create_meta["stage_text"] = f"Logged in {len(logged_accounts)} / {total} custom IDs"
            pending = still_failed
            if pending and attempt < 5:
                _prog(f"[XIRUS MODZ] {len(pending)} custom IDs failed login -> retrying in {int(GROUP_FAIL_RETRY_DELAY)}s...")
                bot_state.create_meta["stage_text"] = f"Login retry in {int(GROUP_FAIL_RETRY_DELAY)}s..."
                await asyncio.sleep(GROUP_FAIL_RETRY_DELAY)

        if not logged_accounts:
            _prog("[XIRUS MODZ] Custom ID login failed. Check UID/Password.")
            return []

        if cid_str and cid_str.isdigit():
            try:
                bot_state.create_meta["stage_text"] = f"Syncing guild {cid_str} glory..."
                await asyncio.wait_for(fetch_clan_info_live(cid_str, region=region, force=True), timeout=5.0)
            except Exception:
                pass

        gid = save_team_file(clan_id, region, logged_accounts)
        _prog(f"[XIRUS MODZ] Saved Custom Team {gid} ({len(logged_accounts)} bots)")

        if cid_str and cid_str.isdigit():
            async def _join_one(idx_b, acc):
                tok_val = acc.get("jwt_token")
                if not tok_val:
                    return
                await asyncio.sleep(idx_b * 0.3)
                ok_j, err_j = await join_clan(
                    tok_val,
                    cid_str,
                    region=region,
                    server_url=acc.get("server_url"),
                    server_time=int(acc.get("server_time") or time.time()),
                )
                if ok_j:
                    bot_state.record_join_feedback(cid_str, True)
                    br_engine._clan_state_add(f"{acc['uid']}:{cid_str}")
            await asyncio.gather(*(_join_one(i, a) for i, a in enumerate(logged_accounts)), return_exceptions=True)

        pool_accounts = []
        for i, a in enumerate(logged_accounts):
            uid_s = str(a["uid"])
            acc_id_s = str(a.get("account_id") or uid_s)
            nick_s = str(a.get("nickname") or f"XIRUS_{uid_s[-4:]}")
            lvl_i = int(a.get("level", 2) or 2)
            exp_i = int(a.get("exp", 48) or 48)
            tok_s = a.get("jwt_token") or ""
            bot_state.register_account(
                uid=acc_id_s,
                nickname=nick_s,
                region=region,
                level=lvl_i,
                exp=exp_i,
                likes=0,
                token=tok_s,
                auth_uid=uid_s,
                group_id=gid,
                clan_id=str(clan_id),
            )
            bot_state.update_status(acc_id_s, "CONNECTING", 0)
            pool_accounts.append({
                "uid": uid_s,
                "account_id": acc_id_s,
                "password": str(a["password"]),
                "nickname": nick_s,
                "level": lvl_i,
                "exp": exp_i,
                "token": tok_s,
            })
            _clear_uids_stopped((uid_s, acc_id_s))
            if not squad_pool._started:
                _spawn_single_direct_worker(uid_s, a["password"], region, clan_id, gid)
                _prog(f"   [OK] Custom bot {i+1}/{len(logged_accounts)} active ({nick_s})")

        if squad_pool._started and pool_accounts:
            wid = squad_pool.start_squad(gid, str(clan_id), region, pool_accounts, pool_cached_entries)
            _prog(f"   [OK] Custom squad #{gid} ({len(pool_accounts)} bots) assigned to CPU core worker #{wid}")

        bot_state.create_meta["stage_text"] = f"Team ready · {len(logged_accounts)}/{total} bots live!"
        _prog(f"[READY] All {len(logged_accounts)} XIRUS MODZ custom bots active & matchmaking!")
        if cid_str and cid_str.isdigit():
            try:
                asyncio.create_task(fetch_clan_info_live(cid_str, region=region, force=True))
            except Exception:
                pass
        return logged_accounts
    except Exception as e:
        _prog(f"[ERR] Custom squad error: {e}")
        return []
    finally:
        bot_state.creating = False
        bot_state.create_meta["active"] = False
        bot_state.create_meta["clan_id"] = ""


# ==================== WEB HANDLERS & ROUTING ====================
async def serve_index(request):
    for path in (
        os.path.join(CURRENT_DIR, "index.html"),
        os.path.join(TEMPLATES_DIR, "index.html"),
    ):
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                return aiohttp.web.Response(
                    text=f.read(),
                    content_type="text/html",
                    headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
                )
    return aiohttp.web.Response(text="<h1>XIRUS MODZ</h1><p>index.html not found</p>", content_type="text/html")


async def serve_dashboard(request):
    return await serve_index(request)


async def serve_login(request):
    return await serve_index(request)


async def serve_admin(request):
    return await serve_index(request)


async def api_ping(request):
    return aiohttp.web.json_response({"pong": True, "app": "XIRUS MODZ BR RANK GLORY", "version": "OB56"})


def _bot_candidate_ids(acc: dict, live: Optional[dict] = None) -> List[str]:
    auid = str(acc.get("uid") or "").strip()
    aid = str(acc.get("account_id") or "").strip()
    l_aid = str((live or {}).get("account_id") or "").strip()
    l_uid = str((live or {}).get("uid") or "").strip()
    mapped = str(bot_state.auth_to_game_id.get(auid) or "").strip() if auid else ""
    out: List[str] = []
    for x in (aid, l_aid, l_uid, mapped, auid):
        if x and x != "0" and x not in out:
            out.append(x)
    return out


def _seed_group_bot_baselines(clan_id: str, group_id: str, accounts: list) -> None:
    cid = str(clan_id or "").strip()
    gid = str(group_id or "").strip()
    if not cid or not gid:
        return
    hist = _load_clan_history()
    ch = hist.setdefault(cid, {
        "initial_total_glory": None,
        "initial_weekly_glory": None,
        "started_at": time.time(),
        "history": [],
        "last_info": {},
    })
    gb_all = ch.setdefault("group_bot_baselines", {})
    gb = gb_all.setdefault(gid, {})
    w_map = ch.get("member_glory") or {}
    t_map = ch.get("member_total_glory") or {}
    d_map = ch.get("member_details") or {}
    for acc in (accounts or []):
        auid = str(acc.get("uid") or "").strip()
        cands = _bot_candidate_ids(acc, bot_state.get_account(auid) if auid else None)
        if not cands:
            continue
        is_gen = bool(acc.get("is_generated", False))
        found_id = next((c for c in cands if c in d_map or c in w_map or c in t_map), None)
        if found_id and not is_gen:
            det = d_map.get(found_id) or {}
            pre_w = int(det.get("weekly_glory") if det.get("weekly_glory") is not None else (w_map.get(found_id) or 0))
            pre_t = int(det.get("total_glory") if det.get("total_glory") is not None else (t_map.get(found_id) or 0))
            for _ck in cands:
                gb[_ck] = {"weekly": pre_w, "total": pre_t}
        else:
            for _ck in cands:
                gb[_ck] = {"weekly": 0, "total": 0}
    hist[cid] = ch
    _save_clan_history(hist)


def _compute_guild_bots_metrics(cid: str, ch: dict, teams_for_cid: list) -> dict:
    """Calculate glory and gained glory per launched squad/group separately, then sum only our launched bots."""
    w_map = ch.get("member_glory") or {}
    t_map = ch.get("member_total_glory") or {}
    d_map = ch.get("member_details") or {}
    gb_all = ch.get("group_bot_baselines") or {}
    archived_map = ch.get("archived_groups_gained") or {}

    per_group: Dict[str, dict] = {}
    seen_glory_ids = set()
    seen_gain_ids = set()
    bots_total_glory = 0
    bots_total_gained = 0
    bot_glory_by_uid: Dict[str, int] = {}

    for t in (teams_for_cid or []):
        gid = str(t.get("group_id") or cid or "default")
        gb = gb_all.get(gid) or {}
        grp_glory = 0
        grp_gained = 0
        matched_cnt = 0
        bot_rows: List[dict] = []

        for a in (t.get("accounts") or []):
            auid = str(a.get("uid") or "").strip()
            aid = str(a.get("account_id") or "").strip()
            live = bot_state.get_account(auid) or bot_state.get_account(aid)
            cands = _bot_candidate_ids(a, live)
            primary_id = cands[0] if cands else (aid or auid)
            matched_id = next((c for c in cands if c in d_map or c in w_map or c in t_map), None)
            in_guild = matched_id is not None

            if in_guild:
                matched_cnt += 1
                det = d_map.get(matched_id) or {}
                cur_w = int(det.get("weekly_glory") if det.get("weekly_glory") is not None else (w_map.get(matched_id) or 0))
                cur_t = int(det.get("total_glory") if det.get("total_glory") is not None else (t_map.get(matched_id) or 0))
                cur_glory = cur_w if cur_w > 0 else cur_t

                base = None
                for cid_key in (matched_id, *cands):
                    if cid_key in gb and isinstance(gb[cid_key], dict):
                        base = gb[cid_key]
                        break
                base_w = int((base or {}).get("weekly") or 0)
                base_t = int((base or {}).get("total") or 0)

                if cur_w > 0 or base_w > 0:
                    before_g = base_w
                    now_g = cur_w
                    if cur_w >= base_w:
                        gain = cur_w - base_w
                    elif cur_t >= base_t:
                        gain = cur_t - base_t
                    else:
                        gain = cur_w
                else:
                    before_g = base_t
                    now_g = cur_t
                    gain = max(0, cur_t - base_t)
                gain = max(0, int(gain))
                cur_glory = now_g
            else:
                base = None
                for cid_key in cands:
                    if cid_key in gb and isinstance(gb[cid_key], dict):
                        base = gb[cid_key]
                        break
                before_g = int((base or {}).get("weekly") or (base or {}).get("total") or 0)
                cur_w = 0
                cur_t = 0
                now_g = before_g
                cur_glory = now_g
                gain = 0

            grp_glory += cur_glory
            grp_gained += gain
            uniq = matched_id or primary_id
            if uniq and uniq not in seen_glory_ids:
                seen_glory_ids.add(uniq)
                bots_total_glory += cur_glory
            if uniq and uniq not in seen_gain_ids:
                seen_gain_ids.add(uniq)
                bots_total_gained += gain
            for k in cands:
                if k:
                    bot_glory_by_uid[k] = cur_glory

            bot_rows.append({
                "primary_id": primary_id,
                "matched_id": matched_id or primary_id,
                "auth_uid": auid,
                "in_guild": in_guild,
                "before_glory": int(before_g),
                "now_glory": int(now_g),
                "weekly_glory": cur_w,
                "total_glory": cur_t,
                "clan_glory": cur_glory,
                "gained_glory": gain,
            })

        per_group[gid] = {
            "group_glory": grp_glory,
            "group_gained": grp_gained,
            "matched_count": matched_cnt,
            "bots": bot_rows,
        }

    archived_gained = sum(
        int(v or 0) for k, v in archived_map.items()
        if str(k) not in per_group
    )
    bots_total_gained += max(0, archived_gained)

    return {
        "bots_glory": bots_total_glory,
        "bots_gained": bots_total_gained,
        "archived_gained": max(0, archived_gained),
        "per_group": per_group,
        "bot_glory_by_uid": bot_glory_by_uid,
    }


def _resolve_weekly_baseline(ch: dict, cur_t: int, cur_w: int) -> int:
    """Resolve the initial weekly glory baseline for Started Glory / Was display."""
    if ch.get("weekly_baseline_locked") and ch.get("initial_weekly_glory") is not None:
        return max(0, int(ch.get("initial_weekly_glory") or 0))

    init_w = ch.get("initial_weekly_glory")
    if init_w is not None and int(init_w or 0) > 0:
        return int(init_w)

    init_t = int(ch.get("initial_total_glory") or 0)
    if cur_w <= 0:
        return 0

    if cur_t > 0 and cur_t == cur_w and 0 < init_t <= cur_w:
        return init_t

    if init_t > 0 and cur_t >= init_t:
        derived = cur_w - (cur_t - init_t)
        if derived > 0:
            return derived

    nz = [int(p.get("weekly_glory") or 0) for p in (ch.get("history") or []) if int(p.get("weekly_glory") or 0) > 0]
    if nz and nz[0] < cur_w:
        return nz[0]

    return 0


async def api_stats(request):
    accs = list(bot_state.accounts.values())
    online = sum(
        1 for a in accs
        if not a.get("is_paused")
        and any(k in str(a.get("status", "")).upper() for k in ("ONLINE", "IN_MATCH", "SEARCHING", "IN_TEAM", "JOINING", "CONNECTING"))
    )
    active_matches = sum(int(a.get("active_matches", 0) or 0) for a in accs)
    uptime = max(1, int(time.time() - bot_state.start_time))
    uptime_h = max(0.016, uptime / 3600.0)
    clan_hist = _load_clan_history()
    teams_raw = load_all_team_files()
    clan_summaries = {}
    real_bots_glory = 0
    real_bots_gained = 0
    bot_glory_lookup: Dict[str, int] = {}
    teams_by_cid: Dict[str, list] = {}
    for t in teams_raw:
        tcid = str(t.get("clan_id") or "")
        if tcid:
            teams_by_cid.setdefault(tcid, []).append(t)

    for cid, cid_teams in teams_by_cid.items():
        ch = clan_hist.get(cid, {})
        latest = dict(_clan_info_cache.get(cid, {}).get("data") or ch.get("last_info") or {})
        bm = _compute_guild_bots_metrics(cid, ch, cid_teams)
        bots_glory = int(bm["bots_glory"])
        bots_gained = int(bm["bots_gained"])
        real_bots_glory += bots_glory
        real_bots_gained += bots_gained
        bot_glory_lookup.update(bm["bot_glory_by_uid"])

        if not latest:
            latest = {
                "clan_id": cid,
                "clan_name": f"Guild {cid}",
                "level": 1,
                "member_count": 0,
                "capacity": 55,
                "captain_uid": 0,
                "slogan": "",
                "total_glory": 0,
                "weekly_glory": 0,
                "initial_total_glory": 0,
                "initial_weekly_glory": 0,
                "weekly_baseline_locked": False,
                "total_gained": bots_gained,
                "weekly_gained": bots_gained,
                "bots_glory": bots_glory,
                "bots_gained": bots_gained,
                "archived_bots_gained": bm["archived_gained"],
                "history": [],
                "sync_ok": False,
                "updated_at": 0,
            }
        else:
            cur_t = int(latest.get("total_glory", 0) or 0)
            cur_w = int(latest.get("weekly_glory", 0) or 0)
            init_t = int(ch.get("initial_total_glory") or cur_t or 0)
            init_w = _resolve_weekly_baseline(ch, cur_t, cur_w)
            locked_w = bool(ch.get("weekly_baseline_locked"))
            latest["initial_total_glory"] = init_t
            latest["initial_weekly_glory"] = init_w
            latest["weekly_baseline_locked"] = locked_w
            latest["bots_glory"] = bots_glory
            latest["bots_gained"] = bots_gained
            latest["archived_bots_gained"] = bm["archived_gained"]
            latest["total_gained"] = bots_gained
            latest["weekly_gained"] = bots_gained
            latest["history"] = ch.get("history", [])[-40:]
            latest["sync_ok"] = bool(latest.get("sync_ok", ch.get("last_sync_ok", False)))
            latest["updated_at"] = int(latest.get("updated_at") or ch.get("last_sync_at") or 0)
        clan_summaries[cid] = latest

    real_weekly_glory = sum(int(c.get("weekly_glory", 0) or 0) for c in clan_summaries.values())
    real_weekly_gained = real_bots_gained
    enriched_accs = []
    for a in accs:
        ac = dict(a)
        cid_a = str(ac.get("clan_id") or "")
        uid_a = str(ac.get("uid") or "")
        auid_a = str(ac.get("auth_uid") or "")
        if uid_a in bot_glory_lookup or auid_a in bot_glory_lookup:
            b_glory = int(bot_glory_lookup.get(uid_a) or bot_glory_lookup.get(auid_a) or 0)
        else:
            mg_map = (clan_hist.get(cid_a, {}) or {}).get("member_glory", {})
            if mg_map:
                b_glory = int(mg_map.get(uid_a) or mg_map.get(auid_a) or 0)
            else:
                b_glory = int(ac.get("clan_glory") or 0)
        ac["clan_glory"] = b_glory
        enriched_accs.append(ac)

    data = {
        "accounts": enriched_accs,
        "logs": bot_state.logs[-150:],
        "total_accounts": len(enriched_accs),
        "total_online": online,
        "total_matches": bot_state.total_matches,
        "total_matches_started": bot_state.matches_started,
        "total_active_matches": active_matches,
        "total_gained_exp": bot_state.total_exp_gained,
        "total_glory": real_weekly_glory if real_weekly_glory > 0 else real_bots_glory,
        "real_weekly_glory": real_weekly_glory,
        "real_weekly_gained": real_weekly_gained,
        "real_bots_glory": real_bots_glory,
        "uptime": uptime,
        "instance_id": _INSTANCE_ID,
        "max_concurrent_guilds": bot_state.max_concurrent_guilds,
        "exp_per_hour": int(bot_state.total_exp_gained / uptime_h),
        "matches_per_hour": int(bot_state.matches_started / uptime_h),
        "creating": bot_state.creating,
        "create_meta": bot_state.create_meta,
        "create_progress": bot_state.create_progress[-30:],
        "team_size": sum(len(ts["peers"]) for ts in _team_states.values()),
        "max_concurrent_matches": br_engine.MAX_CONCURRENT_MATCHES,
        "cpu_cores": os.cpu_count() or 1,
        "pool_workers": squad_pool.status_summary() if squad_pool._started else {"mode": "direct_asyncio", "workers": 1},
        "today": {
            "launched": bot_state.launches_today,
            "completed": bot_state.matches_completed_today,
            "matches_started": bot_state.matches_started_today,
        },
        "clans": clan_summaries,
    }
    return aiohttp.web.Response(
        text=json.dumps(data, default=str, ensure_ascii=False),
        content_type="application/json",
        charset="utf-8"
    )


def _get_max_teams_limit() -> int:
    env_mt = str(os.environ.get("MAX_TEAMS") or "").strip()
    if env_mt.isdigit() and int(env_mt) >= 1:
        return int(env_mt)
    return max(1, int(bot_state.max_concurrent_guilds or 5))


def _build_index_state_payload() -> dict:
    """Build exact JSON payload expected by index.html (/api/state)."""
    enriched, _ = _build_enriched_teams_data()
    ui_teams = []
    total_before = 0
    total_now = 0
    total_gained = 0
    total_bots = 0
    total_alive = 0
    total_active_m = 0
    total_played_m = 0

    for slot_idx, t in enumerate(enriched, start=1):
        c_info = t.get("clan_info") or {}
        bots_live = t.get("bots_live") or []
        t_bots_count = len(bots_live) or len(t.get("accounts") or []) or 4
        alive = int(t.get("alive_bots") or 0)
        act_m = int(t.get("active_matches") or 0)
        done_m = int(t.get("matches_played") or 0)
        matched_cnt = int(t.get("guild_members_matched") or 0)

        all_paused = bool(bots_live) and all(bool(b.get("is_paused")) for b in bots_live)
        if all_paused:
            t_status = "PAUSED"
        elif act_m > 0:
            t_status = "IN_MATCH"
        elif alive > 0 and any(str(b.get("status", "")).upper() in ("ONLINE", "IN_MATCH", "SEARCHING", "IN_TEAM") for b in bots_live):
            t_status = "LIVE"
        else:
            t_status = "CONNECTING"

        cur_w = int(c_info.get("weekly_glory") or 0)
        cur_t = int(c_info.get("total_glory") or 0)
        init_w = int(c_info.get("initial_weekly_glory") or 0)
        init_t = int(c_info.get("initial_total_glory") or 0)
        locked_w = bool(c_info.get("weekly_baseline_locked"))

        bots_before_sum = sum(int(b.get("before_glory") or 0) for b in bots_live)
        bots_now_sum = sum(int(b.get("now_glory") or b.get("clan_glory") or 0) for b in bots_live)
        bots_gained_sum = sum(int(b.get("gained_glory") or 0) for b in bots_live)

        if locked_w:
            t_before = init_w
            t_now = max(cur_w, t_before)
        elif cur_w > 0 or init_w > 0:
            t_before = init_w if init_w > 0 else cur_w
            t_now = cur_w if cur_w > 0 else t_before
        elif cur_t > 0 or init_t > 0:
            t_before = init_t if init_t > 0 else cur_t
            t_now = cur_t if cur_t > 0 else t_before
        else:
            t_before = bots_before_sum
            t_now = bots_now_sum

        guild_delta = max(0, t_now - t_before)
        if matched_cnt > 0:
            t_gained = max(0, bots_gained_sum)
            if t_now < t_before + t_gained:
                t_now = t_before + t_gained
        else:
            t_gained = max(bots_gained_sum, guild_delta)
            if t_now < t_before + t_gained:
                t_now = t_before + t_gained

        ui_bots = []
        for b in bots_live:
            b_bef = int(b.get("before_glory") or 0)
            b_now = int(b.get("now_glory") if b.get("now_glory") is not None else (b.get("clan_glory") or b_bef))
            b_gain = int(b.get("gained_glory") or max(0, b_now - b_bef))
            ui_bots.append({
                "uid": str(b.get("uid") or b.get("auth_uid") or ""),
                "nickname": str(b.get("nickname") or "XIRUS MODZ"),
                "status": str(b.get("status") or "CONNECTING").upper(),
                "is_paused": bool(b.get("is_paused", False)),
                "active_matches": int(b.get("active_matches") or 0),
                "matches_played": int(b.get("matches_played") or 0),
                "before_glory": b_bef,
                "now_glory": b_now,
                "gained_glory": b_gain,
            })

        ui_teams.append({
            "group_id": str(t.get("group_id") or t.get("clan_id") or ""),
            "team_slot": slot_idx,
            "clan_id": str(t.get("clan_id") or ""),
            "clan_name": str(t.get("clan_name") or c_info.get("clan_name") or f"Guild {t.get('clan_id', '')}"),
            "region": str(t.get("region") or c_info.get("region") or "IND").upper(),
            "status": t_status,
            "is_paused": all_paused,
            "before_glory": t_before,
            "now_glory": t_now,
            "gained_glory": t_gained,
            "alive_bots": alive,
            "total_bots": t_bots_count,
            "active_matches": act_m,
            "matches_played": done_m,
            "bots": ui_bots,
        })

        total_before += t_before
        total_now += t_now
        total_gained += t_gained
        total_bots += t_bots_count
        total_alive += alive
        total_active_m += act_m
        total_played_m += done_m

    return {
        "ok": True,
        "app": "XIRUS MODZ",
        "max_teams": _get_max_teams_limit(),
        "creating": bot_state.creating,
        "create_meta": bot_state.create_meta,
        "create_progress": bot_state.create_progress[-40:],
        "summary": {
            "total_before_glory": total_before,
            "total_now_glory": total_now,
            "total_gained_glory": total_gained,
            "total_bots": total_bots,
            "alive_bots": total_alive,
            "active_matches": total_active_m,
            "matches_played": total_played_m,
        },
        "teams": ui_teams,
        "logs": bot_state.logs[-200:],
        "accounts": list(bot_state.accounts.values()),
        "team_groups": list(_team_states.keys()),
    }


async def api_state(request):
    data = _build_index_state_payload()
    return aiohttp.web.Response(
        text=json.dumps(data, default=str, ensure_ascii=False),
        content_type="application/json",
        charset="utf-8",
    )


async def api_launch(request):
    """Direct launch endpoint for index.html supporting both 'generate' (New IDs) and 'custom' (My IDs)."""
    try:
        body = await request.json()
    except Exception:
        return aiohttp.web.json_response({"ok": False, "error": "Invalid JSON body"}, status=400)

    guild_id = str(body.get("guild_id") or body.get("clan_id") or "").strip()
    if not guild_id or not guild_id.isdigit():
        return aiohttp.web.json_response({"ok": False, "error": "Valid numeric Guild ID required"}, status=400)

    raw_reg = str(body.get("region") or "IND").strip().upper()
    reg_alias = {
        "INDIA": "IND", "BANGLADESH": "BD", "INDONESIA": "ID", "SINGAPORE": "SG",
        "PAKISTAN": "PK", "VIETNAM": "VN", "THAILAND": "TH", "BRAZIL": "BR", "MIDDLE EAST": "ME",
    }
    region = reg_alias.get(raw_reg, raw_reg) or "IND"
    mode = str(body.get("mode") or "generate").strip().lower()

    if bot_state.creating:
        return aiohttp.web.json_response({"ok": False, "error": "Another team is currently starting"}, status=409)

    max_t = _get_max_teams_limit()
    existing_teams = load_all_team_files()
    if len(existing_teams) >= max_t:
        return aiohttp.web.json_response({"ok": False, "error": f"Maximum {max_t} active team(s) reached. Stop an existing team first."}, status=409)

    defaults = load_bio_settings()
    bio_prefix = str(body.get("bio_prefix") or body.get("bio") or defaults.get("prefix") or DEFAULT_BIO_PREFIX).strip()

    if mode == "custom":
        raw_accs = body.get("accounts")
        if not isinstance(raw_accs, list) or len(raw_accs) < 1:
            return aiohttp.web.json_response({"ok": False, "error": "Please provide 4 UID & Password pairs"}, status=400)
        cleaned = []
        for idx, item in enumerate(raw_accs[:4]):
            if not isinstance(item, dict):
                return aiohttp.web.json_response({"ok": False, "error": f"Invalid account #{idx + 1}"}, status=400)
            u = str(item.get("uid") or "").strip()
            p = str(item.get("password") or "").strip()
            if not u or not p:
                return aiohttp.web.json_response({"ok": False, "error": f"Fill UID and Password for ID {idx + 1}"}, status=400)
            cleaned.append({"uid": u, "password": p})
        bot_state.creating = True
        bot_state.create_meta["active"] = True
        bot_state.create_meta["clan_id"] = guild_id
        bot_state.create_meta["region"] = region
        bot_state.create_meta["total"] = len(cleaned)
        bot_state.create_meta["done"] = 0
        bot_state.create_meta["stage_text"] = f"Logging in {len(cleaned)} custom IDs..."
        asyncio.create_task(launch_custom_accounts(region, guild_id, cleaned, bio_prefix=bio_prefix))
        bot_state.record_launch(guild_id, len(cleaned), region)
        return aiohttp.web.json_response({
            "ok": True,
            "status": "launching",
            "mode": "custom",
            "message": f"Starting {len(cleaned)} custom IDs for Guild {guild_id}",
            "guild_id": guild_id,
            "region": region,
        })

    count = max(1, min(4, int(body.get("count", 4) or 4)))
    bot_state.creating = True
    bot_state.create_meta["active"] = True
    bot_state.create_meta["clan_id"] = guild_id
    bot_state.create_meta["region"] = region
    bot_state.create_meta["total"] = count
    bot_state.create_meta["done"] = 0
    bot_state.create_meta["stage_text"] = f"Generating {count} XIRUS MODZ bots..."
    asyncio.create_task(create_four_accounts(region, guild_id, count, "XIRUSMODZ", None, bio_prefix, DEFAULT_GUEST_PREFIX, 0))
    bot_state.record_launch(guild_id, count, region)
    return aiohttp.web.json_response({
        "ok": True,
        "status": "launching",
        "mode": "generate",
        "message": f"Generating {count} XIRUS MODZ bots for Guild {guild_id}",
        "guild_id": guild_id,
        "region": region,
    })


async def api_progress(request):
    return aiohttp.web.json_response({
        "creating": bot_state.creating,
        "create_meta": bot_state.create_meta,
        "create_progress": bot_state.create_progress[-50:],
    })


async def api_logs_clear(request):
    bot_state.logs = []
    return aiohttp.web.json_response({"ok": True})


async def api_create_team(request):
    try:
        body = await request.json()
        region = str(body.get("region", "BD")).upper()
        clan_id = str(body.get("clan_id") or body.get("guild_id") or "").strip() or "3101807266"
        count = max(1, min(4, int(body.get("count", 4) or 4)))
        defaults = load_bio_settings()
        bio_prefix = str(body.get("bio_prefix") or "").strip() or defaults["prefix"]
        guest_prefix = str(body.get("guest_prefix") or "").strip() or defaults["guest_prefix"]
        raw_tm = body.get("timer_minutes")
        timer_minutes = max(0, int(raw_tm)) if (raw_tm is not None and str(raw_tm).strip() != "") else defaults["timer_minutes"]
        resp = await enqueue_or_launch_guild(clan_id, count, region, bio_prefix, guest_prefix, timer_minutes, "web")
        resp["msg"] = resp["message"]
        return aiohttp.web.json_response(resp)
    except Exception as e:
        return aiohttp.web.json_response({"ok": False, "error": str(e)})


async def api_account_add(request):
    try:
        body = await request.json()
        uid = str(body.get("uid", "")).strip()
        pwd = str(body.get("password", "")).strip()
        if not uid or not pwd:
            return aiohttp.web.json_response({"status": "error", "error": "UID and password required"})
        if squad_pool._started:
            squad_pool.add_uid(uid, pwd)
        else:
            task = asyncio.create_task(br_engine.account_loop_guest(uid, pwd))
            bot_state.account_workers[uid] = task
        return aiohttp.web.json_response({"status": "ok"})
    except Exception as e:
        return aiohttp.web.json_response({"status": "error", "error": str(e)})


async def api_account_delete(request):
    try:
        body = await request.json()
        uid = str(body.get("uid", "")).strip()
        auth_uid = str(body.get("auth_uid", "")).strip()
        keys = [k for k in (uid, auth_uid, bot_state.game_to_auth_id.get(uid), bot_state.auth_to_game_id.get(uid)) if k]
        _mark_uids_stopped(keys)
        _cleanup_stale_match_counters(keys)
        if squad_pool._started and keys:
            squad_pool.delete_uid(keys)
        for k in keys:
            if k in bot_state.account_workers:
                bot_state.account_workers[k].cancel()
                bot_state.account_workers.pop(k, None)
            bot_state.accounts.pop(k, None)
            cache_invalidate(k)
            try:
                br_engine.cache_invalidate(k)
            except Exception:
                pass
        return aiohttp.web.json_response({"status": "ok"})
    except Exception as e:
        return aiohttp.web.json_response({"status": "error", "error": str(e)})


async def api_account_refresh(request):
    try:
        body = await request.json()
        uid = str(body.get("uid", "")).strip()
        resolved = bot_state._resolve_uid(uid)
        if squad_pool._started:
            squad_pool.refresh_uid(resolved)
        else:
            asyncio.create_task(br_engine.refresh_account_profile(resolved))
        return aiohttp.web.json_response({"status": "ok"})
    except Exception as e:
        return aiohttp.web.json_response({"status": "error", "error": str(e)})


async def api_account_pause(request):
    try:
        body = await request.json()
        uid = str(body.get("uid", "")).strip()
        new_state = bot_state.toggle_pause(uid)
        if squad_pool._started:
            squad_pool.pause_uid(uid, new_state)
        return aiohttp.web.json_response({"status": "ok", "is_paused": new_state})
    except Exception as e:
        return aiohttp.web.json_response({"status": "error", "error": str(e)})


async def api_account_pause_all(request):
    try:
        accs = list(bot_state.accounts.keys())
        all_paused = all(bot_state.is_paused(u) for u in accs) if accs else False
        new_state = not all_paused
        for u in accs:
            bot_state.toggle_pause(u, new_state)
        if squad_pool._started:
            squad_pool.pause_all(new_state)
        return aiohttp.web.json_response({"status": "ok", "all_paused": new_state})
    except Exception as e:
        return aiohttp.web.json_response({"status": "error", "error": str(e)})


async def api_account_restart(request):
    try:
        body = await request.json()
        uid = str(body.get("uid", "")).strip()
        if not uid:
            return aiohttp.web.json_response({"ok": False, "error": "UID required"})
        resolved_key = bot_state._resolve_uid(uid)
        alt_auth = bot_state.game_to_auth_id.get(resolved_key) or uid
        _mark_uids_stopped((uid, resolved_key, alt_auth))
        for k in {uid, resolved_key, alt_auth}:
            if k in bot_state.account_workers:
                try:
                    bot_state.account_workers[k].cancel()
                except Exception:
                    pass
                bot_state.account_workers.pop(k, None)

        pwd = ""
        reg = None
        clan = None
        gid = "default"
        launch_uid = alt_auth
        for a in load_accounts():
            if str(a.get("uid")) in (uid, alt_auth) or str(a.get("account_id")) in (uid, resolved_key):
                pwd = a.get("password", "")
                launch_uid = str(a.get("uid") or launch_uid)
                break
        if not pwd:
            for t in load_all_team_files():
                for a in t.get("accounts", []):
                    if str(a.get("uid")) in (uid, alt_auth) or str(a.get("account_id")) in (uid, resolved_key):
                        pwd = str(a.get("password", ""))
                        reg = t.get("region")
                        clan = t.get("clan_id")
                        gid = str(t.get("group_id") or t.get("clan_id") or "default")
                        launch_uid = str(a.get("uid") or launch_uid)
                        break
                if pwd:
                    break
        if not pwd:
            cred = bot_state.account_credentials.get(uid) or bot_state.account_credentials.get(resolved_key) or {}
            pwd = str(cred.get("auth_password") or cred.get("password") or "")
            launch_uid = str(cred.get("auth_uid") or cred.get("uid") or launch_uid)
            reg = reg or cred.get("region")
        if pwd:
            cancel_keys = [k for k in {uid, resolved_key, alt_auth, launch_uid} if k]
            _clear_uids_stopped(cancel_keys)
            if squad_pool._started:
                squad_pool.restart_uid(launch_uid, pwd, reg, clan, gid, cancel_keys)
            else:
                task = asyncio.create_task(br_engine.account_loop_guest(
                    launch_uid, pwd, region_override=reg, clan_override=clan, group_id=gid
                ))
                bot_state.account_workers[launch_uid] = task
            bot_state.update_status(resolved_key, "CONNECTING", 0)
            bot_state.log(f"[RESTART] Restarted bot worker for UID {launch_uid}", "info")
            return aiohttp.web.json_response({"ok": True, "message": f"Worker restarted for {launch_uid}"})
        return aiohttp.web.json_response({"ok": False, "error": "Account not found"})
    except Exception as e:
        return aiohttp.web.json_response({"ok": False, "error": str(e)})


# User Auth APIs
async def api_register(request):
    body = await request.json()
    u = str(body.get("username", "")).strip().lower()
    p = str(body.get("password", "")).strip()
    if not u or len(p) < 4:
        return aiohttp.web.json_response({"ok": False, "error": "Invalid username or password"})
    users = load_users()
    if u in users:
        return aiohttp.web.json_response({"ok": False, "error": "Username already exists"})
    users[u] = {
        "password": _hash_password(p),
        "is_admin": False,
        "credits": 20,
        "guilds": [],
        "created": time.time(),
    }
    save_users(users)
    return aiohttp.web.json_response({"ok": True})


async def api_login(request):
    body = await request.json()
    u = str(body.get("username", "")).strip().lower()
    p = str(body.get("password", "")).strip()
    users = load_users()
    user_rec = users.get(u)
    if not user_rec or user_rec.get("password") != _hash_password(p):
        return aiohttp.web.json_response({"ok": False, "error": "Invalid credentials"})
    tok = _make_session_token()
    _sessions[tok] = {"username": u, "is_admin": user_rec.get("is_admin", False)}
    resp = aiohttp.web.json_response({"ok": True, "is_admin": user_rec.get("is_admin", False)})
    resp.set_cookie("session", tok, max_age=86400 * 7, httponly=True)
    return resp


async def api_logout(request):
    tok = request.cookies.get("session")
    if tok and tok in _sessions:
        del _sessions[tok]
    resp = aiohttp.web.json_response({"ok": True})
    resp.del_cookie("session")
    return resp


async def api_me(request):
    s = _current_user(request)
    if not s:
        return aiohttp.web.json_response({"ok": False, "error": "Not authenticated"})
    users = load_users()
    user_rec = users.get(s["username"], {})
    return aiohttp.web.json_response({
        "ok": True,
        "username": s["username"],
        "is_admin": s.get("is_admin", False),
        "credits": user_rec.get("credits", 0),
        "guilds": user_rec.get("guilds", []),
    })


async def api_redeem(request):
    s = _current_user(request)
    if not s:
        return aiohttp.web.json_response({"ok": False, "error": "Not logged in"})
    body = await request.json()
    code = str(body.get("code", "")).strip().upper()
    coupons = load_coupons()
    if code not in coupons or coupons[code].get("used_by"):
        return aiohttp.web.json_response({"ok": False, "error": "Invalid or expired coupon"})
    credits = coupons[code].get("credits", 0)
    coupons[code]["used_by"] = s["username"]
    coupons[code]["used_at"] = time.time()
    save_coupons(coupons)
    users = load_users()
    users[s["username"]]["credits"] = users[s["username"]].get("credits", 0) + credits
    save_users(users)
    return aiohttp.web.json_response({"ok": True, "credits_added": credits, "new_balance": users[s["username"]]["credits"]})


async def api_start_guild(request):
    s = _current_user(request)
    if not s:
        return aiohttp.web.json_response({"ok": False, "error": "Not logged in"})
    body = await request.json()
    guild_id = str(body.get("clan_id") or body.get("guild_id", "")).strip()
    count = int(body.get("count", 4))
    region = str(body.get("region", "BD")).upper()
    if not guild_id:
        return aiohttp.web.json_response({"ok": False, "error": "Guild / Clan ID is required"})
    if bot_state.creating:
        return aiohttp.web.json_response({"ok": False, "error": "Another squad launch is already in progress. Wait a moment and retry."})
    users = load_users()
    u = users.get(s["username"])
    if not u or u.get("credits", 0) < count:
        return aiohttp.web.json_response({"ok": False, "error": f"Insufficient credits (Need {count}, Have {u.get('credits', 0)})"})
    u["credits"] -= count
    u.setdefault("guilds", []).append({
        "guild_id": guild_id,
        "clan_id": guild_id,
        "count": count,
        "region": region,
        "at": time.time()
    })
    save_users(users)
    asyncio.create_task(create_four_accounts(region, guild_id, count, "XIRUSMODZ", owner_username=s["username"]))
    return aiohttp.web.json_response({"ok": True, "credits_left": u["credits"]})


def _compute_guild_join_warning(
    cid: str,
    c_summary: dict,
    matched_cnt: int,
    total_bots: int,
    uptime_seconds: int,
    ch_rec: Optional[dict] = None,
) -> Optional[Dict[str, Any]]:
    """Classify why bots failed to join or are missing from a guild for prominent UI alerts."""
    if total_bots <= 0 or matched_cnt >= total_bots:
        return None

    cid_key = str(cid or "").strip()
    fb = bot_state.guild_join_feedback.get(cid_key) or (ch_rec or {}).get("join_feedback") or {}
    raw_errs = [str(e).strip() for e in (fb.get("errors") or []) if str(e).strip()]
    err_str = "; ".join(raw_errs[:2])
    err_up = err_str.upper()

    sync_ok = bool(c_summary.get("sync_ok"))
    approval_method = int(c_summary.get("approval_method") or 0)
    mem = int(c_summary.get("member_count") or 0)
    cap = int(c_summary.get("capacity") or 0)
    reg = str(c_summary.get("region") or "").upper()

    if "NOT_FOUND" in err_up:
        return {
            "severity": "error",
            "code": "GUILD_NOT_FOUND",
            "title": "GUILD NOT FOUND",
            "detail": f"Invalid Guild ID or wrong region ({reg or 'IND'}) — Garena returned {err_str}.",
        }
    if "FULL" in err_up:
        slots_txt = f" ({mem}/{cap})" if cap > 0 else ""
        return {
            "severity": "error",
            "code": "GUILD_FULL",
            "title": f"GUILD FULL{slots_txt}",
            "detail": "Guild has 0 free slots — bots cannot join until space is freed.",
        }
    if "LEVEL" in err_up:
        return {
            "severity": "error",
            "code": "LEVEL_TOO_HIGH",
            "title": "LEVEL LIMIT TOO HIGH",
            "detail": f"Guild minimum level is higher than new Lv.2 bots ({err_str}).",
        }
    if any(k in err_up for k in ("APPROV", "WAIT_APPLY", "ALREADY_APPLY")):
        return {
            "severity": "error",
            "code": "APPROVAL_REQUIRED",
            "title": "APPROVAL MODE ON (AUTO-JOIN OFF)",
            "detail": "Bots sent join requests and are pending approval. Turn ON Auto-Join in Guild settings.",
        }

    if approval_method == 1:
        return {
            "severity": "error",
            "code": "APPROVAL_REQUIRED",
            "title": "APPROVAL MODE ON (AUTO-JOIN OFF)",
            "detail": f"Guild requires manual approval (0 free auto-join; {matched_cnt}/{total_bots} in guild). Turn ON Auto-Join or accept pending requests.",
        }
    if cap > 0 and mem >= cap:
        return {
            "severity": "error",
            "code": "GUILD_FULL",
            "title": f"GUILD FULL ({mem}/{cap})",
            "detail": f"Guild is at max capacity ({mem}/{cap} members) — free {total_bots - matched_cnt} slot(s) for bots.",
        }

    has_ok = int(fb.get("ok") or 0) > 0
    if raw_errs and (not has_ok) and (matched_cnt == 0 or uptime_seconds >= 10):
        return {
            "severity": "error",
            "code": "JOIN_FAILED",
            "title": f"GUILD JOIN FAILED ({matched_cnt}/{total_bots} IN GUILD)",
            "detail": f"Join error: {err_str}",
        }

    if sync_ok and uptime_seconds >= 12 and matched_cnt == 0:
        return {
            "severity": "error",
            "code": "BOTS_NOT_IN_GUILD",
            "title": f"BOTS NOT IN GUILD (0/{total_bots})",
            "detail": "Bots are running but NOT inside this guild — check Auto-Join, Level limit, Free slots, or Region.",
        }
    if sync_ok and uptime_seconds >= 15 and 0 < matched_cnt < total_bots:
        return {
            "severity": "warn",
            "code": "PARTIAL_JOIN",
            "title": f"PARTIAL GUILD JOIN ({matched_cnt}/{total_bots})",
            "detail": f"Only {matched_cnt} of {total_bots} bots joined this guild — check free slots or pending approval.",
        }
    return None


_clan_sync_inflight: set = set()


async def _bg_sync_clan_once(cid: str, reg: str):
    try:
        await fetch_clan_info_live(cid, region=reg)
    except Exception:
        pass
    finally:
        _clan_sync_inflight.discard(cid)


def _schedule_clan_sync_bg(clans) -> None:
    for cid, reg in clans:
        if not cid or cid in _clan_sync_inflight:
            continue
        _clan_sync_inflight.add(cid)
        try:
            asyncio.create_task(_bg_sync_clan_once(cid, reg))
        except Exception:
            _clan_sync_inflight.discard(cid)


def _build_enriched_teams_data() -> Tuple[List[dict], set]:
    teams = load_all_team_files()
    hist = _load_clan_history()
    now = time.time()
    sync_clans = set()
    for t in teams:
        cid = str(t.get("clan_id") or "")
        reg = str(t.get("region") or "BD").upper()
        if not cid:
            continue
        cached_c = _clan_info_cache.get(cid)
        ch_rec_pre = hist.get(cid, {})
        if not cached_c or not ch_rec_pre.get("last_sync_ok") or (now - cached_c.get("ts", 0)) >= _CLAN_CACHE_TTL:
            sync_clans.add((cid, reg))

    teams_by_cid: Dict[str, list] = {}
    for t in teams:
        tcid = str(t.get("clan_id") or "")
        if tcid:
            teams_by_cid.setdefault(tcid, []).append(t)
    guild_metrics_cache: Dict[str, dict] = {
        tcid: _compute_guild_bots_metrics(tcid, hist.get(tcid, {}), tlist)
        for tcid, tlist in teams_by_cid.items()
    }

    enriched = []
    for t in teams:
        t_copy = dict(t)
        cid = str(t.get("clan_id") or "")
        squad_gid = str(t.get("group_id") or cid or "default")
        reg = str(t.get("region") or "BD").upper()
        cached_c = _clan_info_cache.get(cid)
        c_data = dict((cached_c or {}).get("data") or hist.get(cid, {}).get("last_info") or {})
        ch_rec = hist.get(cid, {})
        gm = guild_metrics_cache.get(cid) or _compute_guild_bots_metrics(cid, ch_rec, [t])
        grp_info = (gm.get("per_group") or {}).get(squad_gid) or {}
        grp_bot_list = grp_info.get("bots") or []

        bots_live = []
        active_list = []
        played_list = []
        total_exp_gained = 0
        group_member_glory = int(grp_info.get("group_glory") or 0)
        group_member_gained = int(grp_info.get("group_gained") or 0)
        alive = 0
        for idx, a in enumerate(t.get("accounts", [])):
            auid = str(a.get("uid", ""))
            gid = str(a.get("account_id", "") or auid)
            live = bot_state.get_account(auid) or bot_state.get_account(gid)
            b_stat = grp_bot_list[idx] if idx < len(grp_bot_list) else {}
            display_uid = str(live.get("uid") or b_stat.get("matched_id") or gid)
            st = str(live.get("status") or "CONNECTING").upper()
            paused = bool(live.get("is_paused") or st == "PAUSED")
            am = int(live.get("active_matches", 0) or 0)
            mp = int(live.get("matches_played", live.get("matches", 0)) or 0)
            gx = int(live.get("gained_exp", 0) or 0)
            in_guild = bool(b_stat.get("in_guild", False))
            mg = int(b_stat.get("clan_glory") or 0)
            mg_gain = int(b_stat.get("gained_glory") or 0)
            if not paused and any(k in st for k in ("ONLINE", "IN_MATCH", "SEARCHING", "IN_TEAM", "JOINING", "CONNECTING")):
                alive += 1
            active_list.append(am)
            played_list.append(mp)
            total_exp_gained += gx
            bots_live.append({
                "uid": display_uid,
                "auth_uid": auid,
                "nickname": live.get("nickname") or a.get("nickname") or f"XIRUS_{auid[-4:]}",
                "status": st,
                "is_paused": paused,
                "active_matches": am,
                "matches_played": mp,
                "level": int(live.get("level") or a.get("level") or 2),
                "exp": int(live.get("exp") or a.get("exp") or 48),
                "gained_exp": gx,
                "before_glory": int(b_stat.get("before_glory") or 0),
                "now_glory": int(b_stat.get("now_glory") if b_stat.get("now_glory") is not None else mg),
                "weekly_glory": int(b_stat.get("weekly_glory") or 0),
                "total_glory": int(b_stat.get("total_glory") or 0),
                "clan_glory": mg,
                "gained_glory": mg_gain,
                "in_guild": in_guild,
                "last_match_time": live.get("last_match_time") or "Ready",
            })

        # 4 bots share 1 squad match -> deduplicate squad active/done counts using max across squad bots
        active_matches = max(active_list) if active_list else 0
        matches_played = max(played_list) if played_list else 0

        cur_t = int(c_data.get("total_glory", 0) or 0)
        cur_w = int(c_data.get("weekly_glory", 0) or 0)
        init_t = int(ch_rec.get("initial_total_glory") or cur_t or 0)
        init_w = _resolve_weekly_baseline(ch_rec, cur_t, cur_w)
        locked_w = bool(ch_rec.get("weekly_baseline_locked"))
        bots_guild_glory = int(gm.get("bots_glory") or group_member_glory)
        bots_guild_gained = int(gm.get("bots_gained") or group_member_gained)
        c_summary = {
            "clan_id": cid,
            "clan_name": c_data.get("clan_name") or f"Guild {cid}",
            "level": int(c_data.get("level", 1) or 1),
            "slogan": str(c_data.get("slogan") or ""),
            "captain_uid": int(c_data.get("captain_uid", 0) or 0),
            "member_count": int(c_data.get("member_count", 0) or 0),
            "capacity": int(c_data.get("capacity", 55) or 55),
            "approval_method": int(c_data.get("approval_method", 0) or 0),
            "region": str(c_data.get("region") or reg),
            "total_glory": cur_t,
            "weekly_glory": cur_w,
            "initial_total_glory": init_t,
            "initial_weekly_glory": init_w,
            "weekly_baseline_locked": locked_w,
            "bots_glory": bots_guild_glory,
            "bots_gained": bots_guild_gained,
            "archived_bots_gained": int(gm.get("archived_gained") or 0),
            "total_gained": bots_guild_gained,
            "weekly_gained": bots_guild_gained,
            "history": ch_rec.get("history", [])[-40:],
            "sync_ok": bool(c_data.get("sync_ok", ch_rec.get("last_sync_ok", False))),
            "updated_at": int(c_data.get("updated_at") or ch_rec.get("last_sync_at") or 0),
        }

        matched_cnt = sum(1 for b in bots_live if b.get("in_guild"))
        uptime_s = max(1, int(now - max(float(t.get("created_at") or bot_state.start_time), bot_state.start_time)))
        sq_warn = _compute_guild_join_warning(cid, c_summary, matched_cnt, len(bots_live), uptime_s, ch_rec=ch_rec)
        t_copy["group_id"] = squad_gid
        t_copy["clan_name"] = c_summary["clan_name"]
        t_copy["clan_info"] = c_summary
        t_copy["group_glory"] = group_member_glory
        t_copy["group_glory_gained"] = group_member_gained
        t_copy["guild_members_matched"] = matched_cnt
        t_copy["join_warning"] = sq_warn
        t_copy["bots_live"] = bots_live
        t_copy["alive_bots"] = alive
        t_copy["active_matches"] = active_matches
        t_copy["matches_played"] = matches_played
        t_copy["total_gained_exp"] = total_exp_gained
        t_copy["uptime_seconds"] = uptime_s
        enriched.append(t_copy)

    # Compute guild-level join_warning across all squads of each guild
    by_guild_warn: Dict[str, Dict[str, Any]] = {}
    for row in enriched:
        rcid = str(row.get("clan_id") or "")
        if not rcid:
            continue
        agg = by_guild_warn.setdefault(rcid, {
            "matched": 0,
            "total": 0,
            "uptime": 1,
            "summary": row.get("clan_info") or {},
            "ch": hist.get(rcid, {}),
        })
        agg["matched"] += int(row.get("guild_members_matched") or 0)
        agg["total"] += len(row.get("bots_live") or [])
        agg["uptime"] = max(agg["uptime"], int(row.get("uptime_seconds") or 1))
    guild_warn_map: Dict[str, Optional[dict]] = {
        rcid: _compute_guild_join_warning(rcid, a["summary"], a["matched"], a["total"], a["uptime"], ch_rec=a["ch"])
        for rcid, a in by_guild_warn.items()
    }
    for row in enriched:
        rcid = str(row.get("clan_id") or "")
        if isinstance(row.get("clan_info"), dict):
            row["clan_info"]["join_warning"] = guild_warn_map.get(rcid)

    _schedule_clan_sync_bg(sync_clans)
    return enriched, sync_clans


async def api_teams(request):
    enriched, _ = _build_enriched_teams_data()
    return aiohttp.web.json_response({
        "ok": True,
        "teams": enriched,
        "instance_id": _INSTANCE_ID,
        "creating": bot_state.creating,
        "create_meta": bot_state.create_meta,
        "max_concurrent_matches": br_engine.MAX_CONCURRENT_MATCHES,
    })


async def api_team_delete(request):
    body = await request.json()
    group_id = str(body.get("group_id") or "").strip()
    clan_id = str(body.get("clan_id") or "").strip()
    if not group_id and not clan_id:
        return aiohttp.web.json_response({"ok": False, "error": "group_id or clan_id required"})
    paths = []
    if os.path.exists(TEAMS_DIR):
        for fname in os.listdir(TEAMS_DIR):
            if fname.startswith("group_") and fname.endswith(".json"):
                fp = os.path.join(TEAMS_DIR, fname)
                try:
                    with open(fp, "r", encoding="utf-8") as f:
                        d = json.load(f)
                    tgid = str(d.get("group_id") or d.get("clan_id") or "")
                    tcid = str(d.get("clan_id") or "")
                    if group_id:
                        if tgid == group_id or fname == f"group_{group_id}.json":
                            paths.append(fp)
                    elif clan_id and tcid == clan_id:
                        paths.append(fp)
                except Exception:
                    pass
    for path in paths:
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    d = json.load(f)
                del_gid = str(d.get("group_id") or "")
                del_cid = str(d.get("clan_id") or "")
                if del_gid and del_cid and not (clan_id and not group_id):
                    try:
                        h_arch = _load_clan_history()
                        if del_cid in h_arch:
                            bm_del = _compute_guild_bots_metrics(del_cid, h_arch[del_cid], [d])
                            g_gain = int((bm_del.get("per_group") or {}).get(del_gid, {}).get("group_gained") or 0)
                            if g_gain > 0:
                                h_arch[del_cid].setdefault("archived_groups_gained", {})[del_gid] = g_gain
                                _save_clan_history(h_arch)
                    except Exception:
                        pass
                if del_gid:
                    cancel_group_timer_task(del_gid)
                    _team_states.pop(del_gid, None)
                    bot_state.group_timers.pop(del_gid, None)
                    try:
                        squad_pool.stop_squad(del_gid, d.get("accounts", []))
                    except Exception:
                        pass
                    try:
                        br_engine._team_states.pop(del_gid, None)
                    except Exception:
                        pass
                for a in d.get("accounts", []):
                    u = str(a.get("uid", ""))
                    aid = str(a.get("account_id", ""))
                    _del_keys = {u, aid, bot_state.auth_to_game_id.get(u), bot_state.game_to_auth_id.get(aid)}
                    _mark_uids_stopped(_del_keys)
                    _cleanup_stale_match_counters(_del_keys)
                    for k in _del_keys:
                        if not k:
                            continue
                        try:
                            br_engine.cancel_matches_for_uid(k)
                        except Exception:
                            pass
                        if k in bot_state.account_workers:
                            try:
                                bot_state.account_workers[k].cancel()
                            except Exception:
                                pass
                            bot_state.account_workers.pop(k, None)
                        bot_state.accounts.pop(k, None)
                os.remove(path)
                _invalidate_teams_memo()
            except Exception:
                pass
    if paths:
        save_group_timers(bot_state.group_timers)
        await process_guild_queue()
    return aiohttp.web.json_response({"ok": True, "deleted": len(paths)})


def _restart_team_accounts(t: dict) -> int:
    """Cancel existing workers/matches for a team dict and respawn fresh loops."""
    reg = str(t.get("region") or "BD").upper()
    clan = str(t.get("clan_id") or "")
    gid = str(t.get("group_id") or clan or "default")
    if gid in bot_state.group_timers and bot_state.group_timers[gid].get("status") == "completed":
        if int(bot_state.group_timers[gid].get("duration_minutes", 0) or 0) > 0:
            bot_state.group_timers[gid]["status"] = "running"
            bot_state.group_timers[gid]["started_at"] = time.time()
            bot_state.group_timers[gid].pop("stopped_at", None)
            schedule_group_timer(gid)
        else:
            bot_state.group_timers.pop(gid, None)
        save_group_timers(bot_state.group_timers)
    elif gid in bot_state.group_timers and bot_state.group_timers[gid].get("status") == "running":
        schedule_group_timer(gid)
    affected = 0
    pool_accs = []
    for a in t.get("accounts", []):
        u = str(a.get("uid") or "")
        aid = str(a.get("account_id") or "")
        pwd = str(a.get("password") or "")
        resolved = bot_state._resolve_uid(u or aid)
        _rkeys = {u, aid, resolved, bot_state.game_to_auth_id.get(resolved)}
        _mark_uids_stopped(_rkeys)
        _cleanup_stale_match_counters(_rkeys)
        for k in _rkeys:
            if not k:
                continue
            try:
                br_engine.cancel_matches_for_uid(k)
            except Exception:
                pass
            if k in bot_state.account_workers:
                try:
                    bot_state.account_workers[k].cancel()
                except Exception:
                    pass
                bot_state.account_workers.pop(k, None)
        if u and pwd:
            _clear_uids_stopped((u, aid, resolved))
            pool_accs.append({
                "uid": u,
                "account_id": aid or u,
                "password": pwd,
                "nickname": str(a.get("nickname") or f"XIRUS_{u[-4:]}"),
                "level": int(a.get("level", 2) or 2),
                "exp": int(a.get("exp", 48) or 48),
                "token": a.get("jwt_token") or a.get("token"),
            })
            if not squad_pool._started:
                _spawn_single_direct_worker(u, pwd, reg, clan, gid)
            bot_state.update_status(resolved, "CONNECTING", 0)
            affected += 1
    if squad_pool._started and pool_accs:
        wid = squad_pool.restart_squad(gid, clan, reg, pool_accs)
        bot_state.log(f"[SQUAD] Restarted squad #{gid} ({affected} bots) on worker #{wid}", "info")
    else:
        bot_state.log(f"[SQUAD] Restarted squad #{gid} ({affected} bots)", "info")
    return affected


async def _stop_and_remove_team(t: dict) -> int:
    gid = str(t.get("group_id") or t.get("clan_id") or "")
    cid = str(t.get("clan_id") or "")
    accs = t.get("accounts", [])
    cancel_group_timer_task(gid)
    _team_states.pop(gid, None)
    bot_state.group_timers.pop(gid, None)
    try:
        if squad_pool._started:
            squad_pool.stop_squad(gid, accs)
    except Exception:
        pass
    try:
        br_engine._team_states.pop(gid, None)
    except Exception:
        pass
    stopped = 0
    for a in accs:
        u = str(a.get("uid") or "")
        aid = str(a.get("account_id") or "")
        _sk = {u, aid, bot_state.auth_to_game_id.get(u), bot_state.game_to_auth_id.get(aid)}
        _mark_uids_stopped(_sk)
        _cleanup_stale_match_counters(_sk)
        for k in _sk:
            if not k:
                continue
            try:
                br_engine.cancel_matches_for_uid(k)
            except Exception:
                pass
            if k in bot_state.account_workers:
                try:
                    bot_state.account_workers[k].cancel()
                except Exception:
                    pass
                bot_state.account_workers.pop(k, None)
            bot_state.accounts.pop(k, None)
            bot_state.paused.discard(k)
        stopped += 1
    if os.path.exists(TEAMS_DIR):
        for fname in os.listdir(TEAMS_DIR):
            if fname.startswith("group_") and fname.endswith(".json"):
                fp = os.path.join(TEAMS_DIR, fname)
                try:
                    with open(fp, "r", encoding="utf-8") as f:
                        d = json.load(f)
                    if str(d.get("group_id") or d.get("clan_id") or "") == gid or fname == f"group_{gid}.json":
                        os.remove(fp)
                except Exception:
                    pass
    _invalidate_teams_memo()
    save_group_timers(bot_state.group_timers)
    if cid:
        still_active = any(str(x.get("clan_id") or "") == cid for x in load_all_team_files())
        if not still_active:
            try:
                hist = _load_clan_history()
                if cid in hist:
                    hist.pop(cid, None)
                    _save_clan_history(hist)
                _clan_info_cache.pop(cid, None)
            except Exception:
                pass
    bot_state.log(f"[XIRUS MODZ] Stopped & removed Team #{gid} (Guild {cid})", "warning")
    return stopped


async def api_team_action(request):
    try:
        body = await request.json()
        group_id = str(body.get("group_id") or "").strip()
        clan_id = str(body.get("clan_id") or "").strip()
        action = str(body.get("action") or "").strip().lower()
        if action not in ("pause", "resume", "toggle_pause", "restart", "sync", "stop"):
            return aiohttp.web.json_response({"ok": False, "error": "Invalid action"})
        target_teams = []
        for t in load_all_team_files():
            tgid = str(t.get("group_id") or t.get("clan_id") or "")
            tcid = str(t.get("clan_id") or "")
            if group_id and tgid == group_id:
                target_teams.append(t)
            elif not group_id and clan_id and tcid == clan_id:
                target_teams.append(t)
        if not target_teams:
            return aiohttp.web.json_response({"ok": False, "error": "Team not found"})

        affected = 0
        for t in target_teams:
            accs = t.get("accounts", [])
            cid = str(t.get("clan_id") or "")
            reg = str(t.get("region") or "IND").upper()
            if action == "sync":
                if cid and cid.isdigit():
                    await fetch_clan_info_live(cid, region=reg, force=True)
                for a in accs:
                    u = str(a.get("account_id") or a.get("uid") or "")
                    if u:
                        try:
                            if squad_pool._started:
                                squad_pool.refresh_uid(u)
                            else:
                                asyncio.create_task(br_engine.refresh_account_profile(u))
                        except Exception:
                            pass
                        affected += 1
                bot_state.log(f"[XIRUS MODZ] Synced live glory for Guild {cid}", "success")
            elif action == "stop":
                affected += await _stop_and_remove_team(t)
            elif action in ("pause", "resume", "toggle_pause"):
                if action == "toggle_pause":
                    all_paused = all(
                        bot_state.is_paused(str(a.get("uid") or a.get("account_id") or ""))
                        for a in accs
                    ) if accs else False
                    new_state = not all_paused
                else:
                    new_state = (action == "pause")
                for a in accs:
                    u = str(a.get("uid") or a.get("account_id") or "")
                    if u:
                        bot_state.toggle_pause(u, new_state)
                        if squad_pool._started:
                            squad_pool.pause_uid(u, new_state)
                        affected += 1
            elif action == "restart":
                affected += _restart_team_accounts(t)
        if action == "stop":
            await process_guild_queue()
        return aiohttp.web.json_response({"ok": True, "affected": affected})
    except Exception as e:
        return aiohttp.web.json_response({"ok": False, "error": str(e)})


# ==================== ADDITIONAL USER & ADMIN APIS ====================
async def api_change_password(request):
    s = _current_user(request)
    if not s:
        return aiohttp.web.json_response({"ok": False, "error": "Not logged in"})
    body = await request.json()
    old_pw = str(body.get("old_password", "")).strip()
    new_pw = str(body.get("new_password", "")).strip()
    if not old_pw or not new_pw:
        return aiohttp.web.json_response({"ok": False, "error": "Password required"})
    if len(new_pw) < 4:
        return aiohttp.web.json_response({"ok": False, "error": "New password too short (min 4)"})
    users = load_users()
    u = users.get(s["username"])
    if not u or u.get("password") != _hash_password(old_pw):
        return aiohttp.web.json_response({"ok": False, "error": "Incorrect current password"})
    u["password"] = _hash_password(new_pw)
    users[s["username"]] = u
    save_users(users)
    return aiohttp.web.json_response({"ok": True})


async def api_squad_info(request):
    s = _current_user(request)
    if not s:
        return aiohttp.web.json_response({"ok": False, "error": "Not logged in"})
    clan_id = str(request.rel_url.query.get("clan_id", "")).strip()
    group_id = str(request.rel_url.query.get("group_id", "")).strip()
    if not clan_id and not group_id:
        return aiohttp.web.json_response({"ok": False, "error": "clan_id or group_id is required"})
    bots = []
    token_cache = _load_token_cache()
    for t in load_all_team_files():
        tgid = str(t.get("group_id") or t.get("clan_id") or "")
        tcid = str(t.get("clan_id") or "")
        if group_id:
            if tgid != group_id:
                continue
        elif clan_id and tcid != clan_id:
            continue
        for a in t.get("accounts", []):
            auth_uid = str(a.get("uid", "")).strip()
            account_id = str(a.get("account_id", "")).strip()
            acc_info = bot_state.get_account(auth_uid) or bot_state.get_account(account_id)
            token = acc_info.get("token") or (token_cache.get(auth_uid) or {}).get("token") or a.get("jwt_token") or a.get("token") or ""
            nickname = acc_info.get("nickname") or a.get("nickname") or f"XIRUS_{auth_uid[-4:]}"
            bots.append({
                "nickname": nickname,
                "account_id": account_id or auth_uid,
                "auth_uid": auth_uid,
                "password": str(a.get("password", "")),
                "token": token,
                "level": int(acc_info.get("level") or a.get("level") or 2),
                "region": str(acc_info.get("region") or t.get("region") or "BD"),
            })
    return aiohttp.web.json_response({"ok": True, "clan_id": clan_id, "group_id": group_id, "bots": bots})


async def api_history(request):
    s = _current_user(request)
    if not s:
        return aiohttp.web.json_response({"ok": False, "error": "Not logged in"})
    users = load_users()
    u = users.get(s["username"], {})
    guilds = list(u.get("guilds", []))
    guilds.sort(key=lambda g: g.get("at", 0), reverse=True)
    all_teams = load_all_team_files()
    for g in guilds:
        gid = str(g.get("clan_id") or g.get("guild_id", ""))
        g["current_bots"] = sum(len(t["accounts"]) for t in all_teams if str(t["clan_id"]) == gid)
    return aiohttp.web.json_response({"ok": True, "history": guilds})


async def api_notices(request):
    return aiohttp.web.json_response({
        "ok": True,
        "notices": [n for n in load_notices() if n.get("active", True)],
    })


_clan_info_cache: Dict[str, dict] = {}
_CLAN_CACHE_TTL = 8.0
_clan_match_refresh_ts: Dict[str, float] = {}
_CLAN_MATCH_REFRESH_COOLDOWN = 12.0
_clan_history_memo: Optional[dict] = None
_clan_history_memo_time: float = 0.0
_CLAN_HISTORY_MEMO_TTL = 5.0


async def _fast_refresh_clan_for_uid(uid: str):
    try:
        acc = bot_state.get_account(uid)
        cid = str(acc.get("clan_id") or "")
        reg = str(acc.get("region") or "BD").upper()
        if cid and cid.isdigit():
            now = time.time()
            if now - _clan_match_refresh_ts.get(cid, 0.0) < _CLAN_MATCH_REFRESH_COOLDOWN:
                return
            _clan_match_refresh_ts[cid] = now
            await fetch_clan_info_live(cid, region=reg, force=True)
    except Exception:
        pass


bot_state.on_match_complete_cb = _fast_refresh_clan_for_uid


def _load_clan_history() -> dict:
    global _clan_history_memo, _clan_history_memo_time
    now = time.time()
    if _clan_history_memo is not None and (now - _clan_history_memo_time) < _CLAN_HISTORY_MEMO_TTL:
        return _clan_history_memo
    if os.path.exists(CLAN_HISTORY_FILE):
        try:
            with open(CLAN_HISTORY_FILE, "r", encoding="utf-8") as f:
                d = json.load(f)
                if isinstance(d, dict):
                    _clan_history_memo = d
                    _clan_history_memo_time = now
                    return d
        except Exception:
            pass
    return {}


def _save_clan_history(data: dict) -> None:
    global _clan_history_memo, _clan_history_memo_time
    _clan_history_memo = data
    _clan_history_memo_time = time.time()
    try:
        tmp = CLAN_HISTORY_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, separators=(",", ":"))
        os.replace(tmp, CLAN_HISTORY_FILE)
    except Exception:
        pass


def _jwt_is_fresh(tok: str, server_time: Any = None, cached_at: Any = None) -> Tuple[bool, str]:
    try:
        parts = str(tok).split(".")
        if len(parts) < 2:
            return False, ""
        p = parts[1] + "=" * ((4 - len(parts[1]) % 4) % 4)
        claims = json.loads(base64.urlsafe_b64decode(p))
        exp = float(claims.get("exp") or 0)
        jreg = str(claims.get("lock_region") or claims.get("noti_region") or "").upper()
        # Note: Windows host clock may differ from Garena server clock by days/weeks.
        # Compute elapsed time relative to server_time/cached_at when available rather than comparing raw exp against local time.time().
        try:
            st = float(server_time or 0)
            ca = float(cached_at or 0)
            if exp and st > 0 and ca > 0:
                est_server_now = st + max(0.0, time.time() - ca)
                if exp < est_server_now + 15:
                    return False, jreg
        except Exception:
            pass
        return True, jreg
    except Exception:
        return True, ""


def _pick_clan_auth_candidates(region: str = "BD", clan_id: Optional[str] = None) -> List[Tuple[str, str, int]]:
    reg = str(region or "BD").upper()
    target_cid = str(clan_id or "").strip()
    default_url = _default_client_url(reg)
    raw_items = []
    for prio, src in enumerate((
        list(bot_state.account_credentials.values()),
        list(bot_state.accounts.values()),
        list(_load_token_cache().values()),
    )):
        for item in src:
            if isinstance(item, dict):
                tok = item.get("token") or item.get("jwt_token")
                if tok:
                    raw_items.append((
                        prio,
                        str(tok),
                        str(item.get("region") or "").upper(),
                        str(item.get("server_url") or ""),
                        item.get("server_time"),
                        item.get("cached_at") or item.get("updated_at"),
                        str(item.get("clan_id") or "").strip(),
                    ))
    for t in load_all_team_files():
        treg = str(t.get("region") or "").upper()
        tcat = t.get("created_at")
        tcid = str(t.get("clan_id") or "").strip()
        for a in t.get("accounts", []):
            tok = a.get("jwt_token") or a.get("token")
            if tok:
                raw_items.append((
                    0 if (target_cid and tcid == target_cid) else 3,
                    str(tok),
                    treg,
                    str(a.get("server_url") or ""),
                    a.get("server_time"),
                    tcat,
                    tcid,
                ))

    same_clan = []
    same_region = []
    fallback = []
    seen = set()
    for prio, tok, ireg, isrv, st, ca, icid in raw_items:
        ok, jreg = _jwt_is_fresh(tok, server_time=st, cached_at=ca)
        eff_reg = jreg or ireg or reg
        eff_url = _normalize_server_url(isrv or _default_client_url(eff_reg), eff_reg)
        key = (tok, eff_url)
        if key in seen:
            continue
        seen.add(key)
        entry = (tok, _normalize_server_url(isrv or default_url, reg) if eff_reg == reg else eff_url, int(st) if st and str(st).isdigit() else 0)
        if target_cid and icid == target_cid and ok:
            same_clan.append(entry)
        elif ok and eff_reg == reg:
            same_region.append(entry)
        elif target_cid and icid == target_cid:
            same_region.append(entry)
        elif eff_reg == reg:
            fallback.append(entry)
        elif ok:
            fallback.append(entry)
        else:
            fallback.append(entry)
    def_url = _normalize_server_url(os.getenv("FF_BASE_URL", _default_client_url("IND")), "IND")
    if _DEFAULT_CLAN_API_JWT and (_DEFAULT_CLAN_API_JWT, def_url) not in seen:
        fallback.append((_DEFAULT_CLAN_API_JWT, def_url, int(time.time())))
    return same_clan + same_region + fallback


def _pick_clan_auth(region: str = "BD") -> Tuple[str, str]:
    cands = _pick_clan_auth_candidates(region)
    if cands:
        return cands[0][0], cands[0][1]
    return "", _default_client_url(region)


def _extract_guild_main_info(raw_bytes: bytes, cid: str, default_region: str) -> Optional[Tuple[Dict[str, Any], Dict[str, int]]]:
    if not raw_bytes or len(raw_bytes) < 10:
        return None
    for off in (0, 64, 48, 32, 16):
        if len(raw_bytes) <= off + 6:
            continue
        chunk = raw_bytes[off:]
        try:
            resp_pb = infoClan_pb2.GuildInfoResponse()
            resp_pb.ParseFromString(chunk)
            gi = resp_pb.guildInfo
            if gi and (gi.clanName or gi.clanId):
                info = {
                    "clan_id": str(gi.clanId or cid),
                    "clan_name": str(gi.clanName or f"Guild {cid}"),
                    "captain_uid": int(gi.captainUid or 0),
                    "level": int(gi.clanLevel or 1),
                    "capacity": int(gi.capacity or 55),
                    "member_count": int(gi.memberNum or 0),
                    "approval_method": int(getattr(gi, "approvalMethod", 0) or 0),
                    "slogan": str(gi.slogan or gi.description or ""),
                    "region": str(gi.region or default_region or "BD"),
                    "honor_points": int(gi.honorPoints or 0),
                    "total_glory": int(gi.totalActivity or 0),
                    "weekly_glory": int(gi.weeklyActivity or 0),
                    "next_reward_at": int(resp_pb.nextRewardAt or 0),
                }
                m_map: Dict[str, int] = {}
                for m in getattr(resp_pb, "members", []) or []:
                    muid = str(getattr(m.basicInfo, "uid", 0) or 0)
                    if muid and muid != "0":
                        m_map[muid] = int(getattr(m, "weeklyActivity", 0) or getattr(m, "contribution", 0) or getattr(m, "totalActivity", 0) or 0)
                return info, m_map
        except Exception:
            pass
    return None


async def fetch_clan_info_live(clan_id: str, region: str = "BD", force: bool = False) -> dict:
    cid = str(clan_id or "").strip()
    if not cid or not cid.isdigit():
        return {"ok": False, "clan_id": cid, "clan_name": f"Guild {cid}"}

    now = time.time()
    cached = _clan_info_cache.get(cid)
    if not force and cached and (now - cached.get("ts", 0)) < _CLAN_CACHE_TTL:
        return cached["data"]

    hist = _load_clan_history()
    ch = hist.setdefault(cid, {
        "initial_total_glory": None,
        "initial_weekly_glory": None,
        "started_at": now,
        "history": [],
        "last_info": {},
    })

    info_res: Dict[str, Any] = {}
    member_glory_map: Dict[str, int] = {}
    member_total_map: Dict[str, int] = {}
    member_details_map: Dict[str, dict] = {}
    sync_ok = False
    got_main_info = False
    cands = _pick_clan_auth_candidates(region, clan_id=cid)
    if cands:
        try:
            req_msg = infoClan_pb2.GuildReq()
            req_msg.guildId = int(cid)
            req_msg.garena = 1
            payload_main = AES.new(AES_KEY, AES.MODE_CBC, AES_IV).encrypt(pad(req_msg.SerializeToString(), AES.block_size))
            payload_members = AES.new(AES_KEY, AES.MODE_CBC, AES_IV).encrypt(pad(create_proto({1: int(cid)}), AES.block_size))
            hc = _get_app_http_client()
            for tok, base_url, srv_t in cands[:12]:
                hdrs = {
                    "User-Agent": "UnityPlayer/2022.3.47f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
                    "Accept": "*/*",
                    "Accept-Encoding": "deflate, gzip",
                    "Authorization": f"Bearer {tok}",
                    "Content-Type": "application/x-www-form-urlencoded",
                    "X-GA": "v1 1",
                    "X-GA-SV": str(srv_t if srv_t > 0 else int(now)),
                    "ReleaseVersion": "OB56",
                    "X-Unity-Version": "2022.3.47f1",
                    "Host": base_url.replace("https://", "").replace("http://", "").split("/")[0],
                }
                try:
                    if not info_res:
                        r = await hc.post(f"{base_url}/GetClanMainPageInfo", headers=hdrs, content=payload_main)
                        if r.status_code == 200 and r.content and len(r.content) >= 10:
                            parsed = _extract_guild_main_info(r.content, cid, region)
                            if parsed:
                                info_res, m_map = parsed
                                for k, v in m_map.items():
                                    member_glory_map.setdefault(k, v)
                                sync_ok = True
                                got_main_info = True
                        elif r.status_code in (400, 404):
                            err_txt = br_engine._decode_clan_error_text(r.content)
                            if "NOT_FOUND" in err_txt.upper() or r.status_code == 404:
                                bot_state.record_join_feedback(cid, False, err_txt or "NF_CLAN_CLAN_NOT_FOUND")
                                break
                    if not member_details_map:
                        try:
                            rm = await hc.post(f"{base_url}/GetClanMembers", headers=hdrs, content=payload_members)
                            if rm.status_code == 200 and rm.content and len(rm.content) >= 4:
                                w_map, t_map, d_map = _extract_member_glory_maps(rm.content)
                                if w_map or d_map:
                                    member_glory_map.update(w_map)
                                    member_total_map.update(t_map)
                                    member_details_map.update(d_map)
                                    sync_ok = True
                        except Exception:
                            pass
                    if info_res and member_details_map:
                        break
                except Exception:
                    continue
        except Exception:
            pass

    if sync_ok:
        ch["last_sync_ok"] = True
        ch["last_sync_at"] = int(now)

    if not info_res:
        info_res = dict(ch.get("last_info") or {})
        info_res.setdefault("clan_id", cid)
        info_res.setdefault("clan_name", f"Guild {cid}")
        info_res.setdefault("captain_uid", 0)
        info_res.setdefault("level", 1)
        info_res.setdefault("capacity", 55)
        info_res.setdefault("member_count", 0)
        info_res.setdefault("approval_method", 0)
        info_res.setdefault("slogan", "")
        info_res.setdefault("region", str(region or "BD").upper())
        info_res.setdefault("honor_points", 0)
        info_res.setdefault("total_glory", 0)
        info_res.setdefault("weekly_glory", 0)
        info_res.setdefault("next_reward_at", 0)

    cur_t = int(info_res.get("total_glory", 0) or 0)
    cur_w = int(info_res.get("weekly_glory", 0) or 0)

    if got_main_info:
        if (not ch.get("initial_total_glory")) and cur_t > 0:
            ch["initial_total_glory"] = cur_t
        prev_init_w = int(ch.get("initial_weekly_glory") or 0)
        if not ch.get("weekly_baseline_locked"):
            resolved_w = _resolve_weekly_baseline(ch, cur_t, cur_w)
            ch["initial_weekly_glory"] = resolved_w if (resolved_w > 0 or cur_w == 0) else cur_w
            ch["weekly_baseline_locked"] = True
        elif cur_w > 0 and prev_init_w > 0 and cur_w < prev_init_w:
            ch["initial_weekly_glory"] = cur_w

    init_t = int(ch.get("initial_total_glory") or 0)
    init_w = _resolve_weekly_baseline(ch, cur_t, cur_w)
    locked_w = bool(ch.get("weekly_baseline_locked"))

    if member_glory_map:
        ch["member_glory"] = member_glory_map
    if member_total_map:
        ch["member_total_glory"] = member_total_map
    if member_details_map:
        ch["member_details"] = member_details_map

    # Calculate gained glory strictly from our launched bots/groups in this guild (never outsiders)
    cid_teams = [t for t in load_all_team_files() if str(t.get("clan_id") or "") == cid]
    bm = _compute_guild_bots_metrics(cid, ch, cid_teams)
    bots_glory = int(bm["bots_glory"])
    bots_gained = int(bm["bots_gained"])

    pts = list(ch.get("history") or [])
    last_pt = pts[-1] if pts else None
    should_append = (sync_ok or bots_glory > 0 or bots_gained > 0 or cur_t > 0 or cur_w > 0) and (
        last_pt is None
        or (now - float(last_pt.get("t", 0))) >= 45
        or last_pt.get("bots_gained") != bots_gained
        or last_pt.get("bots_glory") != bots_glory
    )
    if should_append:
        pts.append({
            "t": int(now),
            "time": datetime.now().strftime("%H:%M"),
            "total_glory": cur_t,
            "weekly_glory": cur_w,
            "bots_glory": bots_glory,
            "bots_gained": bots_gained,
            "weekly_gained": bots_gained,
            "total_gained": bots_gained,
        })
        if len(pts) > 40:
            pts = pts[-40:]
    ch["history"] = pts
    prev_li = ch.get("last_info") or {}
    if sync_ok or not prev_li or (cur_t > 0 or cur_w > 0):
        ch["last_info"] = info_res
    if cid in bot_state.guild_join_feedback:
        ch["join_feedback"] = dict(bot_state.guild_join_feedback[cid])
    hist[cid] = ch
    _save_clan_history(hist)

    out = {
        "ok": True,
        **info_res,
        "initial_total_glory": init_t,
        "initial_weekly_glory": init_w,
        "weekly_baseline_locked": locked_w,
        "bots_glory": bots_glory,
        "bots_gained": bots_gained,
        "archived_bots_gained": int(bm["archived_gained"]),
        "total_gained": bots_gained,
        "weekly_gained": bots_gained,
        "history": pts,
        "member_glory": ch.get("member_glory", {}),
        "member_total_glory": ch.get("member_total_glory", {}),
        "member_details": ch.get("member_details", {}),
        "sync_ok": bool(sync_ok or ch.get("last_sync_ok", False)),
        "updated_at": int(ch.get("last_sync_at") or 0),
    }
    _clan_info_cache[cid] = {
        "ts": now if sync_ok else (now - _CLAN_CACHE_TTL + 2.0),
        "data": out,
    }
    return out


async def api_clan_info(request):
    clan_id = str(request.rel_url.query.get("clan_id", "")).strip()
    region = str(request.rel_url.query.get("region", "BD")).strip() or "BD"
    force = request.rel_url.query.get("refresh") in ("1", "true", "yes")
    data = await fetch_clan_info_live(clan_id, region=region, force=force)
    return aiohttp.web.json_response(data)


async def api_clan_members(request):
    clan_id = str(request.rel_url.query.get("clan_id") or request.rel_url.query.get("clanid") or "").strip()
    region = str(request.rel_url.query.get("region", "IND")).strip() or "IND"
    if not clan_id or not clan_id.isdigit():
        return aiohttp.web.json_response({"ok": False, "success": False, "status_code": 400, "message": "clan_id query parameter required"}, status=400)
    data = await fetch_clan_info_live(clan_id, region=region, force=True)
    members = list((data.get("member_details") or {}).values())
    if not members and data.get("member_glory"):
        members = [
            {"uid": int(k) if str(k).isdigit() else k, "weekly_glory": v, "total_glory": (data.get("member_total_glory") or {}).get(k, v)}
            for k, v in (data.get("member_glory") or {}).items()
        ]
    return aiohttp.web.json_response({
        "ok": True,
        "success": True,
        "clan_id": int(clan_id),
        "total_members": len(members),
        "bots_glory": int(data.get("bots_glory") or 0),
        "bots_gained": int(data.get("bots_gained") or 0),
        "members": members,
    })


async def api_clan_reset_baseline(request):
    s = _current_user(request)
    if not s:
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    body = await request.json()
    cid = str(body.get("clan_id") or "").strip()
    region = str(body.get("region") or "BD").strip() or "BD"
    if not cid or not cid.isdigit():
        return aiohttp.web.json_response({"ok": False, "error": "Invalid clan_id"})
    live = await fetch_clan_info_live(cid, region=region, force=True)
    hist = _load_clan_history()
    ch = hist.get(cid, {})
    cur_t = int(live.get("total_glory") or (ch.get("last_info") or {}).get("total_glory") or 0)
    cur_w = int(live.get("weekly_glory") or (ch.get("last_info") or {}).get("weekly_glory") or 0)
    ch["initial_total_glory"] = cur_t
    ch["initial_weekly_glory"] = cur_w
    ch["weekly_baseline_locked"] = True
    ch["started_at"] = time.time()
    ch["initial_member_glory"] = {k: int(v) for k, v in (ch.get("member_glory") or {}).items()}
    ch["archived_groups_gained"] = {}
    gb_all = {}
    d_map = ch.get("member_details") or {}
    w_map = ch.get("member_glory") or {}
    t_map = ch.get("member_total_glory") or {}
    for t in load_all_team_files():
        if str(t.get("clan_id") or "") != cid:
            continue
        gid = str(t.get("group_id") or cid)
        gb = gb_all.setdefault(gid, {})
        for a in (t.get("accounts") or []):
            auid = str(a.get("uid") or "").strip()
            cands = _bot_candidate_ids(a, bot_state.get_account(auid) if auid else None)
            if not cands:
                continue
            found_id = next((c for c in cands if c in d_map or c in w_map or c in t_map), None)
            if found_id:
                det = d_map.get(found_id) or {}
                gb[found_id] = {
                    "weekly": int(det.get("weekly_glory") if det.get("weekly_glory") is not None else (w_map.get(found_id) or 0)),
                    "total": int(det.get("total_glory") if det.get("total_glory") is not None else (t_map.get(found_id) or 0)),
                }
            else:
                gb[cands[0]] = {"weekly": 0, "total": 0}
    ch["group_bot_baselines"] = gb_all
    hist[cid] = ch
    _save_clan_history(hist)
    _clan_info_cache.pop(cid, None)
    data = await fetch_clan_info_live(cid, region=region, force=False)
    return aiohttp.web.json_response(data)


# Admin Panel APIs
async def api_admin_login(request):
    try:
        body = await request.json()
        if str(body.get("password", "")) != ADMIN_PASSWORD:
            return aiohttp.web.json_response({"ok": False, "error": "Incorrect admin password"})
        token = _make_session_token()
        _sessions[token] = {"username": "__admin__", "is_admin": True, "created": time.time()}
        resp = aiohttp.web.json_response({"ok": True})
        resp.set_cookie("session", token, max_age=86400, httponly=True, samesite="Lax")
        return resp
    except Exception as e:
        return aiohttp.web.json_response({"ok": False, "error": str(e)})


async def api_admin_create_coupon(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    body = await request.json()
    credits = max(1, int(body.get("credits", 1)))
    count = max(1, min(20, int(body.get("count", 1))))
    coupons = load_coupons()
    codes = []
    now_t = time.time()
    for _ in range(count):
        code = "XIRUS-" + secrets.token_hex(4).upper()
        coupons[code] = {"credits": credits, "created": now_t, "used_by": None}
        codes.append(code)
    save_coupons(coupons)
    return aiohttp.web.json_response({"ok": True, "code": codes[0], "codes": codes, "credits": credits, "count": len(codes)})


async def api_admin_coupons(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    out = [{"code": k, **v} for k, v in load_coupons().items()]
    out.sort(key=lambda x: x.get("created", 0), reverse=True)
    return aiohttp.web.json_response({"ok": True, "coupons": out})


async def api_admin_users(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    out = [
        {"username": k, "credits": v.get("credits", 0), "guilds": v.get("guilds", []), "created": v.get("created", 0)}
        for k, v in load_users().items()
    ]
    out.sort(key=lambda x: x.get("created", 0), reverse=True)
    return aiohttp.web.json_response({"ok": True, "users": out})


async def api_admin_add_credits(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    body = await request.json()
    username = str(body.get("username", "")).strip().lower()
    amount = int(body.get("amount", 0))
    users = load_users()
    if username not in users:
        return aiohttp.web.json_response({"ok": False, "error": "User not found"})
    users[username]["credits"] = users[username].get("credits", 0) + amount
    save_users(users)
    return aiohttp.web.json_response({"ok": True, "new_balance": users[username]["credits"]})


async def api_admin_notices(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    return aiohttp.web.json_response({"ok": True, "notices": load_notices()})


async def api_admin_notice_create(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    body = await request.json()
    title = str(body.get("title", "")).strip()
    msg = str(body.get("message", "")).strip()
    if not title or not msg:
        return aiohttp.web.json_response({"ok": False, "error": "Title and message required"})
    notices = load_notices()
    notices.append({"id": secrets.token_hex(6), "title": title, "message": msg, "active": True, "created": time.time()})
    save_notices(notices)
    return aiohttp.web.json_response({"ok": True})


async def api_admin_notice_dismiss(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    body = await request.json()
    nid = str(body.get("id", "")).strip()
    save_notices([n for n in load_notices() if n.get("id") != nid])
    return aiohttp.web.json_response({"ok": True})


async def api_admin_stats(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    users = load_users()
    coupons = load_coupons()
    total_spent = sum(sum(int(g.get("count", 0) or 0) for g in u.get("guilds", [])) for u in users.values())
    accs = list(bot_state.accounts.values())
    online_bots = sum(
        1 for a in accs
        if not a.get("is_paused")
        and any(k in str(a.get("status", "")).upper() for k in ("ONLINE", "IN_MATCH", "SEARCHING", "IN_TEAM", "JOINING", "CONNECTING"))
    )
    active_matches = sum(int(a.get("active_matches", 0) or 0) for a in accs)
    clan_hist = _load_clan_history()
    live_weekly_glory = sum(int((ch.get("last_info") or {}).get("weekly_glory", 0) or 0) for ch in clan_hist.values())
    return aiohttp.web.json_response({
        "ok": True,
        "total_users": len(users),
        "total_credits": sum(int(u.get("credits", 0)) for u in users.values()),
        "total_spent": total_spent,
        "total_coupons": len(coupons),
        "total_coupon_credits": sum(int(c.get("credits", 0)) for c in coupons.values()),
        "total_glory": live_weekly_glory or _load_glory(),
        "total_matches": bot_state.total_matches,
        "online_bots": online_bots,
        "total_bots": len(accs),
        "active_matches": active_matches,
    })


async def api_admin_coupon_delete(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    body = await request.json()
    mode = str(body.get("mode") or "single").strip().lower()
    code = str(body.get("code") or "").strip().upper()
    coupons = load_coupons()
    removed = 0
    if mode == "used":
        for k in [k for k, v in coupons.items() if v.get("used_by")]:
            del coupons[k]
            removed += 1
    elif code and code in coupons:
        del coupons[code]
        removed = 1
    else:
        return aiohttp.web.json_response({"ok": False, "error": "Coupon not found"})
    save_coupons(coupons)
    return aiohttp.web.json_response({"ok": True, "removed": removed})


async def api_admin_user_action(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    body = await request.json()
    username = str(body.get("username") or "").strip().lower()
    action = str(body.get("action") or "").strip().lower()
    users = load_users()
    if action == "create_user":
        pw = str(body.get("password") or "").strip()
        cr = max(0, int(body.get("credits", 0) or 0))
        if len(username) < 3 or not username.isalnum():
            return aiohttp.web.json_response({"ok": False, "error": "Username must be ≥3 alphanumeric chars"})
        if len(pw) < 4:
            return aiohttp.web.json_response({"ok": False, "error": "Password must be at least 4 characters"})
        if username in users:
            return aiohttp.web.json_response({"ok": False, "error": "Username already exists"})
        users[username] = {"password": _hash_password(pw), "credits": cr, "created": time.time(), "guilds": [], "is_admin": False}
        save_users(users)
        return aiohttp.web.json_response({"ok": True, "username": username, "credits": cr})
    if username not in users:
        return aiohttp.web.json_response({"ok": False, "error": "User not found"})
    if action == "set_credits":
        val = max(0, int(body.get("credits", 0)))
        users[username]["credits"] = val
        save_users(users)
        return aiohttp.web.json_response({"ok": True, "new_balance": val})
    if action == "reset_password":
        pw = str(body.get("password") or "").strip()
        if len(pw) < 4:
            return aiohttp.web.json_response({"ok": False, "error": "Password must be at least 4 characters"})
        users[username]["password"] = _hash_password(pw)
        save_users(users)
        return aiohttp.web.json_response({"ok": True})
    if action == "delete_user":
        if users[username].get("is_admin"):
            return aiohttp.web.json_response({"ok": False, "error": "Cannot delete admin account"})
        del users[username]
        save_users(users)
        return aiohttp.web.json_response({"ok": True})
    return aiohttp.web.json_response({"ok": False, "error": "Invalid user action"})


async def api_admin_squads(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    res = await api_teams(request)
    return res


async def api_admin_settings(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    if request.method == "POST":
        body = await request.json()
        if "max_concurrent_matches" in body:
            br_engine.MAX_CONCURRENT_MATCHES = max(0, int(body["max_concurrent_matches"]))
        if "match_idle_timeout" in body:
            br_engine.MATCH_IDLE_TIMEOUT = max(8.0, float(body["match_idle_timeout"]))
        if "match_search_timeout" in body:
            br_engine.MATCH_SEARCH_TIMEOUT = max(15.0, float(body["match_search_timeout"]))
        if "token_cache_ttl" in body:
            v = max(300, int(body["token_cache_ttl"]))
            br_engine.TOKEN_CACHE_TTL = v
            globals()["TOKEN_CACHE_TTL"] = v
        if squad_pool._started:
            squad_pool.update_engine_config({
                "max_concurrent_matches": br_engine.MAX_CONCURRENT_MATCHES,
                "max_total_matches": br_engine.MAX_TOTAL_MATCHES,
                "match_idle_timeout": br_engine.MATCH_IDLE_TIMEOUT,
                "match_search_timeout": br_engine.MATCH_SEARCH_TIMEOUT,
                "token_cache_ttl": br_engine.TOKEN_CACHE_TTL,
            })
        bot_state.log(
            f"[ADMIN] Engine updated: MaxConc={br_engine.MAX_CONCURRENT_MATCHES}, Idle={br_engine.MATCH_IDLE_TIMEOUT}s, Search={br_engine.MATCH_SEARCH_TIMEOUT}s",
            "info",
        )
    return aiohttp.web.json_response({
        "ok": True,
        "max_concurrent_matches": int(br_engine.MAX_CONCURRENT_MATCHES),
        "match_idle_timeout": float(br_engine.MATCH_IDLE_TIMEOUT),
        "match_search_timeout": float(br_engine.MATCH_SEARCH_TIMEOUT),
        "token_cache_ttl": int(br_engine.TOKEN_CACHE_TTL),
    })


async def api_admin_bulk_action(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    body = await request.json()
    action = str(body.get("action") or "").strip().lower()
    if action == "clear_logs":
        bot_state.logs = []
        return aiohttp.web.json_response({"ok": True, "message": "Logs cleared"})
    if action == "sync_guilds":
        teams = load_all_team_files()
        cids = {(str(t.get("clan_id") or ""), str(t.get("region") or "BD").upper()) for t in teams if t.get("clan_id")}
        if cids:
            await asyncio.gather(*(fetch_clan_info_live(c, region=r, force=True) for c, r in cids), return_exceptions=True)
        return aiohttp.web.json_response({"ok": True, "synced": len(cids)})
    if action in ("pause_all", "resume_all"):
        new_p = (action == "pause_all")
        for u in list(bot_state.accounts.keys()):
            bot_state.toggle_pause(u, new_p)
        return aiohttp.web.json_response({"ok": True, "paused": new_p, "affected": len(bot_state.accounts)})
    if action == "restart_all":
        teams = load_all_team_files()
        restarted = sum(_restart_team_accounts(t) for t in teams)
        return aiohttp.web.json_response({"ok": True, "restarted": restarted, "squads": len(teams)})
    return aiohttp.web.json_response({"ok": False, "error": "Invalid bulk action"})


async def api_admin_logs(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    logs = list(bot_state.logs[-150:])
    return aiohttp.web.json_response({"ok": True, "logs": logs})


async def api_admin_history(request):
    s = _current_user(request)
    if not s or not s.get("is_admin"):
        return aiohttp.web.json_response({"ok": False, "error": "Unauthorized"})
    users = load_users()
    rows = []
    for uname, u in users.items():
        for g in u.get("guilds", []):
            rows.append({
                "username": uname,
                "guild_id": g.get("clan_id") or g.get("guild_id"),
                "count": g.get("count"),
                "region": g.get("region", "BD"),
                "at": g.get("at", 0),
            })
    rows.sort(key=lambda x: x.get("at", 0), reverse=True)
    return aiohttp.web.json_response({"ok": True, "history": rows[:500]})


def _parse_launch_payload(body: dict) -> Tuple[Optional[dict], Optional[aiohttp.web.Response]]:
    guild_id = str(body.get("guild_id") or body.get("clan_id") or "").strip()
    if not guild_id:
        return None, aiohttp.web.json_response(
            {"ok": False, "error": "guild_id is required to launch"},
            status=400,
        )
    if not guild_id.isdigit():
        return None, aiohttp.web.json_response(
            {"ok": False, "error": "guild_id must contain digits only"},
            status=400,
        )
    count = max(1, min(4, int(body.get("count", 4) or 4)))
    raw_reg = str(body.get("region") or "").strip().upper()
    reg_alias = {"INDIA": "IND", "BANGLADESH": "BD", "INDONESIA": "ID", "SINGAPORE": "SG", "PAKISTAN": "PK", "VIETNAM": "VN", "THAILAND": "TH", "BRAZIL": "BR", "MIDDLE EAST": "ME"}
    region = reg_alias.get(raw_reg, raw_reg) or "IND"
    defaults = load_bio_settings()
    raw_bio = body.get("bio_prefix")
    if raw_bio is None or str(raw_bio).strip() == "":
        raw_bio = body.get("bio")
    bio_prefix = str(raw_bio or "").strip()[:100] or defaults["prefix"]

    raw_guest = body.get("guest_prefix")
    for alias in ("guest_username", "guest_name", "username_prefix"):
        if raw_guest is None or str(raw_guest).strip() == "":
            raw_guest = body.get(alias)
    guest_prefix = str(raw_guest or "").strip()[:50] or defaults["guest_prefix"]

    raw_tm = body.get("timer_minutes")
    if raw_tm is not None and str(raw_tm).strip() != "":
        timer_minutes = max(0, int(raw_tm))
    else:
        timer_minutes = defaults["timer_minutes"]
    return {
        "guild_id": guild_id,
        "count": count,
        "region": region,
        "bio_prefix": bio_prefix,
        "guest_prefix": guest_prefix,
        "timer_minutes": timer_minutes,
    }, None


async def api_web_launch(request):
    """Web dashboard launch endpoint (does not require external API key)."""
    try:
        body = await request.json()
    except Exception:
        return aiohttp.web.json_response({"ok": False, "error": "JSON body required"}, status=400)
    parsed, err_resp = _parse_launch_payload(body)
    if err_resp:
        return err_resp
    response_data = await enqueue_or_launch_guild(
        parsed["guild_id"], parsed["count"], parsed["region"],
        parsed["bio_prefix"], parsed["guest_prefix"], parsed["timer_minutes"], "web"
    )
    return aiohttp.web.json_response(response_data)


async def _consume_v1_api_key(request, body: Optional[dict] = None, count_launch: bool = True) -> Tuple[Optional[dict], Optional[aiohttp.web.Response]]:
    raw_key = _extract_raw_api_key(request, body if isinstance(body, dict) else None)
    if not raw_key:
        return None, aiohttp.web.json_response(
            {"ok": False, "error": "API key required (pass X-API-Key header, Authorization: Bearer <key>, or api_key)"},
            status=401,
        )
    found = _find_api_key_record(raw_key)
    if not found:
        return None, aiohttp.web.json_response({"ok": False, "error": "Invalid API key"}, status=401)
    kid, rec = found
    if not rec.get("active", True):
        return None, aiohttp.web.json_response({"ok": False, "error": "API key is disabled"}, status=403)

    if not count_launch:
        limit = int(rec.get("launch_limit", 0) or 0)
        used = int(rec.get("launches_used", 0) or 0)
        return {
            "id": kid,
            "name": str(rec.get("name") or "API Key"),
            "launch_limit": limit,
            "launches_used": used,
            "launches_remaining": max(0, limit - used) if limit > 0 else None,
        }, None

    async with bot_state._api_key_lock:
        keys = _load_api_keys()
        cur = keys.get(kid)
        if not cur:
            return None, aiohttp.web.json_response({"ok": False, "error": "Invalid API key"}, status=401)
        if not cur.get("active", True):
            return None, aiohttp.web.json_response({"ok": False, "error": "API key is disabled"}, status=403)
        limit = int(cur.get("launch_limit", 0) or 0)
        used = int(cur.get("launches_used", 0) or 0)
        if limit > 0 and used >= limit:
            return None, aiohttp.web.json_response({
                "ok": False,
                "error": f"Launch limit reached for API key '{cur.get('name', 'API Key')}' ({used}/{limit})",
                "launches_used": used,
                "launch_limit": limit,
            }, status=429)
        cur["launches_used"] = used + 1
        cur["last_used_at"] = time.time()
        keys[kid] = cur
        _save_api_keys(keys)
        new_used = cur["launches_used"]
        return {
            "id": kid,
            "name": str(cur.get("name") or "API Key"),
            "launch_limit": limit,
            "launches_used": new_used,
            "launches_remaining": max(0, limit - new_used) if limit > 0 else None,
        }, None


async def api_v1_launch(request):
    """Public/client API to launch (or queue) bots. Requires an active API key & respects launch_limit."""
    try:
        body = await request.json()
    except Exception:
        body = None

    if not isinstance(body, dict) or not body:
        key_meta, err_resp = await _consume_v1_api_key(request, None, count_launch=False)
        if err_resp:
            return err_resp
        return aiohttp.web.json_response({"ok": False, "error": "JSON body required"}, status=400)

    parsed, err_resp = _parse_launch_payload(body)
    if err_resp:
        _, auth_err = await _consume_v1_api_key(request, body, count_launch=False)
        return auth_err or err_resp

    key_meta, err_resp = await _consume_v1_api_key(request, body, count_launch=True)
    if err_resp:
        return err_resp

    response_data = await enqueue_or_launch_guild(
        parsed["guild_id"], parsed["count"], parsed["region"],
        parsed["bio_prefix"], parsed["guest_prefix"], parsed["timer_minutes"], "api"
    )
    response_data["api_key_name"] = key_meta["name"]
    response_data["launches_used"] = key_meta["launches_used"]
    response_data["launch_limit"] = key_meta["launch_limit"]
    response_data["launches_remaining"] = key_meta["launches_remaining"]
    return aiohttp.web.json_response(response_data)


async def api_v1_info(request):
    """Return read-only runtime and guild information (requires valid active API key)."""
    key_meta, err_resp = await _consume_v1_api_key(request, None, count_launch=False)
    if err_resp:
        return err_resp

    stats_response = await api_stats(request)
    try:
        stats = json.loads(stats_response.text or "{}")
    except Exception:
        stats = {}

    run_ids = sorted(get_running_guild_ids())
    enriched_teams, _ = _build_enriched_teams_data()
    return aiohttp.web.json_response({
        "ok": True,
        "instance_id": _INSTANCE_ID,
        "api_key": {
            "name": key_meta["name"],
            "launch_limit": key_meta["launch_limit"],
            "launches_used": key_meta["launches_used"],
            "launches_remaining": key_meta["launches_remaining"],
        },
        "running_guilds": len(run_ids),
        "running_guild_ids": run_ids,
        "max_concurrent_guilds": bot_state.max_concurrent_guilds,
        "queued": len(bot_state.guild_queue),
        "stats": stats,
        "teams": enriched_teams,
    })


async def api_v1_stop(request):
    """Stop a running guild or group via API key."""
    try:
        body = await request.json()
    except Exception:
        body = {}
    key_meta, err_resp = await _consume_v1_api_key(request, body if isinstance(body, dict) else None, count_launch=False)
    if err_resp:
        return err_resp
    if not isinstance(body, dict):
        return aiohttp.web.json_response({"ok": False, "error": "JSON body required"}, status=400)
    group_id = str(body.get("group_id") or "").strip()
    clan_id = str(body.get("clan_id") or body.get("guild_id") or "").strip()
    if not group_id and not clan_id:
        return aiohttp.web.json_response({"ok": False, "error": "group_id or guild_id required"}, status=400)
    res = await _stop_guild_or_group_internal(group_id, clan_id)
    return aiohttp.web.json_response(res)


# ==================== CLUSTER ROUTER APIs (1-API MULTI-SERVER) ====================
async def api_v1_cluster_launch(request):
    """Unified 1-API endpoint that distributes launches across connected servers by free slots."""
    try:
        body = await request.json()
    except Exception:
        body = None
    if not isinstance(body, dict) or not body:
        _, auth_err = await _consume_v1_api_key(request, None, count_launch=False)
        return auth_err or aiohttp.web.json_response({"ok": False, "error": "JSON body required"}, status=400)

    parsed, err_resp = _parse_launch_payload(body)
    if err_resp:
        _, auth_err = await _consume_v1_api_key(request, body, count_launch=False)
        return auth_err or err_resp

    key_meta, auth_err = await _consume_v1_api_key(request, body, count_launch=True)
    if auth_err:
        return auth_err

    target_node = str(body.get("target_node_id") or "").strip() or None
    res = await cluster_router.cluster_launch(parsed, source="api", target_node_id=target_node)
    if res.get("ok"):
        bot_state.record_launch_request(parsed["guild_id"], parsed["count"], parsed["region"], res, "api")
        res["api_key_name"] = key_meta["name"]
        res["launches_used"] = key_meta["launches_used"]
        res["launch_limit"] = key_meta["launch_limit"]
        res["launches_remaining"] = key_meta["launches_remaining"]
        return aiohttp.web.json_response(res)
    return aiohttp.web.json_response(res, status=503)


async def api_v1_cluster_status(request):
    _, auth_err = await _consume_v1_api_key(request, None, count_launch=False)
    if auth_err:
        return auth_err
    force = request.rel_url.query.get("refresh") in ("1", "true", "yes")
    return aiohttp.web.json_response(await cluster_router.get_cluster_status(force=force, local_instance_id=_INSTANCE_ID))


async def api_v1_cluster_stop(request):
    try:
        body = await request.json()
    except Exception:
        body = {}
    _, auth_err = await _consume_v1_api_key(request, body if isinstance(body, dict) else None, count_launch=False)
    if auth_err:
        return auth_err
    gid = str((body or {}).get("guild_id") or (body or {}).get("clan_id") or "").strip()
    tnid = str((body or {}).get("node_id") or "").strip() or None
    if not gid:
        return aiohttp.web.json_response({"ok": False, "error": "guild_id is required"}, status=400)
    return aiohttp.web.json_response(await cluster_router.cluster_stop(gid, target_node_id=tnid))


def _resolve_self_peer_info(request) -> Tuple[Optional[dict], set]:
    pub = str(os.environ.get("PUBLIC_URL") or "").strip().rstrip("/")
    proto = str(request.headers.get("X-Forwarded-Proto") or request.scheme or "http").split(",")[0].strip()
    host = str(request.headers.get("X-Forwarded-Host") or request.host or "").split(",")[0].strip()
    urls = set()
    if pub:
        urls.add(pub)
    if host:
        urls.add(f"{proto}://{host}")
    candidate_url = pub or (f"{proto}://{host}" if host else "")
    low = candidate_url.lower()
    if not candidate_url or any(b in low for b in ("localhost", "127.0.0.1", "0.0.0.0")):
        return None, urls
    keys = _load_api_keys()
    active_key = ""
    for rec in keys.values():
        if isinstance(rec, dict) and rec.get("active", True) and rec.get("key"):
            active_key = str(rec["key"]).strip()
            break
    if not active_key:
        raw_k = "hg_" + secrets.token_hex(16)
        kid = "key_" + secrets.token_hex(6)
        keys[kid] = {
            "id": kid,
            "name": "Cluster Mesh Key",
            "key": raw_k,
            "key_preview": raw_k[:7] + "..." + raw_k[-4:],
            "launch_limit": 0,
            "launches_used": 0,
            "active": True,
            "created_at": time.time(),
            "last_used_at": None,
        }
        _save_api_keys(keys)
        active_key = raw_k
    return {"name": host or "Node", "base_url": candidate_url, "api_key": active_key}, urls


async def api_v1_cluster_peers_sync(request):
    """Receive cluster peer mesh list so every web node sees all sibling nodes' running guilds."""
    try:
        body = await request.json()
    except Exception:
        body = {}
    _, auth_err = await _consume_v1_api_key(request, body if isinstance(body, dict) else None, count_launch=False)
    if auth_err:
        return auth_err
    peers = body.get("peers") if isinstance(body, dict) else []
    if not isinstance(peers, list):
        return aiohttp.web.json_response({"ok": False, "error": "peers array required"}, status=400)
    _, self_urls = _resolve_self_peer_info(request)
    added = await cluster_router.merge_peers(peers, self_urls=self_urls)
    return aiohttp.web.json_response({"ok": True, "added": added, "node_count": len(cluster_router.load_nodes())})


async def api_cluster_nodes_list(request):
    force = request.rel_url.query.get("refresh") in ("1", "true", "yes")
    self_peer, _ = _resolve_self_peer_info(request)
    if cluster_router.load_nodes():
        cluster_router.schedule_peer_mesh_sync(self_peer)
    return aiohttp.web.json_response(await cluster_router.get_cluster_status(force=force, local_instance_id=_INSTANCE_ID))


async def api_cluster_nodes_add(request):
    try:
        body = await request.json()
        node = await cluster_router.add_node(
            name=str(body.get("name") or ""),
            base_url=str(body.get("base_url") or body.get("url") or ""),
            api_key=str(body.get("api_key") or ""),
            max_guilds=int(body.get("max_guilds") or 0),
            enabled=bool(body.get("enabled", True)),
        )
        snap = await cluster_router.fetch_node_status(node, force=True)
        self_peer, _ = _resolve_self_peer_info(request)
        cluster_router.schedule_peer_mesh_sync(self_peer, force=True)
        return aiohttp.web.json_response({"ok": True, "node": snap})
    except ValueError as ve:
        return aiohttp.web.json_response({"ok": False, "error": str(ve)}, status=400)
    except Exception as e:
        return aiohttp.web.json_response({"ok": False, "error": str(e)}, status=400)


async def api_cluster_nodes_update(request):
    try:
        body = await request.json()
    except Exception:
        return aiohttp.web.json_response({"ok": False, "error": "JSON body required"}, status=400)
    nid = str(body.get("id") or "").strip()
    if not nid:
        return aiohttp.web.json_response({"ok": False, "error": "Node id required"}, status=400)
    updated = await cluster_router.update_node(nid, body)
    if not updated:
        return aiohttp.web.json_response({"ok": False, "error": "Node not found"}, status=404)
    snap = await cluster_router.fetch_node_status(updated, force=True)
    return aiohttp.web.json_response({"ok": True, "node": snap})


async def api_cluster_nodes_delete(request):
    try:
        body = await request.json()
    except Exception:
        return aiohttp.web.json_response({"ok": False, "error": "JSON body required"}, status=400)
    nid = str(body.get("id") or "").strip()
    if not nid:
        return aiohttp.web.json_response({"ok": False, "error": "Node id required"}, status=400)
    ok = await cluster_router.delete_node(nid)
    return aiohttp.web.json_response({"ok": ok, "deleted": nid} if ok else {"ok": False, "error": "Node not found"}, status=200 if ok else 404)


async def api_cluster_web_launch(request):
    try:
        body = await request.json()
    except Exception:
        return aiohttp.web.json_response({"ok": False, "error": "JSON body required"}, status=400)
    parsed, err_resp = _parse_launch_payload(body)
    if err_resp:
        return err_resp
    target_node = str(body.get("target_node_id") or "").strip() or None
    res = await cluster_router.cluster_launch(parsed, source="web", target_node_id=target_node)
    if res.get("ok"):
        bot_state.record_launch_request(parsed["guild_id"], parsed["count"], parsed["region"], res, "web")
    return aiohttp.web.json_response(res, status=200 if res.get("ok") else 503)


async def api_cluster_web_stop(request):
    try:
        body = await request.json()
    except Exception:
        return aiohttp.web.json_response({"ok": False, "error": "JSON body required"}, status=400)
    gid = str(body.get("guild_id") or body.get("clan_id") or "").strip()
    tnid = str(body.get("node_id") or "").strip() or None
    if not gid:
        return aiohttp.web.json_response({"ok": False, "error": "guild_id is required"}, status=400)
    return aiohttp.web.json_response(await cluster_router.cluster_stop(gid, target_node_id=tnid))


async def api_cluster_queue_remove(request):
    try:
        body = await request.json()
    except Exception:
        return aiohttp.web.json_response({"ok": False, "error": "JSON body required"}, status=400)
    qid = str(body.get("id") or "").strip()
    idx = body.get("index")
    ok = await cluster_router.remove_queue_item(qid, int(idx) if idx is not None else None)
    return aiohttp.web.json_response({"ok": ok, "queue": cluster_router.load_queue()} if ok else {"ok": False, "error": "Queue item not found"}, status=200 if ok else 404)


# ==================== API KEY MANAGEMENT ====================
async def api_keys_list(request):
    keys = _load_api_keys()
    items = []
    for kid, rec in keys.items():
        if not isinstance(rec, dict):
            continue
        limit = int(rec.get("launch_limit", 0) or 0)
        used = int(rec.get("launches_used", 0) or 0)
        items.append({
            "id": str(rec.get("id") or kid),
            "name": str(rec.get("name") or "API Key"),
            "key": str(rec.get("key") or ""),
            "key_preview": str(rec.get("key_preview") or ""),
            "launch_limit": limit,
            "launches_used": used,
            "launches_remaining": max(0, limit - used) if limit > 0 else None,
            "active": bool(rec.get("active", True)),
            "created_at": float(rec.get("created_at") or 0),
            "last_used_at": float(rec.get("last_used_at") or 0),
        })
    items.sort(key=lambda x: x["created_at"], reverse=True)
    return aiohttp.web.json_response({"ok": True, "keys": items})


async def api_keys_create(request):
    try:
        body = await request.json()
    except Exception:
        return aiohttp.web.json_response({"ok": False, "error": "JSON body required"}, status=400)
    name = str(body.get("name") or "").strip() or f"API Key {len(_load_api_keys()) + 1}"
    if len(name) > 60:
        return aiohttp.web.json_response({"ok": False, "error": "Key name too long (max 60 chars)"}, status=400)
    try:
        launch_limit = max(0, int(body.get("launch_limit", 0) or 0))
    except Exception:
        return aiohttp.web.json_response({"ok": False, "error": "Invalid launch_limit"}, status=400)

    raw_key = "hg_" + secrets.token_hex(16)
    key_id = "k_" + secrets.token_hex(6)
    rec = {
        "id": key_id,
        "name": name,
        "key": raw_key,
        "key_hash": hashlib.sha256(raw_key.encode()).hexdigest(),
        "key_preview": f"{raw_key[:10]}...{raw_key[-4:]}",
        "launch_limit": launch_limit,
        "launches_used": 0,
        "active": True,
        "created_at": time.time(),
        "last_used_at": 0,
    }
    async with bot_state._api_key_lock:
        keys = _load_api_keys()
        keys[key_id] = rec
        _save_api_keys(keys)
    return aiohttp.web.json_response({"ok": True, "key": rec})


async def api_keys_update(request):
    try:
        body = await request.json()
    except Exception:
        return aiohttp.web.json_response({"ok": False, "error": "JSON body required"}, status=400)
    key_id = str(body.get("id") or "").strip()
    if not key_id:
        return aiohttp.web.json_response({"ok": False, "error": "Key id required"}, status=400)
    async with bot_state._api_key_lock:
        keys = _load_api_keys()
        rec = keys.get(key_id)
        if not rec:
            return aiohttp.web.json_response({"ok": False, "error": "API key not found"}, status=404)
        if "name" in body and str(body["name"]).strip():
            rec["name"] = str(body["name"]).strip()[:60]
        if "launch_limit" in body and body["launch_limit"] is not None:
            try:
                rec["launch_limit"] = max(0, int(body["launch_limit"]))
            except Exception:
                return aiohttp.web.json_response({"ok": False, "error": "Invalid launch_limit"}, status=400)
        if "active" in body:
            rec["active"] = bool(body["active"])
        if body.get("reset_used"):
            rec["launches_used"] = 0
        keys[key_id] = rec
        _save_api_keys(keys)
    return aiohttp.web.json_response({"ok": True, "key": rec})


async def api_keys_delete(request):
    try:
        body = await request.json()
    except Exception:
        return aiohttp.web.json_response({"ok": False, "error": "JSON body required"}, status=400)
    key_id = str(body.get("id") or "").strip()
    if not key_id:
        return aiohttp.web.json_response({"ok": False, "error": "Key id required"}, status=400)
    async with bot_state._api_key_lock:
        keys = _load_api_keys()
        if key_id not in keys:
            return aiohttp.web.json_response({"ok": False, "error": "API key not found"}, status=404)
        keys.pop(key_id, None)
        _save_api_keys(keys)
    return aiohttp.web.json_response({"ok": True, "deleted": key_id})


# ==================== VERSIONED API & DOCUMENTATION ====================
API_V1_ROUTES = [
    ("POST", "/cluster/launch", api_v1_cluster_launch, "1-API auto-distributor: routes guild launch to whichever cluster server has free slots (or queues globally)"),
    ("GET", "/cluster/status", api_v1_cluster_status, "Read aggregated running/free slots, node health, and global queue across all cluster servers"),
    ("POST", "/cluster/stop", api_v1_cluster_stop, "Stop a guild across whichever cluster server is running it (or remove from global queue)"),
    ("POST", "/launch", api_v1_launch, "Launch a guild on this server (or queue if slots full); optional bio_prefix, guest_prefix, timer_minutes"),
    ("GET", "/info", api_v1_info, "Read teams, slot counts, API key usage, and runtime info"),
    ("POST", "/stop", api_v1_stop, "Stop a running guild or squad on this server"),
]


async def api_v1_docs(request):
    route_docs = []
    for method, path, _handler, summary in API_V1_ROUTES:
        item = {
            "method": method,
            "path": f"/api/v1{path}",
            "summary": summary,
            "request": None,
            "response": {"ok": True},
        }
        if path in ("/launch", "/cluster/launch"):
            item["request"] = {
                "guild_id": "3057503429",
                "count": 4,
                "region": "IND",
                "bio_prefix": "MY CUSTOM BIO",
                "guest_prefix": "MYBOT",
                "timer_minutes": 30,
            }
            item["notes"] = (
                "Optional fields bio_prefix (or bio), guest_prefix (or guest_username), "
                "and timer_minutes override the saved defaults. "
                + ("Automatically picks the connected server with free capacity." if path == "/cluster/launch" else "Runs on this server.")
            )
            item["response"] = {
                "ok": True,
                "status": "launching",
                "message": "Launching 4 bots for guild 3057503429",
                "guild_id": "3057503429",
                "queued": False,
                "routed_to": {"node_id": "node_1a2b", "node_name": "Server 2"} if path == "/cluster/launch" else None,
            }
        elif path in ("/stop", "/cluster/stop"):
            item["request"] = {"guild_id": "3057503429"}
        elif path == "/cluster/status":
            item["response"] = {"ok": True, "online_nodes": 3, "total_max_guilds": 9, "total_running_guilds": 4, "total_free_slots": 5}
        elif path == "/info":
            item["response"] = {
                "ok": True,
                "running_guilds": 1,
                "max_concurrent_guilds": 3,
                "queued": 0,
                "api_key": {"name": "Client 1", "launch_limit": 10, "launches_used": 1, "launches_remaining": 9},
            }
        route_docs.append(item)
    return aiohttp.web.json_response({
        "name": "XIRUS MODZ Glory API",
        "version": "1",
        "base_url": "/api/v1",
        "authentication": "X-API-Key header, Authorization: Bearer <key>, or api_key param",
        "routes": route_docs,
    })


async def serve_api_docs(request):
    path = os.path.join(TEMPLATES_DIR, "api-docs.html")
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return aiohttp.web.Response(text=f.read(), content_type="text/html")
    return aiohttp.web.Response(
        text="<h1>API Docs</h1><p>api-docs.html not found</p>",
        content_type="text/html",
        status=404,
    )


async def api_success_logs(request):
    history = [{**entry, "kind": "request"} for entry in bot_state.launch_requests[-500:]]
    requests = [{**entry, "kind": "request"} for entry in bot_state.request_logs[-400:]]
    guilds = {str(row.get("guild_id")) for row in history if row.get("guild_id")}
    return aiohttp.web.json_response({
        "ok": True,
        "history": history,
        "success": history,
        "requests": requests,
        "total": len(history),
        "unique_guilds": len(guilds),
        "web_launches": sum(row.get("source") == "web" for row in history),
        "api_launches": sum(row.get("source") == "api" for row in history),
    })


# ==================== BIO PREFIX API ====================
async def api_bio_prefix_get(request):
    s = load_bio_settings()
    return aiohttp.web.json_response({
        "ok": True,
        "prefix": s["prefix"],
        "guest_prefix": s["guest_prefix"],
        "timer_minutes": s["timer_minutes"],
    })


async def api_bio_prefix_set(request):
    try:
        body = await request.json()
    except Exception:
        return aiohttp.web.json_response({"ok": False, "error": "JSON body required"}, status=400)
    prefix = str(body.get("prefix", "")).strip()
    if len(prefix) > 100:
        return aiohttp.web.json_response({"ok": False, "error": "Bio prefix too long (max 100 chars)"}, status=400)
    guest_prefix = body.get("guest_prefix")
    raw_tm = body.get("timer_minutes")
    timer_minutes = None
    if raw_tm is not None and str(raw_tm).strip() != "":
        timer_minutes = max(0, int(raw_tm))
    elif "timer_minutes" in body:
        timer_minutes = 0
    save_bio_settings(prefix, guest_prefix=guest_prefix, timer_minutes=timer_minutes)
    saved = load_bio_settings()
    return aiohttp.web.json_response({
        "ok": True,
        "prefix": saved["prefix"],
        "guest_prefix": saved["guest_prefix"],
        "timer_minutes": saved["timer_minutes"],
        "message": "Bio & Timer settings saved.",
    })


async def api_guild_concurrent_get(request):
    """Get max concurrent guilds setting."""
    return aiohttp.web.json_response({
        "ok": True,
        "max_concurrent_guilds": bot_state.max_concurrent_guilds,
        "running_guilds": count_running_guilds(),
        "queued": len(bot_state.guild_queue),
    })


async def api_guild_concurrent_set(request):
    """Set max concurrent guilds."""
    try:
        body = await request.json()
    except Exception:
        return aiohttp.web.json_response({"ok": False, "error": "JSON body required"}, status=400)
    try:
        val = int(body.get("max_concurrent_guilds", 0))
    except Exception:
        return aiohttp.web.json_response({"ok": False, "error": "Invalid number"}, status=400)
    if val < 1:
        return aiohttp.web.json_response({"ok": False, "error": "min 1"}, status=400)
    bot_state.max_concurrent_guilds = val
    save_max_concurrent_guilds(val)
    await process_guild_queue()
    return aiohttp.web.json_response({
        "ok": True,
        "max_concurrent_guilds": bot_state.max_concurrent_guilds,
        "running_guilds": count_running_guilds(),
        "queued": len(bot_state.guild_queue),
        "message": f"Max concurrent guilds set to {val}",
    })


async def api_guild_queue(request):
    """Get current guild queue."""
    return aiohttp.web.json_response({
        "ok": True,
        "queue": bot_state.guild_queue,
        "queue_length": len(bot_state.guild_queue),
        "max_concurrent_guilds": bot_state.max_concurrent_guilds,
        "running_guilds": count_running_guilds(),
    })


async def api_guild_queue_remove(request):
    """Remove an entry from the guild queue."""
    try:
        body = await request.json()
    except Exception:
        return aiohttp.web.json_response({"ok": False, "error": "JSON body required"}, status=400)
    qid = str(body.get("id") or "").strip()
    idx = body.get("index")
    removed = None
    async with bot_state._queue_lock:
        if qid:
            for i, item in enumerate(bot_state.guild_queue):
                if str(item.get("id") or "") == qid:
                    removed = bot_state.guild_queue.pop(i)
                    break
        elif idx is not None:
            i = int(idx)
            if 0 <= i < len(bot_state.guild_queue):
                removed = bot_state.guild_queue.pop(i)
        if removed:
            save_guild_queue(bot_state.guild_queue)
    if not removed:
        return aiohttp.web.json_response({"ok": False, "error": "Queue item not found"}, status=404)
    return aiohttp.web.json_response({
        "ok": True,
        "removed": removed,
        "queue": bot_state.guild_queue,
        "queue_length": len(bot_state.guild_queue),
    })


async def api_guild_timers(request):
    """Get all group timers (running + completed)."""
    return aiohttp.web.json_response({
        "ok": True,
        "timers": bot_state.group_timers,
    })


async def _stop_guild_or_group_internal(group_id: str, clan_id: str) -> dict:
    target_gids = []
    if group_id:
        target_gids.append(group_id)
    else:
        for t in load_all_team_files():
            if str(t.get("clan_id") or "") == clan_id:
                gid = str(t.get("group_id") or clan_id or "")
                if gid:
                    target_gids.append(gid)

    stopped_groups = []
    now = time.time()
    for gid in target_gids:
        cancel_group_timer_task(gid)
        result = await stop_group_workers(gid)
        if result:
            _, res_clan_id = result
            t_entry = bot_state.group_timers.get(gid) or {
                "group_id": gid,
                "clan_id": res_clan_id,
                "region": "",
                "count": 0,
                "started_at": now,
                "duration_minutes": 0,
            }
            t_entry["status"] = "completed"
            t_entry["stopped_at"] = now
            bot_state.group_timers[gid] = t_entry
            stopped_groups.append(gid)

    if stopped_groups:
        save_group_timers(bot_state.group_timers)
        await process_guild_queue()
        return {
            "ok": True,
            "group_id": stopped_groups[0],
            "stopped_groups": stopped_groups,
            "clan_id": clan_id or bot_state.group_timers[stopped_groups[0]].get("clan_id", ""),
            "running_guilds": count_running_guilds(),
            "queued": len(bot_state.guild_queue),
        }
    return {"ok": False, "error": "Group or guild not found", "group_id": group_id, "clan_id": clan_id}


async def api_guild_stop(request):
    """Manually stop a squad (group_id) or entire guild (clan_id) and mark completed."""
    try:
        body = await request.json()
    except Exception:
        return aiohttp.web.json_response({"ok": False, "error": "JSON body required"}, status=400)
    group_id = str(body.get("group_id") or "").strip()
    clan_id = str(body.get("clan_id") or body.get("guild_id") or "").strip()
    if not group_id and not clan_id:
        return aiohttp.web.json_response({"ok": False, "error": "group_id or clan_id required"}, status=400)
    return aiohttp.web.json_response(await _stop_guild_or_group_internal(group_id, clan_id))


_WEB_SESSION_COOKIE = "hg_web_session"
_WEB_SESSION_TTL = 7 * 86400
_RUNTIME_SESSION_SECRET: str = ""


def _load_web_auth_cfg() -> dict:
    try:
        if os.path.exists(WEB_AUTH_FILE):
            with open(WEB_AUTH_FILE, "r", encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d, dict):
                return d
    except Exception:
        pass
    return {}


def _save_web_auth_cfg(cfg: dict) -> None:
    try:
        tmp = WEB_AUTH_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
        os.replace(tmp, WEB_AUTH_FILE)
    except Exception:
        pass


def _get_web_session_secret() -> str:
    global _RUNTIME_SESSION_SECRET
    env_sec = str(os.environ.get("WEB_SESSION_SECRET") or "").strip()
    if env_sec:
        return env_sec
    cfg = _load_web_auth_cfg()
    sec = str(cfg.get("session_secret") or "").strip()
    if sec:
        return sec
    if not _RUNTIME_SESSION_SECRET:
        _RUNTIME_SESSION_SECRET = secrets.token_hex(32)
        cfg["session_secret"] = _RUNTIME_SESSION_SECRET
        _save_web_auth_cfg(cfg)
    return _RUNTIME_SESSION_SECRET


def _web_password_is_configured() -> bool:
    if str(os.environ.get("WEB_PASSWORD") or os.environ.get("ADMIN_PASSWORD") or "").strip():
        return True
    cfg = _load_web_auth_cfg()
    return bool(cfg.get("password_hash") and cfg.get("salt"))


def _verify_web_password(candidate: str) -> bool:
    pw = str(candidate or "")
    if not pw:
        return False
    env_pw = str(os.environ.get("WEB_PASSWORD") or os.environ.get("ADMIN_PASSWORD") or "")
    if env_pw:
        return hmac.compare_digest(pw.encode("utf-8"), env_pw.encode("utf-8"))
    cfg = _load_web_auth_cfg()
    salt = str(cfg.get("salt") or "")
    expected_hex = str(cfg.get("password_hash") or "")
    if not salt or not expected_hex:
        return False
    dk = hashlib.pbkdf2_hmac("sha256", pw.encode("utf-8"), salt.encode("utf-8"), 120000).hex()
    return hmac.compare_digest(dk, expected_hex)


def _issue_web_session_token() -> str:
    exp = int(time.time()) + _WEB_SESSION_TTL
    nonce = secrets.token_hex(8)
    payload = f"{exp}.{nonce}"
    sig = hmac.new(_get_web_session_secret().encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{payload}.{sig}"


def _is_web_authenticated(request) -> bool:
    tok = request.cookies.get(_WEB_SESSION_COOKIE, "")
    if not tok or tok.count(".") != 2:
        return False
    exp_s, nonce, sig = tok.split(".", 2)
    try:
        exp_i = int(exp_s)
    except Exception:
        return False
    if exp_i < int(time.time()):
        return False
    payload = f"{exp_s}.{nonce}"
    expected = hmac.new(_get_web_session_secret().encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return hmac.compare_digest(sig, expected)


def _render_login_html(configured: bool) -> str:
    warn_html = "" if configured else '<div class="msg err" style="display:block">No web password configured yet. Set the <code>WEB_PASSWORD</code> environment variable (e.g. Railway Variables) to unlock access.</div>'
    return f"""<!doctype html>
<html lang="en" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>XIRUS MODZ</title>
<style>
  *{{box-sizing:border-box}}
  body{{margin:0;min-height:100vh;display:grid;place-items:center;padding:20px;background:#0d0f14;color:#f1f5f9;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif}}
  .box{{width:100%;max-width:380px;padding:28px;border-radius:16px;background:#151922;border:1px solid #262c3a;box-shadow:0 18px 50px rgba(0,0,0,.45)}}
  .top{{display:flex;align-items:center;gap:12px;margin-bottom:20px}}
  .ic{{width:42px;height:42px;border-radius:12px;background:#1e2636;border:1px solid #303a4f;display:grid;place-items:center;font-weight:700;color:#60a5fa;font-size:18px}}
  h1{{margin:0;font-size:18px;font-weight:700}}
  p{{margin:3px 0 0;font-size:12.5px;color:#94a3b8}}
  label{{display:block;font-size:12px;font-weight:600;color:#cbd5e1;margin-bottom:6px}}
  .inp-wrap{{position:relative;margin-bottom:14px}}
  input{{width:100%;height:42px;padding:0 42px 0 12px;border-radius:10px;border:1px solid #2d3648;background:#0d1017;color:#f8fafc;font-size:14px;outline:none}}
  input:focus{{border-color:#60a5fa}}
  .eye{{position:absolute;right:8px;top:50%;transform:translateY(-50%);background:none;border:0;color:#94a3b8;cursor:pointer;font-size:12px;padding:4px 6px}}
  button.sub{{width:100%;height:42px;border:0;border-radius:10px;background:#2563eb;color:#fff;font-weight:600;font-size:14px;cursor:pointer}}
  button.sub:disabled{{opacity:.6;cursor:wait}}
  .msg{{display:none;margin-top:12px;padding:9px 11px;border-radius:9px;font-size:12.5px}}
  .msg.err{{background:rgba(239,68,68,.14);border:1px solid rgba(239,68,68,.4);color:#fca5a5}}
  code{{background:#0d1017;padding:1px 5px;border-radius:4px}}
</style>
</head>
<body>
  <form class="box" id="login-form">
    <div class="top">
      <div class="ic">HG</div>
      <div><h1>XIRUS MODZ</h1><p>XIRUS MODZ Control Center</p></div>
    </div>
    <label for="pw">Web Password</label>
    <div class="inp-wrap">
      <input id="pw" type="password" autocomplete="current-password" placeholder="Enter access password" required autofocus>
      <button type="button" class="eye" onclick="var i=document.getElementById('pw');i.type=i.type==='password'?'text':'password';this.textContent=i.type==='password'?'Show':'Hide'">Show</button>
    </div>
    <button class="sub" type="submit" id="sbtn">Unlock Dashboard</button>
    <div class="msg err" id="err"></div>
    {warn_html}
  </form>
<script>
document.getElementById('login-form').addEventListener('submit', async function(e){{
  e.preventDefault();
  var btn = document.getElementById('sbtn'), err = document.getElementById('err'), pw = document.getElementById('pw').value;
  err.style.display = 'none';
  btn.disabled = true;
  try {{
    var r = await fetch('/api/auth/login', {{method:'POST', headers:{{'Content-Type':'application/json'}}, body:JSON.stringify({{password:pw}})}});
    var d = await r.json();
    if(d.ok){{ window.location.replace('/dashboard'); return; }}
    err.textContent = d.error || 'Invalid password';
    err.style.display = 'block';
  }} catch(_) {{
    err.textContent = 'Network error';
    err.style.display = 'block';
  }} finally {{ btn.disabled = false; }}
}});
</script>
</body>
</html>"""


async def serve_auth_login(request):
    if _is_web_authenticated(request):
        raise aiohttp.web.HTTPFound("/dashboard")
    return aiohttp.web.Response(text=_render_login_html(_web_password_is_configured()), content_type="text/html")


async def api_auth_login(request):
    try:
        body = await request.json()
    except Exception:
        return aiohttp.web.json_response({"ok": False, "error": "JSON body required"}, status=400)
    if not _web_password_is_configured():
        return aiohttp.web.json_response({"ok": False, "error": "WEB_PASSWORD environment variable is not configured"}, status=503)
    pw = str((body or {}).get("password") or "")
    if not _verify_web_password(pw):
        await asyncio.sleep(0.35)
        return aiohttp.web.json_response({"ok": False, "error": "Incorrect password"}, status=401)
    resp = aiohttp.web.json_response({"ok": True})
    resp.set_cookie(
        _WEB_SESSION_COOKIE,
        _issue_web_session_token(),
        max_age=_WEB_SESSION_TTL,
        httponly=True,
        samesite="Lax",
        path="/",
    )
    return resp


async def api_auth_logout(request):
    resp = aiohttp.web.json_response({"ok": True})
    resp.del_cookie(_WEB_SESSION_COOKIE, path="/")
    return resp


@aiohttp.web.middleware
async def web_auth_middleware(request, handler):
    p = request.path
    if (
        p in ("/login", "/api/auth/login", "/api/auth/logout", "/api/ping", "/api/v1/docs")
        or p.startswith("/assets/")
        or p.startswith("/api/v1/")
    ):
        return await handler(request)
    if _is_web_authenticated(request):
        return await handler(request)
    if p.startswith("/api/"):
        return aiohttp.web.json_response({"ok": False, "error": "Authentication required", "auth_required": True}, status=401)
    raise aiohttp.web.HTTPFound("/login")


@aiohttp.web.middleware
async def api_request_middleware(request, handler):
    started = time.perf_counter()
    response = await handler(request)
    if request.path.startswith("/api/") and request.path != "/api/logs/success":
        source = "api" if request.path.startswith("/api/v1/") else "web"
        bot_state.record_request(
            request.method,
            request.path,
            source,
            response.status,
            int((time.perf_counter() - started) * 1000),
        )
    return response


# ==================== WEB APPLICATION INITIALIZATION ====================
def create_web_app() -> aiohttp.web.Application:
    # No login/password middleware — direct access to XIRUS MODZ index.html
    app = aiohttp.web.Application(middlewares=[api_request_middleware])

    # Route mappings (direct index.html, zero login/password)
    app.router.add_get("/", serve_index)
    app.router.add_get("/login", serve_index)
    app.router.add_get("/dashboard", serve_index)
    app.router.add_get("/index", serve_index)
    app.router.add_get("/api-docs", serve_api_docs)
    app.router.add_get("/api-docs/", serve_api_docs)
    app.router.add_post("/api/launch", api_launch)

    # Static assets
    if os.path.exists(ASSETS_DIR):
        app.router.add_static("/assets/", ASSETS_DIR, name="assets")

    # REST APIs
    app.router.add_get("/api/ping", api_ping)
    app.router.add_get("/api/stats", api_stats)
    app.router.add_get("/api/state", api_state)
    app.router.add_get("/api/progress", api_progress)
    app.router.add_get("/api/logs/success", api_success_logs)
    app.router.add_post("/api/logs/clear", api_logs_clear)

    # Bio prefix APIs
    app.router.add_get("/api/bio/prefix", api_bio_prefix_get)
    app.router.add_post("/api/bio/prefix", api_bio_prefix_set)

    # Guild timer APIs
    app.router.add_get("/api/guild/timers", api_guild_timers)
    app.router.add_post("/api/guild/stop", api_guild_stop)

    # Guild concurrent limit & queue APIs
    app.router.add_get("/api/guild/concurrent", api_guild_concurrent_get)
    app.router.add_post("/api/guild/concurrent", api_guild_concurrent_set)
    app.router.add_get("/api/guild/queue", api_guild_queue)
    app.router.add_post("/api/guild/queue/remove", api_guild_queue_remove)

    # Account and Squad APIs
    app.router.add_post("/api/create_team", api_create_team)
    app.router.add_post("/api/account/add", api_account_add)
    app.router.add_post("/api/account/delete", api_account_delete)
    app.router.add_post("/api/account/refresh", api_account_refresh)
    app.router.add_post("/api/account/pause", api_account_pause)
    app.router.add_post("/api/account/pause_all", api_account_pause_all)
    app.router.add_post("/api/account/restart", api_account_restart)
    app.router.add_get("/api/teams", api_teams)
    app.router.add_post("/api/team/action", api_team_action)
    app.router.add_post("/api/team/delete", api_team_delete)
    app.router.add_get("/api/clan/info", api_clan_info)
    app.router.add_get("/api/clan/members", api_clan_members)
    app.router.add_post("/api/clan/reset_baseline", api_clan_reset_baseline)

    # User & Auth APIs

    # Web launch & API Key Management APIs
    app.router.add_post("/api/web/launch", api_web_launch)
    app.router.add_get("/api/keys", api_keys_list)
    app.router.add_post("/api/keys/create", api_keys_create)
    app.router.add_post("/api/keys/update", api_keys_update)
    app.router.add_post("/api/keys/delete", api_keys_delete)

    # Cluster Nodes & Global Queue Dashboard APIs
    app.router.add_get("/api/cluster/nodes", api_cluster_nodes_list)
    app.router.add_post("/api/cluster/nodes/add", api_cluster_nodes_add)
    app.router.add_post("/api/cluster/nodes/update", api_cluster_nodes_update)
    app.router.add_post("/api/cluster/nodes/delete", api_cluster_nodes_delete)
    app.router.add_post("/api/cluster/launch", api_cluster_web_launch)
    app.router.add_post("/api/cluster/stop", api_cluster_web_stop)
    app.router.add_post("/api/cluster/queue/remove", api_cluster_queue_remove)
    app.router.add_post("/api/v1/cluster/peers/sync", api_v1_cluster_peers_sync)

    app.router.add_get("/api/v1/docs", api_v1_docs)
    for method, path, handler, _summary in API_V1_ROUTES:
        route_path = f"/api/v1{path}"
        if method == "GET":
            app.router.add_get(route_path, handler)
        elif method == "POST":
            app.router.add_post(route_path, handler)

    return app


async def main():
    print_colored("========================================================", Colors.MAGENTA)
    print_colored("        X I R U S   M O D Z   B R   R A N K   G L O R Y ", Colors.MAGENTA)
    print_colored("        Modern Web System - Free Fire Automation        ", Colors.CYAN)
    print_colored("========================================================", Colors.MAGENTA)

    br_engine.MAX_CONCURRENT_MATCHES = MAX_CONCURRENT_PER_MEMBER
    br_engine.MAX_TOTAL_MATCHES = MAX_CONCURRENT_MATCHES
    br_engine.MATCH_IDLE_TIMEOUT = UDP_BLIP_IDLE_TIMEOUT

    loop = asyncio.get_running_loop()

    def _on_pool_worker_exit():
        if bot_state.guild_queue and not bot_state.creating:
            try:
                loop.create_task(process_guild_queue())
            except Exception:
                pass

    disable_pool = str(os.environ.get("DISABLE_SQUAD_POOL", "0")).strip().lower() in ("1", "true", "yes")
    if not disable_pool:
        try:
            ready_workers = squad_pool.start(
                loop,
                bot_state,
                {
                    "max_concurrent_matches": br_engine.MAX_CONCURRENT_MATCHES,
                    "max_total_matches": br_engine.MAX_TOTAL_MATCHES,
                    "match_idle_timeout": br_engine.MATCH_IDLE_TIMEOUT,
                    "match_search_timeout": br_engine.MATCH_SEARCH_TIMEOUT,
                    "token_cache_ttl": br_engine.TOKEN_CACHE_TTL,
                },
                on_worker_exit_cb=_on_pool_worker_exit,
            )
            bot_state.log(
                f"[XIRUS MODZ] Multi-core worker pool online: {ready_workers}/{squad_pool.num_workers} processes ready (max glory)",
                "success",
            )
        except Exception as pool_exc:
            squad_pool._started = False
            bot_state.log(
                f"[XIRUS MODZ] Multi-core pool fallback ({pool_exc}) -> running full-speed direct asyncio engine",
                "warning",
            )
    else:
        squad_pool._started = False
        bot_state.log(
            "[XIRUS MODZ] Direct asyncio engine active (DISABLE_SQUAD_POOL=1)",
            "info",
        )

    app = create_web_app()
    runner = aiohttp.web.AppRunner(app)
    await runner.setup()
    site = aiohttp.web.TCPSite(runner, WEB_HOST, WEB_PORT)
    await site.start()

    # Schedule exact one-shot timers for any persisted running timers (zero polling)
    for gid in list(bot_state.group_timers.keys()):
        schedule_group_timer(gid)

    print_success(f"XIRUS MODZ BR Rank Glory Web Server Online -> http://localhost:{WEB_PORT}")
    print_info(f"XIRUS MODZ Panel : http://localhost:{WEB_PORT}/")

    # Autoload active squad files
    existing_teams = load_all_team_files()
    if existing_teams:
        print_info(f"Auto-loading {len(existing_teams)} active squad teams from {TEAMS_DIR}...")
        for team in existing_teams:
            gid = str(team.get("group_id", "default"))
            reg = str(team.get("region", "BD"))
            clan = str(team.get("clan_id", ""))
            is_completed_group = (bot_state.group_timers.get(gid, {}).get("status") == "completed")
            pool_accs = []
            pool_cached = []
            for a in team.get("accounts", []):
                uid = str(a.get("uid"))
                pwd = str(a.get("password"))
                if uid and pwd:
                    ak_val = a.get("aes_ak")
                    if isinstance(ak_val, str) and ak_val:
                        try: ak_val = bytes.fromhex(ak_val)
                        except Exception: ak_val = AES_KEY
                    elif not isinstance(ak_val, (bytes, bytearray)):
                        ak_val = AES_KEY

                    iv_val = a.get("iv_i")
                    if isinstance(iv_val, str) and iv_val:
                        try: iv_val = bytes.fromhex(iv_val)
                        except Exception: iv_val = AES_IV
                    elif not isinstance(iv_val, (bytes, bytearray)):
                        iv_val = AES_IV

                    st_val = int(a.get("server_time") or time.time())
                    tok_val = a.get("jwt_token") or a.get("token")

                    cached_entry = {
                        "uid": uid,
                        "password": pwd,
                        "account_id": str(a.get("account_id") or uid),
                        "nickname": str(a.get("nickname") or f"XIRUS_{uid[-4:]}"),
                        "region": reg,
                        "level": int(a.get("level", 2) or 2),
                        "exp": int(a.get("exp", 48) or 48),
                        "likes": 0,
                        "token": tok_val,
                        "server_url": _normalize_server_url(a.get("server_url"), reg),
                        "functional_addrs": a.get("functional_addrs") or ("" if reg.upper() == "IND" else "202.81.106.94:39698"),
                        "informational_addrs": a.get("informational_addrs") or ("" if reg.upper() == "IND" else "202.81.106.13:39800"),
                        "access_token": a.get("access_token"),
                        "auth_type": "guest",
                        "auth_uid": uid,
                        "auth_password": pwd,
                        "release_version": "OB56",
                        "client_version": "1.135.2",
                        "aes_ak": ak_val,
                        "iv_i": iv_val,
                        "server_time": st_val,
                    }
                    _is_team_tok_fresh = (time.time() - float(team.get("created_at") or 0)) < br_engine.TOKEN_CACHE_TTL
                    _existing_c = br_engine.cache_get(uid) or cache_get(uid)
                    if not cached_entry.get("access_token") and isinstance(_existing_c, dict) and _existing_c.get("access_token"):
                        cached_entry["access_token"] = _existing_c["access_token"]
                    if tok_val and cached_entry.get("access_token") and _is_team_tok_fresh:
                        cache_set(uid, cached_entry)
                        br_engine.cache_set(uid, cached_entry)
                        pool_cached.append(cached_entry)
                    bot_state.register_account(
                        uid=str(cached_entry["account_id"]),
                        nickname=cached_entry["nickname"],
                        region=reg,
                        level=cached_entry["level"],
                        exp=cached_entry["exp"],
                        likes=0,
                        token=tok_val,
                        auth_uid=uid,
                        group_id=gid,
                        clan_id=clan,
                    )
                    if is_completed_group:
                        bot_state.update_status(str(cached_entry["account_id"]), "OFFLINE", 0)
                    else:
                        bot_state.update_status(str(cached_entry["account_id"]), "CONNECTING", 0)
                        pool_accs.append({
                            "uid": uid,
                            "account_id": str(cached_entry["account_id"]),
                            "password": pwd,
                            "nickname": cached_entry["nickname"],
                            "level": cached_entry["level"],
                            "exp": cached_entry["exp"],
                            "token": tok_val,
                        })
            if pool_accs and not is_completed_group:
                for pa in pool_accs:
                    _clear_uids_stopped((pa["uid"], pa["account_id"]))
                if squad_pool._started:
                    wid = squad_pool.start_squad(gid, clan, reg, pool_accs, pool_cached)
                    print_success(f"Autoloaded squad #{gid} ({len(pool_accs)} bots) -> Core worker #{wid} | Clan: {clan}")
                else:
                    for pa in pool_accs:
                        _spawn_single_direct_worker(pa["uid"], pa["password"], reg, clan, gid)
                    print_success(f"Autoloaded squad #{gid} ({len(pool_accs)} bots) -> Direct asyncio | Clan: {clan}")

    if bot_state.guild_queue:
        await process_guild_queue()
    if cluster_router.load_queue():
        cluster_router.ensure_watcher()

    async def _periodic_glory_sync_loop():
        while True:
            await asyncio.sleep(15.0)
            try:
                seen_clans = set()
                for t in load_all_team_files():
                    cid = str(t.get("clan_id") or "").strip()
                    reg = str(t.get("region") or "IND").upper()
                    if cid and cid.isdigit() and (cid, reg) not in seen_clans:
                        seen_clans.add((cid, reg))
                        await fetch_clan_info_live(cid, region=reg, force=True)
            except asyncio.CancelledError:
                break
            except Exception:
                pass

    async def _squad_health_watchdog_loop():
        """
        Rock-solid 1-second squad health monitor:
        - NEVER cancels live worker tasks (so 50+ active UDP matches stay 100% alive across 2s internet drops & reconnects!)
        - NEVER resets match count to #1
        - NEVER spawns duplicate workers for the same UID
        - If a squad is NOT full (4/4) for 20 seconds continuously -> invalidates cache & triggers clean auto-relogin (relogin=True) + closes stalled TCP sockets only, keeping all live UDP matches untouched!
        """
        while True:
            await asyncio.sleep(1.0)
            try:
                now_w = time.time()
                teams_now = load_all_team_files()
                active_gids = set()

                for t in teams_now:
                    gid = str(t.get("group_id") or t.get("clan_id") or "default")
                    cid = str(t.get("clan_id") or "")
                    reg = str(t.get("region") or "IND").upper()
                    active_gids.add(gid)

                    tmr = bot_state.group_timers.get(gid)
                    if tmr and tmr.get("status") == "completed":
                        _SQUAD_LAST_FULL_AT.pop(gid, None)
                        continue

                    accs = t.get("accounts") or []
                    if not accs:
                        continue

                    if all(bot_state.is_paused(str(a.get("uid") or a.get("account_id") or "")) for a in accs):
                        _SQUAD_LAST_FULL_AT[gid] = now_w
                        continue

                    # 1) Revive ONLY genuinely dead/finished worker tasks (never cancelling a running task!)
                    for a in accs:
                        u = str(a.get("uid") or "").strip()
                        aid = str(a.get("account_id") or u).strip()
                        pwd = str(a.get("password") or "").strip()
                        if not u or not pwd:
                            continue
                        if u in _INTENTIONALLY_STOPPED_UIDS or u in _BANNED_UIDS or bot_state.is_paused(u):
                            continue

                        if not squad_pool._started:
                            wt = bot_state.account_workers.get(u)
                            if (wt is None or wt.done()) and (now_w - _BOT_REVIVE_COOLDOWN.get(u, 0.0)) >= 5.0:
                                _BOT_REVIVE_COOLDOWN[u] = now_w
                                bot_state.log(
                                    f"[XIRUS MODZ] Watchdog reviving dead bot {u} (Team #{gid})...",
                                    "warning",
                                )
                                _clear_uids_stopped((u, aid))
                                bot_state.update_status(aid or u, "CONNECTING", None)
                                _spawn_single_direct_worker(u, pwd, reg, cid, gid)
                        else:
                            live = bot_state.get_account(u) or bot_state.get_account(aid)
                            st = str(live.get("status") or "").upper()
                            upd = float(live.get("updated_at") or 0)
                            if st == "OFFLINE" and (now_w - upd) >= 8.0 and (now_w - _BOT_REVIVE_COOLDOWN.get(u, 0.0)) >= 12.0:
                                _BOT_REVIVE_COOLDOWN[u] = now_w
                                bot_state.log(
                                    f"[XIRUS MODZ] Watchdog reviving offline pool bot {u} (Team #{gid})...",
                                    "warning",
                                )
                                _clear_uids_stopped((u, aid))
                                squad_pool.restart_uid(u, pwd, reg, cid, gid, [u, aid])
                                bot_state.update_status(aid or u, "CONNECTING", None)

                    # 2) Track whether squad is full (4/4 online OR 4/4 in team OR actively finding matches)
                    if len(accs) >= 2:
                        need_n = len(accs)
                        cur_matches_sum = sum(
                            int(_BOT_TOTAL_STARTED.get(str(a.get("account_id") or a.get("uid") or ""), 0))
                            + int((bot_state.get_account(str(a.get("uid") or "")) or {}).get("active_matches", 0) or 0)
                            for a in accs
                        )
                        prev_m_sum = _SQUAD_LAST_MATCH_TOTAL.get(gid, -1)
                        match_progressed = (prev_m_sum >= 0 and cur_matches_sum > prev_m_sum)
                        _SQUAD_LAST_MATCH_TOTAL[gid] = cur_matches_sum

                        # Check if squad is full right now
                        is_full_now = False
                        ts = None
                        if not squad_pool._started:
                            ts = getattr(br_engine, "_team_states", {}).get(gid)
                            if isinstance(ts, dict):
                                peers_n = len(ts.get("peers") or {})
                                conf_n = len(ts.get("confirmed_members") or set())
                                if peers_n >= need_n or conf_n >= need_n or match_progressed:
                                    is_full_now = True
                        else:
                            online_cnt = 0
                            for a in accs:
                                u = str(a.get("uid") or "").strip()
                                aid = str(a.get("account_id") or u).strip()
                                live = bot_state.get_account(u) or bot_state.get_account(aid)
                                st = str(live.get("status") or "").upper()
                                if st in ("ONLINE", "IN_MATCH", "SEARCHING", "IN_TEAM", "JOINING"):
                                    online_cnt += 1
                            if online_cnt >= need_n or match_progressed:
                                is_full_now = True

                        # If squad is holding at max 250 concurrent matches, treat as healthy
                        holding_at_cap = False
                        if br_engine.MAX_CONCURRENT_MATCHES > 0:
                            for a in accs:
                                u = str(a.get("uid") or "").strip()
                                aid = str(a.get("account_id") or u).strip()
                                live = bot_state.get_account(u) or bot_state.get_account(aid)
                                if int(live.get("active_matches", 0) or 0) >= br_engine.MAX_CONCURRENT_MATCHES:
                                    holding_at_cap = True
                                    break

                        if is_full_now or holding_at_cap or (gid not in _SQUAD_LAST_FULL_AT):
                            _SQUAD_LAST_FULL_AT[gid] = now_w
                            continue

                        # Team has NOT been full for TEAM_NOT_FULL_RELOGIN_SEC (20s) -> clean auto-relogin WITHOUT killing live UDP matches!
                        not_full_elapsed = now_w - _SQUAD_LAST_FULL_AT[gid]
                        since_last_relogin = now_w - _SQUAD_LAST_RELOGIN_AT.get(gid, 0.0)
                        if not_full_elapsed >= TEAM_NOT_FULL_RELOGIN_SEC and since_last_relogin >= TEAM_NOT_FULL_RELOGIN_SEC:
                            _SQUAD_LAST_FULL_AT[gid] = now_w
                            _SQUAD_LAST_RELOGIN_AT[gid] = now_w
                            if not squad_pool._started:
                                peers_n = len((ts or {}).get("peers") or {}) if isinstance(ts, dict) else 0
                                bot_state.log(
                                    f"[XIRUS MODZ] Team #{gid} not full ({peers_n}/{need_n}) for {int(TEAM_NOT_FULL_RELOGIN_SEC)}s -> auto relogin (keeping all live UDP matches!)...",
                                    "warning",
                                )
                                # Invalidate token cache for all bots in this squad so they do a fresh MajorLogin
                                for a in accs:
                                    u = str(a.get("uid") or "").strip()
                                    aid = str(a.get("account_id") or u).strip()
                                    for ck in (u, aid):
                                        if ck:
                                            cache_invalidate(ck)
                                            try:
                                                br_engine.cache_invalidate(ck)
                                            except Exception:
                                                pass
                                # Trigger clean relogin via epoch bump (breaks TCP loop via 'Cache expired', NEVER cancels live UDP matches!)
                                if isinstance(ts, dict):
                                    try:
                                        await br_engine._trigger_squad_restart(
                                            ts,
                                            f"Team not full ({peers_n}/{need_n}) for {int(TEAM_NOT_FULL_RELOGIN_SEC)}s -> auto relogin",
                                            relogin=True,
                                        )
                                    except Exception:
                                        pass
                                    # Gently close any stalled TCP writers so half-open sockets after an internet blip wake up immediately
                                    try:
                                        async with ts["lock"]:
                                            stalled_writers = [
                                                (p_info or {}).get("writer")
                                                for p_info in (ts.get("peers") or {}).values()
                                            ]
                                        for sw in stalled_writers:
                                            if sw is not None and not sw.is_closing():
                                                try:
                                                    sw.close()
                                                except Exception:
                                                    pass
                                    except Exception:
                                        pass
                                # Also revive any genuinely dead worker tasks
                                for a in accs:
                                    u = str(a.get("uid") or "").strip()
                                    pwd = str(a.get("password") or "").strip()
                                    if u and pwd and u not in _INTENTIONALLY_STOPPED_UIDS and u not in _BANNED_UIDS and not bot_state.is_paused(u):
                                        wt = bot_state.account_workers.get(u)
                                        if wt is None or wt.done():
                                            _spawn_single_direct_worker(u, pwd, reg, cid, gid)
                            else:
                                # Pool mode: restart only the non-online bot(s)
                                bot_state.log(
                                    f"[XIRUS MODZ] Pool Team #{gid} not full for {int(TEAM_NOT_FULL_RELOGIN_SEC)}s -> auto relogin missing bot(s)...",
                                    "warning",
                                )
                                for a in accs:
                                    u = str(a.get("uid") or "").strip()
                                    aid = str(a.get("account_id") or u).strip()
                                    pwd = str(a.get("password") or "").strip()
                                    if not u or not pwd or u in _INTENTIONALLY_STOPPED_UIDS or u in _BANNED_UIDS or bot_state.is_paused(u):
                                        continue
                                    live = bot_state.get_account(u) or bot_state.get_account(aid)
                                    st = str(live.get("status") or "").upper()
                                    if st not in ("ONLINE", "IN_MATCH", "SEARCHING", "IN_TEAM"):
                                        cache_invalidate(u)
                                        try:
                                            br_engine.cache_invalidate(u)
                                        except Exception:
                                            pass
                                        squad_pool.restart_uid(u, pwd, reg, cid, gid, [u, aid])
                                        bot_state.update_status(aid or u, "CONNECTING", None)

                for stale_gid in list(_SQUAD_LAST_FULL_AT.keys()):
                    if stale_gid not in active_gids:
                        _SQUAD_LAST_FULL_AT.pop(stale_gid, None)
                        _SQUAD_LAST_RELOGIN_AT.pop(stale_gid, None)
                        _SQUAD_LAST_MATCH_TOTAL.pop(stale_gid, None)
            except asyncio.CancelledError:
                break
            except Exception:
                pass

    async def _render_keepalive_loop():
        ext_url = str(os.environ.get("RENDER_EXTERNAL_URL") or os.environ.get("PUBLIC_URL") or "").strip().rstrip("/")
        if not ext_url:
            return
        ping_url = f"{ext_url}/api/ping"
        while True:
            await asyncio.sleep(240.0)
            try:
                hc = _get_app_http_client()
                await hc.get(ping_url, timeout=8.0)
            except asyncio.CancelledError:
                break
            except Exception:
                pass

    glory_sync_task = asyncio.create_task(_periodic_glory_sync_loop())
    watchdog_task = asyncio.create_task(_squad_health_watchdog_loop())
    keepalive_task = asyncio.create_task(_render_keepalive_loop())

    try:
        while True:
            await asyncio.sleep(3600)
    finally:
        for _bg_t in (glory_sync_task, watchdog_task, keepalive_task):
            _bg_t.cancel()
        await asyncio.gather(glory_sync_task, watchdog_task, keepalive_task, return_exceptions=True)
        await cluster_router.close()
        if squad_pool._started:
            squad_pool.shutdown()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print_warning("XIRUS MODZ Web System stopped.")
