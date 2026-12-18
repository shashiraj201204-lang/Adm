# -*- coding: utf-8 -*-
# ==============================================================================
#  XIRUS MODZ — Battle Royale Auto Glory System (Fixed Full)
#  Brand: XIRUS MODZ | Mode: BR Rank Glory | Public Panel (No Login)
#  Styled guest names | 7s auto-retry on stuck squads | Accurate glory tracking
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
import json
import random
import re
import secrets
import socket
import ssl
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

# Existing engine modules (do not modify those files)
import br_engine
from squad_pool import SquadWorkerPool
from guest_generator import AccountGenerator, build_login_and_data_payloads
try:
    from cluster_router import cluster_router
except Exception:
    cluster_router = None

try:
    import CGUFF_pb2
except Exception:
    CGUFF_pb2 = None
try:
    import CGUTeam_pb2
except Exception:
    CGUTeam_pb2 = None
try:
    import thunderFF_pb2
except Exception:
    thunderFF_pb2 = None
try:
    import StartMatch_pb2
except Exception:
    StartMatch_pb2 = None
try:
    import reqClan_pb2
except Exception:
    reqClan_pb2 = None
try:
    import infoClan_pb2
except Exception:
    infoClan_pb2 = None
try:
    from message_ids import MESSAGE_ID_TO_NAME
except Exception:
    MESSAGE_ID_TO_NAME = {}
try:
    from protobuf_decoder.protobuf_decoder import Parser
except Exception:
    Parser = None

# ==================== CONFIGURATION ====================
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
WEB_HOST = "0.0.0.0"
WEB_PORT = int(os.environ.get("PORT", 25573))
_INSTANCE_ID = uuid.uuid4().hex[:12]
BRAND = "XIRUS MODZ"

TEAMS_DIR = os.path.join(CURRENT_DIR, "teams")
TEMPLATES_DIR = os.path.join(CURRENT_DIR, "templates")
ASSETS_DIR = os.path.join(CURRENT_DIR, "assets")
CLAN_HISTORY_FILE = os.path.join(CURRENT_DIR, "clan_history.json")
DEVICES_FILE = os.path.join(CURRENT_DIR, "devices.json")
TOKEN_CACHE_FILE = os.path.join(CURRENT_DIR, "token_cache.json")
GLORY_FILE = os.path.join(CURRENT_DIR, "glory.json")
TEAM_STATS_FILE = os.path.join(CURRENT_DIR, "team_stats.json")

os.makedirs(TEAMS_DIR, exist_ok=True)
os.makedirs(TEMPLATES_DIR, exist_ok=True)
os.makedirs(ASSETS_DIR, exist_ok=True)

TOKEN_CACHE_TTL = 21600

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

# Retry config
RETRY_DELAY_SECONDS = 7.0
STUCK_GRACE_SECONDS = 5.0


# ==================== AES KEYS ====================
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


def _default_client_url(region: str = "IND") -> str:
    return REGION_CLIENT_URLS.get(str(region or "IND").upper(), "https://clientbp.ppmainecoonghj.com")


def _normalize_server_url(url: Optional[str], region: str = "IND") -> str:
    reg = str(region or "IND").upper()
    u = str(url or "").strip().rstrip("/")
    if reg == "IND":
        if not u or "client.ind.freefiremobile.com" in u or "ppmainecoonghj.com" in u:
            return "https://clientbp.freefireind.in"
    return u or _default_client_url(reg)


_sessions: Dict[str, dict] = {}
_team_states: Dict[str, dict] = {}
_global_match_counter: Dict[str, int] = {}
_global_match_lock = asyncio.Lock()


# ==================== GLOBAL RETRY / STATS STATE ====================
_stuck_since: Dict[str, float] = {}
_retry_logged: Dict[str, float] = {}
_retry_in_progress: set = set()
_user_stopped_clans: set = set()
_pending_rebuild_clans: set = set()
_retry_counts: Dict[str, List[float]] = {}
_RETRY_WINDOW = 1800.0
_RETRY_MAX_PER_WINDOW = 40
_team_log_matches: Dict[str, int] = {}
_team_stats_memo: Optional[dict] = None
_team_stats_memo_time: float = 0.0
_TEAM_STATS_TTL = 2.0
_clan_sync_inflight: set = set()
_launch_lock = asyncio.Lock()
_last_launch_cfg: Dict[str, dict] = {}
_parsed_log_ids: set = set()


def _load_team_stats() -> dict:
    global _team_stats_memo, _team_stats_memo_time
    now = time.time()
    if _team_stats_memo is not None and (now - _team_stats_memo_time) < _TEAM_STATS_TTL:
        return _team_stats_memo
    data = {}
    if os.path.exists(TEAM_STATS_FILE):
        try:
            with open(TEAM_STATS_FILE, "r", encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d, dict):
                data = d
        except Exception:
            pass
    _team_stats_memo = data
    _team_stats_memo_time = now
    return data


def _save_team_stats(data: dict) -> None:
    global _team_stats_memo, _team_stats_memo_time
    _team_stats_memo = data
    _team_stats_memo_time = time.time()
    try:
        tmp = TEAM_STATS_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, TEAM_STATS_FILE)
    except Exception:
        pass


def _get_team_log_matches(gid: str) -> int:
    gid = str(gid or "")
    if gid in _team_log_matches:
        return int(_team_log_matches[gid])
    st = _load_team_stats()
    return int((st.get(gid) or {}).get("matches_completed", 0) or 0)


def _inc_team_log_matches(gid: str, delta: int = 1) -> None:
    gid = str(gid or "")
    if not gid:
        return
    cur = _get_team_log_matches(gid) + int(delta)
    _team_log_matches[gid] = cur
    st = _load_team_stats()
    rec = st.get(gid) or {}
    rec["matches_completed"] = cur
    rec["updated_at"] = time.time()
    st[gid] = rec
    _save_team_stats(st)


# ==================== LOGGING ====================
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
    print_colored(f"[XIRUS OK] {text}", Colors.GREEN)


def print_error(text: str):
    print_colored(f"[XIRUS ERR] {text}", Colors.RED)


def print_warning(text: str):
    print_colored(f"[XIRUS WARN] {text}", Colors.YELLOW)


def print_info(text: str):
    print_colored(f"[XIRUS INFO] {text}", Colors.CYAN)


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
        self.launch_requests: List[dict] = []
        self.day_key = datetime.now().strftime("%Y-%m-%d")
        self.launches_today = 0
        self.matches_completed_today = 0
        self.matches_started_today = 0
        self.total_matches = 0
        self.matches_started = 0
        self.total_exp_gained = 0
        self.total_gained_glory = 0
        self.parsed_glory_gained = 0
        self.parsed_match_closed = 0
        self._match_rr = 0
        self.create_progress: List[str] = []
        self.creating = False
        self.create_meta: Dict[str, Any] = {
            "active": False, "step": 0, "done": 0, "total": 4,
            "region": "IND", "clan_id": "", "started_at": 0.0,
            "stage_text": "Idle",
        }
        self.start_time = time.time()
        self.paused: set = set()
        self.on_match_complete_cb = None
        self.group_timers: Dict[str, dict] = {}
        self.max_concurrent_guilds: int = int(os.environ.get("MAX_CONCURRENT_GUILDS", "3") or 3)
        self.guild_queue: List[dict] = []
        self.running_guilds: Dict[str, dict] = {}
        self._queue_lock = asyncio.Lock()
        self._timer_tasks: Dict[str, asyncio.Task] = {}
        self.guild_join_feedback: Dict[str, dict] = {}
        self.started_glory = _read_glory_file()
        self._log_seq = 0
        self._parsed_log_keys = set()

    def record_join_feedback(self, clan_id: str, ok: bool, err: str = "", reset: bool = False):
        cid = str(clan_id or "").strip()
        if not cid or not cid.isdigit():
            return
        up = str(err or "").upper()
        if "ALREADY_IN" in up or "ALREADY_APPLY" in up:
            ok = True
            err = ""
        if reset or cid not in self.guild_join_feedback:
            self.guild_join_feedback[cid] = {"ok": 0, "fail": 0, "errors": [], "updated_at": time.time()}
        rec = self.guild_join_feedback[cid]
        rec["updated_at"] = time.time()
        if ok:
            rec["ok"] = int(rec.get("ok", 0)) + 1
            rec["errors"] = [e for e in (rec.get("errors") or []) if _clan_is_permanent_err(e)]
        else:
            rec["fail"] = int(rec.get("fail", 0)) + 1
            err_clean = str(err or "").strip()
            if err_clean and err_clean not in rec["errors"]:
                rec["errors"].append(err_clean)

    def log(self, msg: str, level: str = "info"):
        try:
            text = str(msg)
            t = datetime.now().strftime("%H:%M:%S")
            self._log_seq += 1
            entry = {"t": time.time(), "time": t, "message": text, "level": level, "seq": self._log_seq, "_parsed": True}
            _process_log_entry(self, entry)
            text = entry["message"]
            level = entry["level"]
            self.logs.append(entry)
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
            print_colored(f"[{t}] [XIRUS-{lvl.upper()}] {text}", color)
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
            "t": time.time(), "time": datetime.now().strftime("%H:%M:%S"),
            "method": method, "path": path, "source": source,
            "status": int(status), "duration_ms": int(duration_ms),
        })
        if len(self.request_logs) > 400:
            self.request_logs = self.request_logs[-400:]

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

    def register_account(self, uid, nickname, region="IND", level=2, exp=48,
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
            "uid": uid, "account_id": uid, "nickname": nickname,
            "region": region, "level": level, "exp": exp, "likes": likes,
            "token": token or existing.get("token"),
            "auth_uid": auth_s or existing.get("auth_uid"),
            "group_id": group_id or existing.get("group_id"),
            "clan_id": clan_id or existing.get("clan_id"),
            "status": cur_status, "current_exp": exp,
            "initial_exp": existing.get("initial_exp", exp),
            "gained_exp": existing.get("gained_exp", 0),
            "matches": existing.get("matches", 0),
            "matches_played": existing.get("matches_played", existing.get("matches", 0)),
            "active_matches": existing.get("active_matches", 0),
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


# ==================== LOG PARSER FOR RETRY + GLORY + STATUS ====================
def _find_team_by_uid(uid: str) -> Optional[dict]:
    uid = str(uid or "")
    if not uid:
        return None
    for t in load_all_team_files():
        for a in t.get("accounts", []):
            if str(a.get("uid")) == uid or str(a.get("account_id")) == uid:
                return t
    return None


def _team_connected_count(accounts: list) -> int:
    cnt = 0
    for a in accounts or []:
        uid_s = str(a.get("uid") or "")
        acc_id = str(a.get("account_id") or "")
        live = bot_state.get_account(uid_s) or bot_state.get_account(acc_id)
        st = str(live.get("status", "")).upper()
        if st in ("ONLINE", "IN_MATCH", "SEARCHING", "IN_TEAM"):
            cnt += 1
    return cnt


def _team_any_active_match(accounts: list) -> bool:
    for a in accounts or []:
        uid_s = str(a.get("uid") or "")
        acc_id = str(a.get("account_id") or "")
        live = bot_state.get_account(uid_s) or bot_state.get_account(acc_id)
        if int(live.get("active_matches", 0) or 0) > 0:
            return True
        if str(live.get("status", "")).upper() == "IN_MATCH":
            return True
    return False


def _process_log_entry(state: "BotState", entry: dict):
    msg = str(entry.get("message") or "")
    low = msg.lower()

    # Suppress/convert duplicate clan join error into OK
    if "br_clan_already_in_other_clan" in low:
        m_cid = re.search(r"JOIN\s+(\d+)\s+FAILED", msg)
        cid = m_cid.group(1) if m_cid else ""
        entry["message"] = f"[CLAN OK] Guild {cid} already joined/requested (duplicate)"
        entry["level"] = "success"
        if cid:
            state.record_join_feedback(cid, True)
        return

    # [ONLINE] <uid> CONNECTED
    m = re.search(r"\[ONLINE\]\s+(\d+)\s+CONNECTED", msg, re.I)
    if m:
        uid = m.group(1)
        acc = state.get_account(uid)
        if acc and not acc.get("is_paused"):
            state.update_status(acc.get("uid") or uid, "ONLINE")
        t = _find_team_by_uid(uid)
        if t:
            gid = str(t.get("group_id") or "")
            if gid:
                _stuck_since.pop(gid, None)
                _retry_logged.pop(gid, None)
        return

    # [LOGIN] GUEST <uid>
    m = re.search(r"\[LOGIN\]\s+GUEST\s+(\d+)", msg, re.I)
    if m:
        uid = m.group(1)
        acc = state.get_account(uid)
        if acc and str(acc.get("status", "")).upper() not in ("ONLINE", "IN_MATCH", "PAUSED"):
            state.update_status(acc.get("uid") or uid, "CONNECTING")
        return

    # WORKER <uid> STOPPED
    m = re.search(r"WORKER\s+(\d+)\s+STOPPED", msg, re.I)
    if m:
        uid = m.group(1)
        acc = state.get_account(uid)
        if acc:
            state.update_status(acc.get("uid") or uid, "OFFLINE", 0)
        t = _find_team_by_uid(uid)
        if t:
            gid = str(t.get("group_id") or "")
            if gid and gid not in _retry_in_progress:
                _stuck_since.setdefault(gid, time.time())
        return

    # WAITING FOR FULL SQUAD (x/y ONLINE)
    m = re.search(r"WAITING FOR FULL SQUAD.*?\((\d+)\s*/\s*(\d+)\s+ONLINE\)", msg, re.I)
    if m:
        online = int(m.group(1))
        total = int(m.group(2))
        now = time.time()
        for t in load_all_team_files():
            gid = str(t.get("group_id") or "")
            if not gid or gid in _retry_in_progress:
                continue
            accs = t.get("accounts") or []
            if not accs:
                continue
            if _team_any_active_match(accs):
                _stuck_since.pop(gid, None)
                continue
            conn = _team_connected_count(accs)
            if conn < len(accs):
                _stuck_since.setdefault(gid, now)
        return

    # MATCH CLOSED / FINISHED
    if re.search(r"MATCH\s+CLOSED|MATCH\s+FINISHED|NATURAL\s+MATCH\s+COMPLETE|SERVER\s+MATCH\s+FINISHED|MATCH\s+COMPLETED", msg, re.I):
        state.parsed_match_closed += 1
        # Attribute fallback only if main bot_state matches_played isn't updating
        teams = load_all_team_files()
        candidates = []
        for t in teams:
            accs = t.get("accounts") or []
            if not accs:
                continue
            if _team_any_active_match(accs):
                candidates.append(t)
        if not candidates:
            for t in teams:
                accs = t.get("accounts") or []
                if _team_connected_count(accs) > 0:
                    candidates.append(t)
        if candidates:
            idx = state._match_rr % len(candidates)
            state._match_rr += 1
            gid = str(candidates[idx].get("group_id") or "")
            if gid:
                # Only use log fallback if no bot in this team has matches_played > 0
                accs = candidates[idx].get("accounts") or []
                any_live_mp = False
                for a in accs:
                    uid_s = str(a.get("uid") or "")
                    acc_id = str(a.get("account_id") or "")
                    live = state.get_account(uid_s) or state.get_account(acc_id)
                    if int(live.get("matches_played", live.get("matches", 0)) or 0) > 0:
                        any_live_mp = True
                        break
                if not any_live_mp:
                    _inc_team_log_matches(gid, 1)
        return

    # [GLORY] Updated: old -> new (+delta)
    m = re.search(r"\[GLORY\]\s+Updated:\s*\d+\s*->\s*\d+\s*\(\+(\d+)\)", msg, re.I)
    if m:
        try:
            delta = int(m.group(1))
            state.parsed_glory_gained += delta
            state.total_gained_glory += delta
        except Exception:
            pass
        return


bot_state = BotState()
try:
    br_engine.set_bot_state(bot_state)
except Exception:
    pass
squad_pool = SquadWorkerPool()


def _scan_unparsed_logs():
    try:
        logs = bot_state.logs
        if not logs:
            return
        for entry in logs[-80:]:
            if entry.get("_parsed"):
                continue
            entry["_parsed"] = True
            _process_log_entry(bot_state, entry)
    except Exception:
        pass


# ==================== GLORY PERSISTENCE ====================
_glory_memo: Optional[int] = None


def _read_glory_file() -> int:
    if os.path.exists(GLORY_FILE):
        try:
            with open(GLORY_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            return int(data.get("glory", 0))
        except Exception:
            pass
    return 0


def _load_glory() -> int:
    global _glory_memo
    if _glory_memo is not None:
        return _glory_memo
    _glory_memo = _read_glory_file()
    return _glory_memo


def _save_glory(n: int) -> None:
    global _glory_memo
    _glory_memo = int(n)
    try:
        tmp = GLORY_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"glory": int(n), "updated_at": datetime.now().isoformat()}, f, separators=(",", ":"))
        os.replace(tmp, GLORY_FILE)
    except Exception:
        pass


async def add_glory(n: int = 1) -> int:
    cur = max(_load_glory(), _read_glory_file())
    new_val = cur + n
    _save_glory(new_val)
    bot_state.total_gained_glory += int(n)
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


# ==================== JSON STORAGE ====================
def load_json_file(path, default):
    try:
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception:
        pass
    return default


def save_json_file(path, data):
    try:
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    except Exception:
        pass


# ==================== CLAN HISTORY ====================
_clan_history_memo: Optional[dict] = None
_clan_history_memo_time: float = 0.0
_CLAN_HISTORY_MEMO_TTL = 5.0


def _load_clan_history() -> dict:
    global _clan_history_memo, _clan_history_memo_time
    now = time.time()
    if _clan_history_memo is not None and (now - _clan_history_memo_time) < _CLAN_HISTORY_MEMO_TTL:
        return _clan_history_memo
    data = load_json_file(CLAN_HISTORY_FILE, {})
    _clan_history_memo = data if isinstance(data, dict) else {}
    _clan_history_memo_time = now
    return _clan_history_memo


def _save_clan_history(data: dict) -> None:
    global _clan_history_memo, _clan_history_memo_time
    _clan_history_memo = data
    _clan_history_memo_time = time.time()
    save_json_file(CLAN_HISTORY_FILE, data)


# ==================== TEAM FILES ====================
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


def save_team_file(clan_id: str, region: str, accounts: list, group_id: Optional[str] = None) -> str:
    gid = str(group_id).strip() if group_id else _next_unique_group_id(str(clan_id))
    path = os.path.join(TEAMS_DIR, f"group_{gid}.json")
    data = {
        "clan_id": str(clan_id), "region": str(region).upper(),
        "group_id": gid, "created_at": time.time(),
        "accounts": accounts, "is_paused": False, "status": "CONNECTING",
    }
    save_json_file(path, data)
    try:
        _seed_group_bot_baselines(str(clan_id), gid, accounts)
    except Exception:
        pass
    return gid


def load_all_team_files() -> list:
    teams = []
    if not os.path.exists(TEAMS_DIR):
        return teams
    for f in os.listdir(TEAMS_DIR):
        if f.startswith("group_") and f.endswith(".json"):
            try:
                with open(os.path.join(TEAMS_DIR, f), "r", encoding="utf-8") as fp:
                    d = json.load(fp)
                if isinstance(d, dict) and d.get("accounts"):
                    d["count"] = len(d["accounts"])
                    teams.append(d)
            except Exception:
                pass
    return teams


def delete_team_file(group_id: str) -> bool:
    path = os.path.join(TEAMS_DIR, f"group_{group_id}.json")
    if os.path.exists(path):
        try:
            os.remove(path)
            return True
        except Exception:
            pass
    return False


def update_team_file(group_id: str, **kwargs) -> bool:
    path = os.path.join(TEAMS_DIR, f"group_{group_id}.json")
    if not os.path.exists(path):
        return False
    try:
        with open(path, "r", encoding="utf-8") as f:
            d = json.load(f)
        d.update(kwargs)
        save_json_file(path, d)
        return True
    except Exception:
        return False


# ==================== XIRUS STYLED GUEST NAME ====================
_SUPER_DIGITS = "⁰¹²³⁴⁵⁶⁷⁸⁹"
_XIRUS_STYLED = "xɪʀᴜꜱ"
_MODZ_STYLED = "ᴍᴏᴅᴢ"


def _random_sup_digits(min_len=1, max_len=1):
    n = random.randint(min_len, max_len)
    return "".join(random.choice(_SUPER_DIGITS) for _ in range(n))


def _generate_xirus_name():
    x = _XIRUS_STYLED
    m = _MODZ_STYLED
    templates = [
        lambda: f"{x}{_random_sup_digits(2, 2)}{m}{_random_sup_digits(1, 1)}",
        lambda: f"{x}{_random_sup_digits(1, 1)}{m}{_random_sup_digits(2, 2)}",
        lambda: f"{_random_sup_digits(1, 1)}{x}{_random_sup_digits(1, 1)}{m}{_random_sup_digits(1, 1)}",
    ]
    return random.choice(templates)()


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
        if Parser is None:
            return {}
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

    if raw_bytes and len(raw_bytes) >= 6 and infoClan_pb2 is not None:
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
        try:
            key = bytes.fromhex(key)
        except Exception:
            key = AES_KEY
    elif isinstance(key, dict) and "__bytes_hex__" in key:
        try:
            key = bytes.fromhex(key["__bytes_hex__"])
        except Exception:
            key = AES_KEY
    elif not isinstance(key, (bytes, bytearray)) or len(key) != 16:
        key = AES_KEY
    if isinstance(iv, str):
        try:
            iv = bytes.fromhex(iv)
        except Exception:
            iv = AES_IV
    elif isinstance(iv, dict) and "__bytes_hex__" in iv:
        try:
            iv = bytes.fromhex(iv["__bytes_hex__"])
        except Exception:
            iv = AES_IV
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
    return {2: 1, 5: "", 6: "", 8: bio, 11: "", 12: "", 16: ""}


def bio_headers(jwt: str, body_length: int) -> dict:
    return {
        "User-Agent": "UnityPlayer/2022.3.47f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
        "Accept": "*/*", "Accept-Encoding": "deflate, gzip",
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


async def build_tcp_startup_packet(account_id, token, server_time, key, iv, region="IND", typ="OnLine") -> str:
    uid_hex = f"{int(account_id):016x}"
    ts_hex = f"{int(server_time):08x}"
    enc = (await aes_encrypt(token.encode(), key, iv)).hex()
    enc_len = f"{len(enc)//2:08x}"
    reg = str(region).upper() if region else "IND"
    if typ == "OnLine":
        pfx = "7219" if reg in ("BD", "ID") else ("7214" if reg == "IND" else "7215")
        return f"{pfx}{uid_hex}{ts_hex}00000000{ts_hex}{enc_len}{enc}"
    pfx = "9219" if reg in ("BD", "ID") else ("9214" if reg == "IND" else "9215")
    return f"{pfx}{uid_hex}{ts_hex}{enc_len}{enc}"


async def send_keep_alive(region="IND") -> bytes:
    try:
        reg = str(region).upper() if region else "IND"
        return bytes.fromhex("0219" if reg in ("BD", "ID") else ("0214" if reg == "IND" else "0215"))
    except Exception:
        return bytes.fromhex("0219")


# ==================== XIRUS BR RANK SQUAD PACKETS ====================
_BRR_14_1 = "08FBA33B0522052002041B0222220007000C00010004000547E265AE1080779546762514110104076fa2e8770e748c3f6a68ed75000000ff08080500cacfa16d"
_BRR_14_3 = "0107090a0b120f19202729"
_BRR_14_7 = "1002"
_BRR_14_11 = "0362625351"


def _CGU_br_prefix(region="IND") -> str:
    reg = str(region or "IND").upper()
    if reg == "IND":
        return "0514"
    if reg == "BD":
        return "0519"
    return "0515"


def CGU_create_team(key: bytes, iv: bytes, game_version="1.135.2", region="IND") -> bytes:
    reg = str(region or "IND").upper()
    fields = {
        1: 1,
        2: {
            2: bytes.fromhex("01"), 3: 1, 4: 3, 5: "en",
            8: [{1: "IDC2", 3: reg}, {1: "IDC3", 3: reg}, {1: "IDC1", 3: reg}],
            9: 2,
            10: bytes.fromhex("01090a0b1219202729"),
            11: 1, 13: 1,
            14: {
                1: _BRR_14_1, 2: 181,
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


def CGU_join_match(account_id: int, group_id: str, key: bytes, iv: bytes, region="IND", game_version="1.135.2") -> bytes:
    reg = str(region or "IND").upper()
    fields = {
        1: 4,
        2: {
            1: int(account_id), 3: int(account_id),
            4: bytes.fromhex("0107090a0b120f19202729"), 8: 1,
            9: {
                1: _BRR_14_1, 2: 235, 3: {14: 80, 11: 86}, 4: "{Y\\R", 6: 13, 7: {2: 4},
                8: str(game_version), 9: 2, 10: 1, 11: "0362625351"
            },
            10: str(group_id), 11: {1: "IDC3", 2: 107, 3: reg},
            13: "en", 16: "374f5219", 20: {1: 21}, 23: "a_6534489873065906362",
            24: "https://dl-sg-production.freefiremobile.com/", 27: {1: 2, 2: 4}
        }
    }
    return create_packet(create_proto(fields).hex(), _CGU_br_prefix(reg), key, iv)


def CGU_start_match(account_id: int, key: bytes, iv: bytes, region="IND") -> bytes:
    reg = str(region or "IND").upper()
    fields = {1: 9, 2: {1: int(account_id), 7: {1: "IDC3", 2: 410, 3: reg}}}
    return create_packet(create_proto(fields).hex(), _CGU_br_prefix(reg), key, iv)


def CGU_get_team(account_id: int, key: bytes, iv: bytes) -> bytes:
    return create_packet(create_proto({1: 72, 2: {1: int(account_id)}}).hex(), "0515", key, iv)


def invite_player_in_team(target_uid: int, key: bytes, iv: bytes, region="IND") -> bytes:
    reg = str(region or "IND").upper()
    fields = {1: 2, 2: {1: int(target_uid), 3: {1: "IDC1", 2: 500, 3: reg}}}
    return create_packet(create_proto(fields).hex(), _CGU_br_prefix(reg), key, iv)


def accept_team_invite(target_uid: int, group_id: str, key: bytes, iv: bytes, region="IND") -> bytes:
    reg = str(region or "IND").upper()
    fields = {1: 3, 2: {1: int(target_uid), 2: str(group_id), 3: {1: "IDC1", 2: 500, 3: reg}}}
    return create_packet(create_proto(fields).hex(), _CGU_br_prefix(reg), key, iv)


def ready_for_game(uid: int, key: bytes, iv: bytes, region="IND") -> bytes:
    reg = str(region or "IND").upper()
    fields = {1: 5, 2: {1: int(uid), 2: 1, 3: {1: "IDC1", 2: 500, 3: reg}}}
    return create_packet(create_proto(fields).hex(), _CGU_br_prefix(reg), key, iv)


def team_fresh(account_id: int, key: bytes, iv: bytes) -> bytes:
    fields = {1: 17, 2: {1: int(account_id)}}
    return create_packet(create_proto(fields).hex(), "0515", key, iv)


def start_match_team(account_id: int, key: bytes, iv: bytes, region="IND") -> bytes:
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
        if StartMatch_pb2 is not None:
            proto = StartMatch_pb2.StartMatch()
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
    reg = str(region or "IND").upper()
    pfx = "0319" if reg == "BD" else ("0314" if reg == "IND" else "0315")
    final = bytes.fromhex(pfx + "0" * (8 - len(hl)) + hl + enc)
    writer.write(final)
    await writer.drain()
    bot_state.log(f"[SEARCH] BR Search Sent ({plen}B | Region: {reg})", "info")


# ==================== CLAN / GUILD JOIN & LEAVE ====================
def _create_clan_payload(clan_id: str) -> Optional[bytes]:
    try:
        raw = encode_varint(0x08) + encode_varint(int(clan_id))
        return AES.new(AES_KEY, AES.MODE_CBC, AES_IV).encrypt(pad(raw, AES.block_size))
    except Exception:
        return None


def _build_clan_headers(jwt_token: str, host: str, server_time: int = 0) -> Dict[str, str]:
    return {
        "User-Agent": "UnityPlayer/2022.3.47f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
        "Accept": "*/*", "Accept-Encoding": "deflate, gzip",
        "Authorization": f"Bearer {jwt_token}",
        "Content-Type": "application/x-www-form-urlencoded",
        "X-GA": "v1 1",
        "X-GA-SV": str(int(server_time or time.time())),
        "ReleaseVersion": "OB56",
        "X-Unity-Version": "2022.3.47f1",
        "Host": host,
    }


def _clan_is_permanent_err(err: str) -> bool:
    try:
        if hasattr(br_engine, "_clan_is_permanent_err"):
            return bool(br_engine._clan_is_permanent_err(err))
    except Exception:
        pass
    up = str(err or "").upper()
    return any(k in up for k in ("NOT_FOUND", "FULL", "LEVEL", "INVALID", "BANNED", "PERMANENT"))


def _clan_error_text(raw: bytes) -> str:
    try:
        if hasattr(br_engine, "_decode_clan_error_text"):
            return str(br_engine._decode_clan_error_text(raw) or "")
    except Exception:
        pass
    try:
        return raw.decode("utf-8", "ignore")[:200]
    except Exception:
        return ""


async def leave_clan(jwt_token: str, region: str = "IND", server_url: Optional[str] = None, server_time: int = 0) -> bool:
    """Try to leave current clan if an account is stuck in another clan."""
    try:
        reg = str(region or "IND").upper()
        base = _normalize_server_url(server_url, reg)
        host = base.replace("https://", "").replace("http://", "").split("/")[0]
        hdrs = _build_clan_headers(jwt_token, host, server_time)
        hc = _get_app_http_client()
        for payload in (b"", encode_varint(0x08) + encode_varint(1)):
            enc_payload = AES.new(AES_KEY, AES.MODE_CBC, AES_IV).encrypt(pad(payload, AES.block_size))
            for endpoint in ("LeaveClan", "QuitClan"):
                try:
                    url = f"{base.rstrip('/')}/{endpoint}"
                    resp = await hc.post(url, headers=hdrs, content=enc_payload, timeout=10.0)
                    if resp.status_code == 200:
                        return True
                except Exception:
                    continue
        return False
    except Exception:
        return False


async def join_clan(jwt_token: str, clan_id: str, region: str = "IND",
                    server_url: Optional[str] = None, server_time: int = 0) -> Tuple[bool, str]:
    try:
        reg = str(region or "IND").upper()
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
                    body_err = _clan_error_text(resp.content)
                    up_err = body_err.upper()
                    if "ALREADY_IN" in up_err or "ALREADY_APPLY" in up_err or "WAIT_APPLY" in up_err:
                        bot_state.log(f"[CLAN OK] Guild {clan_id} already joined/requested", "success")
                        return True, ""
                    if resp.status_code == 200 and not any(k in up_err for k in ("BR_CLAN_", "NF_CLAN_", "ERR_")):
                        bot_state.log(f"[CLAN] Join Request Sent for Guild {clan_id} ({reg})", "success")
                        return True, ""
                    err_msg = body_err or f"HTTP {resp.status_code}"
                    last_err = err_msg
                    if resp.status_code == 400 and _clan_is_permanent_err(err_msg):
                        return False, err_msg
                    if resp.status_code < 500:
                        break
                except Exception as exc:
                    exc_cls = type(exc).__name__
                    exc_txt = str(exc).strip()
                    last_err = f"{exc_cls}: {exc_txt}" if exc_txt else exc_cls
                if _att == 0:
                    await asyncio.sleep(0.5)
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
                                      block_val: Any, server_ip="", region="IND",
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

    reg = str(region or "IND").upper()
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

        await asyncio.sleep(0.3)
        for idx_t, t_hex in enumerate(str(thunder).split("|")):
            if t_hex:
                await loop.sock_sendto(sock, bytes.fromhex(t_hex), (rip, port))
                await asyncio.sleep(0.01)
        await asyncio.sleep(0.2)
        await loop.sock_sendto(sock, bytes.fromhex(sharma), (rip, port))
        bot_state.log(f"[MATCH #{match_index}] Startup Packets Delivered", "success")

        async def keepalive_loop():
            while not stop_event.is_set():
                try:
                    ping_pkt = await sv_frame(0x6D, [1, 2], 0, 1, 0, 0, b"\x01", udp_key_bytes)
                    await loop.sock_sendto(sock, ping_pkt, (rip, port))
                except Exception:
                    pass
                await asyncio.sleep(3.0)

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


# ==================== NETWORK & DNS HELPERS ====================
_APP_DNS_CACHE: Dict[str, Tuple[str, float]] = {}
_APP_DNS_CACHE_TTL = 300.0
_APP_HTTP_CLIENT: Optional[httpx.AsyncClient] = None


def _get_app_http_client() -> httpx.AsyncClient:
    global _APP_HTTP_CLIENT
    if _APP_HTTP_CLIENT is None:
        lim = httpx.Limits(max_connections=60, max_keepalive_connections=20)
        try:
            tr = httpx.AsyncHTTPTransport(verify=False, retries=1)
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


# ==================== AUTH & LOGIN WORKFLOW ====================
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


async def gl_major_login(payload: bytes, login_url: str, release_version: str) -> Optional[Any]:
    url = f"{login_url.rstrip('/')}/MajorLogin"
    hdrs = {
        "Host": "loginbp.ppmainecoonghj.com",
        "Accept": "*/*", "Accept-Encoding": "deflate, gzip",
        "Authorization": "Bearer ",
        "Content-Type": "application/x-www-form-urlencoded",
        "ReleaseVersion": release_version,
        "User-Agent": "UnityPlayer/2022.3.47f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
        "X-GA": "v1 1", "X-GA-SV": str(int(time.time())),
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
        "Accept": "*/*", "Accept-Encoding": "deflate, gzip",
        "Authorization": f"Bearer {jwt_token}",
        "Content-Type": "application/x-www-form-urlencoded",
        "ReleaseVersion": release_version,
        "User-Agent": "UnityPlayer/2022.3.47f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
        "X-GA": "v1 1", "X-GA-SV": str(int(time.time())),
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
    try:
        cached = br_engine.cache_get(str(uid))
        if cached:
            return cached
    except Exception:
        pass

    region = (region_override or "IND").upper()

    for t in load_all_team_files():
        for a in t.get("accounts", []):
            if str(a.get("uid")) == str(uid) and a.get("jwt_token"):
                ak = a.get("aes_ak")
                if isinstance(ak, str) and ak:
                    try:
                        ak = bytes.fromhex(ak)
                    except Exception:
                        ak = AES_KEY
                elif not isinstance(ak, (bytes, bytearray)):
                    ak = AES_KEY
                iv = a.get("iv_i")
                if isinstance(iv, str) and iv:
                    try:
                        iv = bytes.fromhex(iv)
                    except Exception:
                        iv = AES_IV
                elif not isinstance(iv, (bytes, bytearray)):
                    iv = AES_IV
                return {
                    "uid": str(uid), "password": password,
                    "account_id": str(a.get("account_id") or uid),
                    "nickname": a.get("name") or _generate_xirus_name(),
                    "region": region,
                    "level": int(a.get("level", 2) or 2),
                    "exp": int(a.get("exp", 48) or 48),
                    "likes": 0, "token": a["jwt_token"],
                    "server_url": a.get("server_url") or _default_client_url(region),
                    "functional_addrs": a.get("functional_addrs") or "202.81.106.94:39698",
                    "informational_addrs": a.get("informational_addrs") or "202.81.106.13:39800",
                    "access_token": a.get("access_token", ""),
                    "aes_ak": ak, "iv_i": iv,
                    "server_time": int(a.get("server_time") or time.time()),
                }

    release_v, app_version, login_url = await _get_version_config_cached()
    _BAN_CODES = {1013, 1014, 1015, 10013, 10014, 10015, 4026531857}
    _BAN_WORDS = ("ban", "suspend", "frozen", "freeze", "terminated", "blocked", "disabled", "restricted")

    try:
        access_token = open_id = None
        platform = 4
        cli = _get_app_http_client()
        hdrs_grant = {
            "Host": "100067.connect.garena.com",
            "User-Agent": "Dalvik/2.1.0 (Linux; U; Android 12; SM-G998B Build/SP1A.210812.016)",
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "close",
        }
        grant_data = {
            "uid": str(uid), "password": password,
            "response_type": "token", "client_type": "2",
            "client_secret": HEX_KEY, "client_id": "100067",
        }
        for attempt in range(4):
            try:
                resp = await cli.post("https://100067.connect.garena.com/oauth/guest/token/grant",
                                      headers=hdrs_grant, data=grant_data)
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
            except Exception:
                await asyncio.sleep(0.4)

        if not (open_id and access_token):
            return None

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

        ld_res = await gl_get_login_data(login_payload, jwt_token, server_url_raw, release_v)

        def _gf(k, d=None):
            if not ld_res:
                return d
            v = ld_res.get(str(k))
            if isinstance(v, dict) and "data" in v:
                return v["data"]
            return v if v is not None else d

        nickname = _gf(4) or _generate_xirus_name()
        level = int(_gf(6, 1) or 1)
        exp = int(_gf(7, 0) or 0)
        likes = int(_gf(8, 0) or 0)
        func_addrs = _gf(14) or "202.81.106.94:39698"
        info_addrs = _gf(32) or "202.81.106.13:39800"

        account_data = {
            "uid": str(uid), "password": password,
            "account_id": str(account_id or uid),
            "nickname": nickname,
            "region": str(region_res or region).upper(),
            "level": level, "exp": exp, "likes": likes,
            "token": jwt_token, "server_url": server_url_raw,
            "functional_addrs": func_addrs,
            "informational_addrs": info_addrs,
            "access_token": access_token,
            "aes_ak": aes_ak, "iv_i": iv_i,
            "server_time": int(server_time) if (server_time and str(server_time).isdigit()) else int(time.time()),
        }
        try:
            br_engine.cache_set(str(uid), account_data)
        except Exception:
            pass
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


# ==================== CLAN INFO FETCH ====================
_clan_info_cache: Dict[str, dict] = {}
_CLAN_CACHE_TTL = 8.0


def _jwt_is_fresh(tok: str, server_time: Any = None, cached_at: Any = None) -> Tuple[bool, str]:
    try:
        parts = str(tok).split(".")
        if len(parts) < 2:
            return False, ""
        p = parts[1] + "=" * ((4 - len(parts[1]) % 4) % 4)
        claims = json.loads(base64.urlsafe_b64decode(p))
        exp = float(claims.get("exp") or 0)
        jreg = str(claims.get("lock_region") or claims.get("noti_region") or "").upper()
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


def _pick_clan_auth_candidates(region: str = "IND", clan_id: Optional[str] = None) -> List[Tuple[str, str, int]]:
    reg = str(region or "IND").upper()
    target_cid = str(clan_id or "").strip()
    default_url = _default_client_url(reg)
    raw_items = []
    for prio, src in enumerate((
        list(bot_state.account_credentials.values()),
        list(bot_state.accounts.values()),
    )):
        for item in src:
            if isinstance(item, dict):
                tok = item.get("token") or item.get("jwt_token")
                if tok:
                    raw_items.append((
                        prio, str(tok),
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
                    str(tok), treg,
                    str(a.get("server_url") or ""),
                    a.get("server_time"), tcat, tcid,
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
        entry = (tok, _normalize_server_url(isrv or default_url, reg) if eff_reg == reg else eff_url,
                 int(st) if st and str(st).isdigit() else 0)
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


def _pick_clan_auth(region: str = "IND") -> Tuple[str, str]:
    cands = _pick_clan_auth_candidates(region)
    if cands:
        return cands[0][0], cands[0][1]
    return "", _default_client_url(region)


def _extract_guild_main_info(raw_bytes: bytes, cid: str, default_region: str) -> Optional[Tuple[Dict[str, Any], Dict[str, int]]]:
    if not raw_bytes or len(raw_bytes) < 10:
        return None
    if infoClan_pb2 is None:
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
                    "region": str(gi.region or default_region or "IND"),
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


def _resolve_weekly_baseline(ch: dict, cur_t: int, cur_w: int) -> int:
    if ch.get("weekly_baseline_locked"):
        init_w = int(ch.get("initial_weekly_glory") or 0)
        if init_w > 0:
            return init_w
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


async def _bg_sync_clan_once(cid: str, reg: str):
    try:
        await fetch_clan_info_live(cid, region=reg, force=True)
    except Exception:
        pass
    finally:
        _clan_sync_inflight.discard(cid)


def _schedule_clan_sync_bg(cid: str, reg: str):
    if not cid or not str(cid).isdigit():
        return
    if cid in _clan_sync_inflight:
        return
    cached = _clan_info_cache.get(cid)
    if cached and (time.time() - cached.get("ts", 0)) < _CLAN_CACHE_TTL:
        return
    _clan_sync_inflight.add(cid)
    try:
        asyncio.create_task(_bg_sync_clan_once(cid, reg))
    except Exception:
        _clan_sync_inflight.discard(cid)


async def fetch_clan_info_live(clan_id: str, region: str = "IND", force: bool = False) -> dict:
    cid = str(clan_id or "").strip()
    if not cid or not cid.isdigit():
        return {"ok": False, "clan_id": cid, "clan_name": f"Guild {cid}"}

    now = time.time()
    cached = _clan_info_cache.get(cid)
    if not force and cached and (now - cached.get("ts", 0)) < _CLAN_CACHE_TTL:
        return cached["data"]

    hist = _load_clan_history()
    ch = hist.setdefault(cid, {
        "initial_total_glory": None, "initial_weekly_glory": None,
        "started_at": now, "history": [], "last_info": {},
    })

    info_res: Dict[str, Any] = {}
    member_glory_map: Dict[str, int] = {}
    member_total_map: Dict[str, int] = {}
    member_details_map: Dict[str, dict] = {}
    sync_ok = False
    cands = _pick_clan_auth_candidates(region, clan_id=cid)
    if cands:
        try:
            if infoClan_pb2 is not None:
                req_msg = infoClan_pb2.GuildReq()
                req_msg.guildId = int(cid)
                req_msg.garena = 1
                payload_main = AES.new(AES_KEY, AES.MODE_CBC, AES_IV).encrypt(
                    pad(req_msg.SerializeToString(), AES.block_size))
            else:
                payload_main = _create_clan_payload(cid) or b""
            payload_members = AES.new(AES_KEY, AES.MODE_CBC, AES_IV).encrypt(
                pad(create_proto({1: int(cid)}), AES.block_size))
            hc = _get_app_http_client()
            for tok, base_url, srv_t in cands[:12]:
                hdrs = {
                    "User-Agent": "UnityPlayer/2022.3.47f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
                    "Accept": "*/*", "Accept-Encoding": "deflate, gzip",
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
                        elif r.status_code in (400, 404):
                            err_txt = _clan_error_text(r.content)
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
        info_res.setdefault("region", str(region or "IND").upper())
        info_res.setdefault("honor_points", 0)
        info_res.setdefault("total_glory", 0)
        info_res.setdefault("weekly_glory", 0)
        info_res.setdefault("next_reward_at", 0)

    cur_t = int(info_res.get("total_glory", 0) or 0)
    cur_w = int(info_res.get("weekly_glory", 0) or 0)

    if sync_ok and (cur_t > 0 or cur_w > 0):
        if (not ch.get("initial_total_glory")) and cur_t > 0:
            ch["initial_total_glory"] = cur_t
        prev_init_w = int(ch.get("initial_weekly_glory") or 0)
        if not ch.get("weekly_baseline_locked"):
            resolved_w = _resolve_weekly_baseline(ch, cur_t, cur_w)
            ch["initial_weekly_glory"] = resolved_w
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
            "t": int(now), "time": datetime.now().strftime("%H:%M"),
            "total_glory": cur_t, "weekly_glory": cur_w,
            "bots_glory": bots_glory, "bots_gained": bots_gained,
            "weekly_gained": bots_gained, "total_gained": bots_gained,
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
        "ok": True, **info_res,
        "initial_total_glory": init_t,
        "initial_weekly_glory": init_w,
        "weekly_baseline_locked": locked_w,
        "bots_glory": bots_glory, "bots_gained": bots_gained,
        "archived_bots_gained": int(bm["archived_gained"]),
        "total_gained": bots_gained, "weekly_gained": bots_gained,
        "history": pts,
        "member_glory": ch.get("member_glory", {}),
        "member_total_glory": ch.get("member_total_glory", {}),
        "member_details": ch.get("member_details", {}),
        "sync_ok": bool(sync_ok or ch.get("last_sync_ok", False)),
        "updated_at": int(ch.get("last_sync_at") or 0),
    }
    _clan_info_cache[cid] = {"ts": now if sync_ok else (now - _CLAN_CACHE_TTL + 2.0), "data": out}
    return out


# ==================== TEAM GLORY COMPUTATION (FIXED) ====================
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
        "initial_total_glory": None, "initial_weekly_glory": None,
        "started_at": time.time(), "history": [], "last_info": {},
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
        found_id = next((c for c in cands if c in d_map or c in w_map or c in t_map), None)
        if found_id:
            det = d_map.get(found_id) or {}
            pre_w = int(det.get("weekly_glory") if det.get("weekly_glory") is not None else (w_map.get(found_id) or 0))
            pre_t = int(det.get("total_glory") if det.get("total_glory") is not None else (t_map.get(found_id) or 0))
            gb[found_id] = {"weekly": pre_w, "total": pre_t}
        else:
            gb[cands[0]] = {"weekly": 0, "total": 0}
    hist[cid] = ch
    _save_clan_history(hist)


def _compute_guild_bots_metrics(cid: str, ch: dict, teams_for_cid: list) -> dict:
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

            mp_live = int(live.get("matches_played", live.get("matches", 0)) or 0)
            start_mp = int(a.get("start_matches_played", 0) or 0)
            mp_delta = max(0, mp_live - start_mp)
            fallback_mp = _get_team_log_matches(gid) if mp_live == 0 else 0
            effective_mp = max(mp_delta, fallback_mp)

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
                if cur_w >= base_w and (cur_w > 0 or cur_t == 0):
                    clan_gain = cur_w - base_w
                elif cur_t >= base_t:
                    clan_gain = cur_t - base_t
                else:
                    clan_gain = cur_w
                clan_gain = max(0, int(clan_gain))
                gain = max(clan_gain, effective_mp)
                cur_glory = max(cur_glory, base_w + gain, base_t + gain)
            else:
                cur_w = 0
                cur_t = 0
                cur_glory = effective_mp
                gain = effective_mp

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
                "primary_id": primary_id, "matched_id": matched_id or primary_id,
                "auth_uid": auid, "in_guild": in_guild,
                "weekly_glory": cur_w, "total_glory": cur_t,
                "clan_glory": cur_glory, "gained_glory": gain,
            })

        per_group[gid] = {
            "group_glory": grp_glory, "group_gained": grp_gained,
            "matched_count": matched_cnt, "bots": bot_rows,
        }

    archived_gained = sum(int(v or 0) for k, v in archived_map.items() if str(k) not in per_group)
    bots_total_gained += max(0, archived_gained)

    return {
        "bots_glory": bots_total_glory, "bots_gained": bots_total_gained,
        "archived_gained": max(0, archived_gained),
        "per_group": per_group, "bot_glory_by_uid": bot_glory_by_uid,
    }


def _get_team_glory_data(gid: str, cid: str, accounts: list):
    """Per-bot glory with clan diff + matches_played fallback. Never 0 when matches played."""
    hist = _load_clan_history()
    ch = hist.get(cid, {})
    w_map = ch.get("member_glory", {}) or {}
    t_map = ch.get("member_total_glory", {}) or {}
    d_map = ch.get("member_details", {}) or {}
    baselines = (ch.get("group_bot_baselines", {}) or {}).get(gid, {}) or {}
    team_log_matches = _get_team_log_matches(gid)

    bots = []
    total_before = 0
    total_now = 0
    total_gained = 0

    for acc in accounts or []:
        auid = str(acc.get("uid", "")).strip()
        aid = str(acc.get("account_id", "") or auid).strip()
        live = bot_state.get_account(auid) or bot_state.get_account(aid)
        cands = _bot_candidate_ids(acc, live)
        matched_id = next((c for c in cands if c in w_map or c in t_map or c in d_map), None)
        base = None
        for key in ([matched_id] if matched_id else []) + cands + [auid]:
            if key and key in baselines:
                base = baselines[key]
                break
        before_w = int((base or {}).get("weekly", 0) or 0)
        before_t = int((base or {}).get("total", 0) or 0)
        before = before_w if before_w > 0 else before_t

        mp_live = int(live.get("matches_played", live.get("matches", 0)) or 0)
        start_mp = int(acc.get("start_matches_played", 0) or 0)
        mp_delta = max(0, mp_live - start_mp)
        fallback_mp = team_log_matches if mp_live == 0 else 0
        effective_mp = max(mp_delta, fallback_mp)

        if matched_id:
            det = d_map.get(matched_id) or {}
            now_w = int(det.get("weekly_glory") if det.get("weekly_glory") is not None else (w_map.get(matched_id) or 0))
            now_t = int(det.get("total_glory") if det.get("total_glory") is not None else (t_map.get(matched_id) or 0))
            clan_now = now_w if now_w > 0 else now_t
            clan_gained = max(0, clan_now - before)
            gained = max(clan_gained, effective_mp)
            now = max(clan_now, before + gained)
        else:
            gained = effective_mp
            now = before + gained

        st = str(live.get("status", "CONNECTING")).upper()
        am = int(live.get("active_matches", 0) or 0)

        bots.append({
            "uid": str(live.get("uid") or aid or auid),
            "auth_uid": auid,
            "nickname": live.get("nickname") or acc.get("nickname") or acc.get("name") or f"Bot_{auid[-4:]}",
            "status": st,
            "active_matches": am,
            "matches_played": mp_live,
            "matches_delta": mp_delta,
            "before_glory": before,
            "now_glory": now,
            "gained_glory": gained,
        })
        total_before += before
        total_now += now
        total_gained += gained

    return bots, total_before, total_now, total_gained


def _build_team_state(team_data: dict, team_slot: int) -> dict:
    gid = str(team_data.get("group_id", ""))
    cid = str(team_data.get("clan_id", ""))
    reg = str(team_data.get("region", "IND")).upper()

    _schedule_clan_sync_bg(cid, reg)

    hist = _load_clan_history()
    ch = hist.get(cid, {})
    cached = _clan_info_cache.get(cid, {})
    clan_name = (cached.get("data", {}) or {}).get("clan_name") or (ch.get("last_info", {}) or {}).get("clan_name") or f"Guild {cid}"

    accounts = team_data.get("accounts", [])
    bots, total_before, total_now, total_gained = _get_team_glory_data(gid, cid, accounts)

    alive = 0
    active_matches = 0
    matches_played = 0
    all_paused = bool(accounts)
    any_online = False
    for b in bots:
        st = str(b.get("status", "")).upper()
        if st in ("ONLINE", "IN_MATCH", "SEARCHING", "IN_TEAM", "CONNECTING", "JOINING"):
            alive += 1
        if st in ("IN_MATCH", "SEARCHING", "IN_TEAM"):
            any_online = True
        if st != "PAUSED":
            all_paused = False
        active_matches = max(active_matches, int(b.get("active_matches", 0) or 0))
        matches_played = max(matches_played, int(b.get("matches_delta", b.get("matches_played", 0)) or 0))

    if all_paused:
        status = "PAUSED"
    elif active_matches > 0:
        status = "IN_MATCH"
    elif any_online:
        status = "LIVE"
    elif alive > 0:
        status = "CONNECTING"
    else:
        status = "OFFLINE"

    is_paused = bool(team_data.get("is_paused", False) or all_paused)

    return {
        "group_id": gid,
        "clan_id": cid,
        "clan_name": clan_name,
        "region": reg,
        "status": status,
        "is_paused": is_paused,
        "team_slot": team_slot,
        "before_glory": total_before,
        "now_glory": total_now,
        "gained_glory": total_gained,
        "alive_bots": alive,
        "total_bots": len(bots),
        "active_matches": active_matches,
        "matches_played": matches_played,
        "bots": bots,
    }


# ==================== AUTO-RETRY (7s STUCK SQUAD REBUILD) ====================
def _retry_allowed(clan_id: str) -> bool:
    now = time.time()
    arr = _retry_counts.get(clan_id) or []
    arr = [t for t in arr if now - t < _RETRY_WINDOW]
    _retry_counts[clan_id] = arr
    return len(arr) < _RETRY_MAX_PER_WINDOW


def _is_guild_already_running(clan_id: str, exclude_gid: str = "") -> bool:
    for t in load_all_team_files():
        gid = str(t.get("group_id") or "")
        if gid == exclude_gid:
            continue
        if str(t.get("clan_id") or "") == str(clan_id):
            return True
    return False


async def _abort_team_internal(gid: str, team: dict, clan_id: str, region: str) -> None:
    accounts = team.get("accounts", [])
    try:
        if getattr(squad_pool, "_started", False):
            squad_pool.stop_squad(gid, accounts)
    except Exception:
        pass
    for a in accounts:
        uid_s = str(a.get("uid") or "")
        acc_id = str(a.get("account_id") or "")
        keys = {uid_s, acc_id,
                bot_state.auth_to_game_id.get(uid_s),
                bot_state.game_to_auth_id.get(acc_id)}
        for k in keys:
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
            bot_state.update_status(k, "OFFLINE", 0)
    delete_team_file(gid)
    _team_states.pop(gid, None)
    _stuck_since.pop(gid, None)
    _retry_logged.pop(gid, None)


async def _abort_and_relaunch(gid: str, team: dict, clan_id: str, region: str, reason: str = "stuck"):
    try:
        bot_state.log(f"[AUTO-RETRY] Team {gid} (Guild {clan_id}) failed ({reason}) — rebuilding fresh group now", "warning")
        await _abort_team_internal(gid, team, clan_id, region)
        _retry_counts.setdefault(clan_id, []).append(time.time())
        cfg = _last_launch_cfg.get(str(clan_id)) or {"region": region, "mode": "generate", "accounts_input": []}
        mode = cfg.get("mode", "generate")
        acc_input = cfg.get("accounts_input") if mode == "custom" else None
        _retry_in_progress.add(gid)
        await _launch_team(region, clan_id, mode=mode, accounts_input=acc_input, is_retry=True)
    except Exception as e:
        bot_state.log(f"[AUTO-RETRY] Relaunch error for {gid}: {e}", "error")
    finally:
        _retry_in_progress.discard(gid)
        _pending_rebuild_clans.discard(str(clan_id))


async def _delayed_rebuild_no_team(clan_id: str, region: str, reason: str):
    cid = str(clan_id)
    if cid in _pending_rebuild_clans or cid in _user_stopped_clans:
        return
    if not _retry_allowed(cid):
        bot_state.log(f"[AUTO-RETRY] Retry limit reached for Guild {cid}", "warning")
        return
    _pending_rebuild_clans.add(cid)
    try:
        bot_state.log(f"[AUTO-RETRY] Guild {cid} launch failed ({reason}) — retrying in {int(RETRY_DELAY_SECONDS)}s...", "warning")
        await asyncio.sleep(RETRY_DELAY_SECONDS)
        if cid in _user_stopped_clans:
            return
        if _is_guild_already_running(cid):
            return
        cfg = _last_launch_cfg.get(cid) or {"region": region, "mode": "generate", "accounts_input": []}
        _retry_counts.setdefault(cid, []).append(time.time())
        await _launch_team(region, cid, mode=cfg.get("mode", "generate"),
                           accounts_input=cfg.get("accounts_input") if cfg.get("mode") == "custom" else None,
                           is_retry=True)
    except Exception as e:
        bot_state.log(f"[AUTO-RETRY] Delayed rebuild error for {cid}: {e}", "error")
    finally:
        _pending_rebuild_clans.discard(cid)


def _schedule_retry_for_no_team(clan_id: str, region: str, reason: str):
    cid = str(clan_id)
    if cid in _pending_rebuild_clans or cid in _user_stopped_clans:
        return
    asyncio.create_task(_delayed_rebuild_no_team(cid, region, reason))


async def _squad_retry_monitor():
    """Every 0.5s: detect stuck squads (not 4/4 online, waiting full squad, worker stopped)
    and rebuild fresh squad after 7s."""
    while True:
        try:
            await asyncio.sleep(0.5)
            _scan_unparsed_logs()
            now = time.time()
            for t in load_all_team_files():
                gid = str(t.get("group_id", ""))
                if not gid or gid in _retry_in_progress:
                    continue
                clan_id = str(t.get("clan_id") or "")
                region = str(t.get("region") or "IND").upper()
                if clan_id in _user_stopped_clans:
                    continue
                accounts = t.get("accounts", [])
                if not accounts:
                    continue
                created = float(t.get("created_at", 0) or 0)
                age = now - created
                conn = _team_connected_count(accounts)
                total = len(accounts)
                has_active = _team_any_active_match(accounts)

                if conn >= total:
                    _stuck_since.pop(gid, None)
                    _retry_logged.pop(gid, None)
                    continue
                if has_active:
                    _stuck_since.pop(gid, None)
                    continue
                if age < STUCK_GRACE_SECONDS:
                    continue
                if conn == 0 and age < 15.0:
                    continue

                if gid not in _stuck_since:
                    _stuck_since[gid] = now
                    if now - _retry_logged.get(gid, 0) >= 6.0:
                        bot_state.log(
                            f"[AUTO-RETRY] Team {gid} stuck ({conn}/{total} online) — retry in {int(RETRY_DELAY_SECONDS)}s",
                            "warning"
                        )
                        _retry_logged[gid] = now
                    continue

                if now - _stuck_since[gid] < RETRY_DELAY_SECONDS:
                    continue

                if not _retry_allowed(clan_id):
                    continue
                _retry_in_progress.add(gid)
                asyncio.create_task(_abort_and_relaunch(gid, t, clan_id, region, reason=f"{conn}/{total} online"))
        except asyncio.CancelledError:
            return
        except Exception as e:
            bot_state.log(f"[AUTO-RETRY] Monitor error: {e}", "error")


# ==================== ACCOUNT WORKER & SQUAD COORDINATION ====================
async def run_account_worker(account_data: dict, auth_uid: str, region_override: Optional[str] = None,
                             clan_override: Optional[str] = None, group_id: str = "default"):
    uid_str = str(account_data["uid"])
    account_id = str(account_data.get("account_id") or uid_str)
    region = (region_override or account_data.get("region") or "IND").upper()

    bot_state.register_account(
        uid=uid_str,
        nickname=account_data.get("nickname", _generate_xirus_name()),
        region=region,
        level=account_data.get("level", 1),
        exp=account_data.get("exp", 0),
        likes=account_data.get("likes", 0),
        token=account_data.get("token"),
        auth_uid=auth_uid,
    )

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
    if not isinstance(key, (bytes, bytearray)) or len(key) != 16:
        key = AES_KEY
    if not isinstance(iv, (bytes, bytearray)) or len(iv) != 16:
        iv = AES_IV

    play_matches = []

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

            pkt = CGU_create_team(key, iv, region=region)
            if not writer.is_closing():
                writer.write(pkt)
                await writer.drain()

            await asyncio.sleep(TEAM_CREATE_WAIT)

            invite_targets = [int(p["account_id"]) for u, p in peers_copy.items()
                              if u != uid_str and str(p.get("account_id")).isdigit()]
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

            last_start_at = 0.0
            while not bot_state.is_paused(uid_str):
                if (time.time() - last_start_at) >= 3.0:
                    try:
                        rdy = ready_for_game(int(account_id), key, iv, region=region)
                        if not writer.is_closing():
                            writer.write(rdy)
                            await writer.drain()
                        await asyncio.sleep(0.15)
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
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(rip, server_port, family=socket.AF_INET), timeout=8.0)
        bot_state.register_writer(uid_str, writer)
        optimize_tcp_socket(writer.get_extra_info("socket"))

        tcp_online = await build_tcp_startup_packet(
            account_id=account_id,
            token=account_data.get("token") or "",
            server_time=account_data.get("server_time") or int(time.time()),
            key=key, iv=iv, region=region, typ="OnLine"
        )
        writer.write(bytes.fromhex(tcp_online))
        await writer.drain()

        ka = await send_keep_alive(region)
        if ka:
            writer.write(ka)
            await writer.drain()

        bot_state.log(f"[ONLINE] {uid_str} CONNECTED (Lv.{account_data.get('level', 2)} · {region})", "success")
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

        coord_task = asyncio.create_task(_team_coordinator(writer))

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

            if hex_data.startswith("05") and len(data) > 10:
                try:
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
                            token=token, udp_key=udp_key, match_code=match_code,
                            account_id=account_id, block_val=block_val,
                            server_ip=server_ip_port, region=region,
                            client_version="1.135.2",
                        )
                        match_index = await _inc_match(uid_str)
                        bot_state.increment_match_started()
                        bot_state.update_status(uid_str, "IN_MATCH", await _get_match_count(uid_str))

                        new_match = asyncio.create_task(play_game(
                            server_ip_port=server_ip_port, thunder=thunder, sharma=sharma,
                            udp_key=udp_key, match_code=match_code,
                            account_id=account_id, player_region=region,
                            client_version="1.135.2", key=key, iv=iv,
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


# ==================== LAUNCH TEAM ====================
async def _launch_team(region: str, clan_id: str, mode: str = "generate", accounts_input: Optional[list] = None, is_retry: bool = False):
    count = TEAM_BOTS
    async with _launch_lock:
        bot_state.creating = True
        bot_state.create_progress = []
        bot_state.create_meta = {
            "active": True, "step": 1, "done": 0, "total": count,
            "region": region, "clan_id": str(clan_id),
            "started_at": time.time(),
            "stage_text": f"Connecting to {region} guest service...",
        }
        _last_launch_cfg[str(clan_id)] = {"region": region, "mode": mode, "accounts_input": accounts_input or []}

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
            accounts = []

            if mode == "custom" and accounts_input:
                _prog(f"[XIRUS] Authenticating {len(accounts_input)} custom accounts...")
                for i, item in enumerate(accounts_input):
                    uid = str(item.get("uid", "")).strip()
                    pwd = str(item.get("password", "")).strip()
                    if not uid or not pwd:
                        continue
                    bot_state.create_meta["done"] = i
                    _prog(f"[{i+1}/{len(accounts_input)}] Logging in UID {uid}...")
                    try:
                        ad = await process_account_uid_pass(uid, pwd, region)
                        if ad and ad != "BANNED":
                            accounts.append({
                                "uid": str(ad.get("uid")),
                                "password": pwd,
                                "account_id": str(ad.get("account_id", uid)),
                                "name": ad.get("nickname", _generate_xirus_name()),
                                "jwt_token": ad.get("token"),
                                "server_url": ad.get("server_url"),
                                "functional_addrs": ad.get("functional_addrs") or "202.81.106.94:39698",
                                "informational_addrs": ad.get("informational_addrs") or "202.81.106.13:39800",
                                "server_time": ad.get("server_time"),
                                "aes_ak": ad.get("aes_ak"),
                                "iv_i": ad.get("iv_i"),
                                "level": ad.get("level", 2),
                                "exp": ad.get("exp", 48),
                                "access_token": ad.get("access_token", ""),
                            })
                        elif ad == "BANNED":
                            _prog(f"[BANNED] {uid}")
                        else:
                            _prog(f"[ERR] Login failed for {uid}")
                    except Exception as e:
                        _prog(f"[ERR] {uid}: {e}")
                if not accounts:
                    _prog("[ERR] No accounts could be authenticated — retry in 7s")
                    _schedule_retry_for_no_team(clan_id, region, "custom login failed")
                    return
            else:
                _prog(f"[XIRUS] Generating {count} guest accounts for {region}...")
                bot_state.create_meta["step"] = 2
                loop = asyncio.get_running_loop()
                styled_names = [_generate_xirus_name() for _ in range(count)]
                _prog(f"[XIRUS] Sample guest name: {styled_names[0]}")

                async def _gen_batch(n_gen, prefix_list):
                    async def _gen_one(styled_prefix, idx):
                        try:
                            def _cb(msg):
                                try:
                                    bot_state.create_progress.append(msg)
                                    bot_state.create_meta["stage_text"] = str(msg)
                                    bot_state.log(msg, "info")
                                except Exception:
                                    pass
                            res = await loop.run_in_executor(
                                None,
                                lambda p=styled_prefix: AccountGenerator.generate_batch(
                                    count=1, region=region, prefix=p,
                                    active_mode=True, callback=_cb
                                )
                            )
                            return res or []
                        except Exception as e:
                            _prog(f"[ERR] Bot {idx+1} gen failed: {e}")
                            return []

                    results = await asyncio.gather(
                        *(_gen_one(p, i) for i, p in enumerate(prefix_list[:n_gen])),
                        return_exceptions=True
                    )
                    out = []
                    for r in results:
                        if isinstance(r, list):
                            out.extend(r)
                    return out

                generated = await _gen_batch(count, styled_names)
                valid = []
                seen_uids = set()
                for a in generated:
                    uid_a = str(a.get("uid") or "").strip()
                    tok_a = a.get("jwt_token") or a.get("token")
                    if uid_a and tok_a and uid_a not in seen_uids:
                        seen_uids.add(uid_a)
                        valid.append(a)

                # Try to fill missing up to 4
                for _round in range(3):
                    missing = count - len(valid)
                    if missing <= 0:
                        break
                    _prog(f"[XIRUS] Generating {missing} extra valid accounts...")
                    extra_prefixes = [_generate_xirus_name() for _ in range(missing)]
                    extra = await _gen_batch(missing, extra_prefixes)
                    for a in extra:
                        uid_a = str(a.get("uid") or "").strip()
                        tok_a = a.get("jwt_token") or a.get("token")
                        if uid_a and tok_a and uid_a not in seen_uids:
                            seen_uids.add(uid_a)
                            valid.append(a)
                            if len(valid) >= count:
                                break

                if not valid:
                    _prog("[ERR] Account generation failed — retry in 7s")
                    _schedule_retry_for_no_team(clan_id, region, "generation failed")
                    return

                for i, a in enumerate(valid[:count]):
                    styled = _generate_xirus_name()
                    a["name"] = styled
                    accounts.append({
                        "uid": str(a["uid"]),
                        "password": str(a["password"]),
                        "account_id": str(a.get("account_id", "")),
                        "name": str(a.get("name", styled)),
                        "jwt_token": str(a.get("jwt_token") or a.get("token") or ""),
                        "server_url": _normalize_server_url(a.get("server_url"), region),
                        "functional_addrs": str(a.get("functional_addrs") or "202.81.106.94:39698"),
                        "informational_addrs": str(a.get("informational_addrs") or "202.81.106.13:39800"),
                        "server_time": int(a.get("server_time") or time.time()),
                        "aes_ak": a.get("aes_ak", ""),
                        "iv_i": a.get("iv_i", ""),
                        "level": int(a.get("level", 2) or 2),
                        "exp": int(a.get("exp", 48) or 48),
                        "access_token": a.get("access_token", ""),
                    })

            # Store start_matches_played for delta glory tracking (for custom/reused accounts)
            for a in accounts:
                u = str(a.get("uid") or "")
                live = bot_state.get_account(u)
                a["start_matches_played"] = int(live.get("matches_played", 0) or 0) if live else 0

            bot_state.create_meta["done"] = len(accounts)
            bot_state.create_meta["step"] = 3
            bot_state.create_meta["stage_text"] = f"Preparing group for clan {clan_id}..."

            # Pre-join clan BEFORE saving team (avoid worker duplicate join error)
            cid_str = str(clan_id or "").strip()
            joined_ok_flags = []
            if cid_str and cid_str.isdigit():
                bot_state.guild_join_feedback[cid_str] = {"ok": 0, "fail": 0, "errors": [], "updated_at": time.time()}
                _prog(f"[CLAN] Joining Guild {cid_str} ({region}) for {len(accounts)} bots...")

                async def _pre_join_one(idx_b, acc):
                    uid_s = str(acc["uid"])
                    tok_val = acc.get("jwt_token") or acc.get("token")
                    if not tok_val:
                        return False
                    await asyncio.sleep(idx_b * 0.3)
                    ok_j, err_j = await join_clan(
                        tok_val, cid_str, region=region,
                        server_url=acc.get("server_url"),
                        server_time=int(acc.get("server_time") or time.time()),
                    )
                    if ok_j:
                        return True
                    err_up = str(err_j or "").upper()
                    if "ALREADY_IN" in err_up or "ALREADY_APPLY" in err_up:
                        return True
                    # If stuck in another clan, try leaving then join again
                    if "OTHER_CLAN" in err_up or not ok_j:
                        _prog(f"   [CLAN] Trying leave+rejoin for {uid_s}...")
                        try:
                            await leave_clan(tok_val, region=region,
                                             server_url=acc.get("server_url"),
                                             server_time=int(acc.get("server_time") or time.time()))
                        except Exception:
                            pass
                        await asyncio.sleep(0.4)
                        ok2, err2 = await join_clan(
                            tok_val, cid_str, region=region,
                            server_url=acc.get("server_url"),
                            server_time=int(acc.get("server_time") or time.time()),
                        )
                        if ok2:
                            return True
                        bot_state.record_join_feedback(cid_str, False, str(err2 or err_j or ""))
                        _prog(f"   [CLAN WARN] {uid_s} -> {err2 or err_j}")
                        return False
                    return False

                results = await asyncio.gather(*[_pre_join_one(i, a) for i, a in enumerate(accounts)], return_exceptions=True)
                joined_ok_flags = [bool(r) for r in results]

                # In generate mode, replace accounts that failed clan join (e.g., stuck in another clan)
                if mode != "custom":
                    for i, ok_flag in enumerate(joined_ok_flags):
                        if not ok_flag:
                            uid_bad = accounts[i].get("uid")
                            _prog(f"   [CLAN] Replacing account {uid_bad} (could not join guild)")
                            accounts[i]["_bad_join"] = True
                    if any(a.get("_bad_join") for a in accounts):
                        bad_count = sum(1 for a in accounts if a.get("_bad_join"))
                        _prog(f"[XIRUS] Regenerating {bad_count} replacement account(s)...")
                        # Generate replacements
                        repl_prefixes = [_generate_xirus_name() for _ in range(bad_count)]
                        loop = asyncio.get_running_loop()
                        repl_gen = []
                        for p in repl_prefixes:
                            try:
                                res = await loop.run_in_executor(
                                    None,
                                    lambda pp=p: AccountGenerator.generate_batch(
                                        count=1, region=region, prefix=pp, active_mode=True, callback=_prog
                                    )
                                )
                                if res:
                                    repl_gen.extend(res)
                            except Exception:
                                pass
                        new_good = []
                        for a in repl_gen:
                            uid_a = str(a.get("uid") or "").strip()
                            tok_a = a.get("jwt_token") or a.get("token")
                            if not uid_a or not tok_a:
                                continue
                            styled = _generate_xirus_name()
                            a["name"] = styled
                            acc_obj = {
                                "uid": str(a["uid"]),
                                "password": str(a["password"]),
                                "account_id": str(a.get("account_id", "")),
                                "name": str(a.get("name", styled)),
                                "jwt_token": str(a.get("jwt_token") or a.get("token") or ""),
                                "server_url": _normalize_server_url(a.get("server_url"), region),
                                "functional_addrs": str(a.get("functional_addrs") or "202.81.106.94:39698"),
                                "informational_addrs": str(a.get("informational_addrs") or "202.81.106.13:39800"),
                                "server_time": int(a.get("server_time") or time.time()),
                                "aes_ak": a.get("aes_ak", ""),
                                "iv_i": a.get("iv_i", ""),
                                "level": int(a.get("level", 2) or 2),
                                "exp": int(a.get("exp", 48) or 48),
                                "access_token": a.get("access_token", ""),
                                "start_matches_played": 0,
                            }
                            # Pre-join replacement
                            try:
                                ok_r, err_r = await join_clan(
                                    acc_obj["jwt_token"], cid_str, region=region,
                                    server_url=acc_obj["server_url"],
                                    server_time=acc_obj["server_time"],
                                )
                            except Exception:
                                ok_r, err_r = False, "exception"
                            if ok_r:
                                new_good.append(acc_obj)
                                bot_state.record_join_feedback(cid_str, True)
                                _prog(f"   [CLAN OK] Replacement {acc_obj['uid']} joined Guild {cid_str}")
                            if len(new_good) >= bad_count:
                                break
                        # Replace bad accounts
                        new_accounts = []
                        repl_idx = 0
                        for a in accounts:
                            if a.get("_bad_join"):
                                if repl_idx < len(new_good):
                                    new_accounts.append(new_good[repl_idx])
                                    repl_idx += 1
                            else:
                                a.pop("_bad_join", None)
                                new_accounts.append(a)
                        accounts = new_accounts

            if mode != "custom" and len(accounts) < count:
                _prog(f"[ERR] Incomplete squad ({len(accounts)}/{count}) — retry in 7s")
                _schedule_retry_for_no_team(clan_id, region, "incomplete squad")
                return

            gid = save_team_file(clan_id, region, accounts)
            _prog(f"[XIRUS] Team saved: {gid} ({len(accounts)} bots)")

            # Pre-seed token cache
            pool_cached_entries = []
            for a in accounts:
                uid_s = str(a["uid"])
                tok_val = a.get("jwt_token") or a.get("token")
                if not tok_val:
                    continue
                ak_val = a.get("aes_ak")
                if isinstance(ak_val, str) and ak_val:
                    try:
                        ak_val = bytes.fromhex(ak_val)
                    except Exception:
                        ak_val = AES_KEY
                elif not isinstance(ak_val, (bytes, bytearray)):
                    ak_val = AES_KEY
                iv_val = a.get("iv_i")
                if isinstance(iv_val, str) and iv_val:
                    try:
                        iv_val = bytes.fromhex(iv_val)
                    except Exception:
                        iv_val = AES_IV
                elif not isinstance(iv_val, (bytes, bytearray)):
                    iv_val = AES_IV
                st_val = int(a.get("server_time") or time.time())
                entry = {
                    "uid": uid_s,
                    "password": str(a["password"]),
                    "account_id": str(a.get("account_id") or uid_s),
                    "nickname": str(a.get("name") or a.get("nickname") or _generate_xirus_name()),
                    "region": region,
                    "level": int(a.get("level", 2) or 2),
                    "exp": int(a.get("exp", 48) or 48),
                    "likes": 0,
                    "token": tok_val,
                    "server_url": _normalize_server_url(a.get("server_url"), region),
                    "functional_addrs": a.get("functional_addrs") or "202.81.106.94:39698",
                    "informational_addrs": a.get("informational_addrs") or "202.81.106.13:39800",
                    "access_token": a.get("access_token", ""),
                    "auth_type": "guest",
                    "auth_uid": uid_s,
                    "auth_password": str(a["password"]),
                    "release_version": "OB56",
                    "client_version": "1.135.2",
                    "aes_ak": ak_val, "iv_i": iv_val,
                    "server_time": st_val,
                }
                try:
                    _existing_c = br_engine.cache_get(uid_s) or {}
                except Exception:
                    _existing_c = {}
                if not entry.get("access_token") and isinstance(_existing_c, dict) and _existing_c.get("access_token"):
                    entry["access_token"] = _existing_c["access_token"]
                if entry.get("access_token"):
                    try:
                        br_engine.cache_set(uid_s, entry)
                    except Exception:
                        pass
                pool_cached_entries.append(entry)

            # Launch workers
            _prog(f"[XIRUS] Launching {len(accounts)} BR Glory bot workers...")
            pool_accounts = []
            for i, a in enumerate(accounts):
                uid_s = str(a["uid"])
                acc_id_s = str(a.get("account_id") or uid_s)
                nick_s = str(a.get("name") or a.get("nickname") or _generate_xirus_name())
                lvl_i = int(a.get("level", 2) or 2)
                exp_i = int(a.get("exp", 48) or 48)
                tok_s = a.get("jwt_token") or a.get("token")
                bot_state.register_account(
                    uid=acc_id_s, nickname=nick_s, region=region,
                    level=lvl_i, exp=exp_i, likes=0, token=tok_s,
                    auth_uid=uid_s, group_id=gid, clan_id=str(clan_id),
                )
                bot_state.update_status(acc_id_s, "CONNECTING", 0)
                pool_accounts.append({
                    "uid": uid_s, "account_id": acc_id_s,
                    "password": str(a["password"]), "nickname": nick_s,
                    "level": lvl_i, "exp": exp_i, "token": tok_s,
                })
                if not getattr(squad_pool, "_started", False):
                    task = asyncio.create_task(br_engine.account_loop_guest(
                        uid_s, a["password"],
                        region_override=region, clan_override="",
                        group_id=gid
                    ))
                    bot_state.account_workers[uid_s] = task
                    _prog(f"   [OK] Bot worker {i+1}/{len(accounts)} active (UID: {a['uid']})")

            if getattr(squad_pool, "_started", False) and pool_accounts:
                try:
                    # Pass empty clan_id to avoid duplicate join (already pre-joined above)
                    wid = squad_pool.start_squad(gid, "", region, pool_accounts, pool_cached_entries)
                    _prog(f"   [OK] Squad #{gid} ({len(pool_accounts)} bots) assigned to CPU core worker #{wid}")
                except Exception as e:
                    _prog(f"   [WARN] Pool start failed: {e} — fallback to direct workers")
                    for a in accounts:
                        uid_s = str(a["uid"])
                        task = asyncio.create_task(br_engine.account_loop_guest(
                            uid_s, a["password"],
                            region_override=region, clan_override="",
                            group_id=gid
                        ))
                        bot_state.account_workers[uid_s] = task

            bot_state.create_meta["stage_text"] = f"Group ready · {len(accounts)}/{count} bots live!"
            bot_state.record_launch(str(clan_id), len(accounts), region)
            _prog(f"[READY] All {len(accounts)} XIRUS BR Rank Glory bots active & matchmaking!")

            if cid_str and cid_str.isdigit():
                try:
                    asyncio.create_task(fetch_clan_info_live(cid_str, region=region, force=True))
                except Exception:
                    pass
            return accounts

        except Exception as e:
            _prog(f"[ERR] Error during squad creation: {e}")
            traceback.print_exc()
            if mode != "custom":
                _schedule_retry_for_no_team(clan_id, region, f"exception: {e}")
            return []
        finally:
            bot_state.creating = False
            bot_state.create_meta["active"] = False
            bot_state.create_meta["clan_id"] = ""


# ==================== WEB HANDLERS ====================
async def serve_index(request):
    path = os.path.join(TEMPLATES_DIR, "index.html")
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return aiohttp.web.Response(text=f.read(), content_type="text/html", charset="utf-8")
    return aiohttp.web.Response(
        text="<h1>XIRUS MODZ</h1><p>templates/index.html not found</p>",
        content_type="text/html"
    )


async def api_ping(request):
    return aiohttp.web.json_response({"pong": True, "app": BRAND, "version": "OB56"})


async def api_state(request):
    _scan_unparsed_logs()
    teams_raw = load_all_team_files()
    teams = []
    team_total_gained = 0
    derived_matches = 0
    for idx, t in enumerate(teams_raw):
        try:
            ts = _build_team_state(t, idx + 1)
            teams.append(ts)
            team_total_gained += int(ts.get("gained_glory", 0) or 0)
            derived_matches += int(ts.get("matches_played", 0) or 0)
        except Exception as e:
            bot_state.log(f"[STATE] Team build error: {e}", "error")

    file_glory = _read_glory_file()
    global_diff = max(0, file_glory - int(bot_state.started_glory or 0))
    log_fallback = bot_state.parsed_match_closed if (team_total_gained == 0 and bot_state.parsed_glory_gained == 0) else 0
    summary_gained = max(
        team_total_gained,
        int(bot_state.total_gained_glory or 0),
        int(bot_state.parsed_glory_gained or 0),
        global_diff,
        log_fallback
    )

    total_matches_val = max(
        int(bot_state.total_matches or 0),
        int(bot_state.parsed_match_closed or 0),
        derived_matches
    )

    return aiohttp.web.json_response({
        "ok": True,
        "summary": {"total_gained_glory": summary_gained},
        "teams": teams,
        "max_teams": bot_state.max_concurrent_guilds,
        "creating": bot_state.creating,
        "create_meta": bot_state.create_meta,
        "create_progress": bot_state.create_progress[-40:],
        "logs": bot_state.logs[-150:],
        "instance_id": _INSTANCE_ID,
        "total_accounts": len(bot_state.accounts),
        "total_online": sum(
            1 for a in bot_state.accounts.values()
            if not a.get("is_paused") and any(k in str(a.get("status", "")).upper()
                                              for k in ("ONLINE", "IN_MATCH", "SEARCHING", "IN_TEAM", "CONNECTING", "JOINING"))
        ),
        "total_matches": total_matches_val,
        "total_matches_started": bot_state.matches_started,
        "total_active_matches": sum(int(a.get("active_matches", 0) or 0) for a in bot_state.accounts.values()),
    })


async def api_launch(request):
    try:
        body = await request.json()
    except Exception:
        return aiohttp.web.json_response({"ok": False, "error": "Invalid JSON"}, status=400)

    guild_id = str(body.get("guild_id") or "").strip()
    region = str(body.get("region") or "IND").strip().upper()
    mode = str(body.get("mode") or "generate").strip().lower()
    accounts_input = body.get("accounts") or []

    if not guild_id or not guild_id.isdigit():
        return aiohttp.web.json_response({"ok": False, "error": "Invalid guild ID (digits only)"})

    if bot_state.creating:
        return aiohttp.web.json_response({"ok": False, "error": "Another launch is already in progress"})

    current_teams = len(load_all_team_files())
    if current_teams >= bot_state.max_concurrent_guilds:
        return aiohttp.web.json_response({
            "ok": False,
            "error": f"Max concurrent teams reached ({current_teams}/{bot_state.max_concurrent_guilds}). Stop an existing team first.",
        })

    if mode == "custom":
        if not accounts_input or not isinstance(accounts_input, list):
            return aiohttp.web.json_response({"ok": False, "error": "accounts[] required for custom mode"})
        for item in accounts_input:
            if not isinstance(item, dict) or not item.get("uid") or not item.get("password"):
                return aiohttp.web.json_response({"ok": False, "error": "Each account needs uid and password"})

    _user_stopped_clans.discard(str(guild_id))
    _stuck_since.pop(str(guild_id), None)
    asyncio.create_task(_launch_team(region, guild_id, mode, accounts_input))
    return aiohttp.web.json_response({
        "ok": True,
        "message": f"Launching team for Guild {guild_id}...",
    })


async def api_team_action(request):
    try:
        body = await request.json()
    except Exception:
        return aiohttp.web.json_response({"ok": False, "error": "Invalid JSON"}, status=400)

    group_id = str(body.get("group_id") or "").strip()
    action = str(body.get("action") or "").strip().lower()

    if not group_id:
        return aiohttp.web.json_response({"ok": False, "error": "group_id required"})

    target = None
    for t in load_all_team_files():
        if str(t.get("group_id") or "") == group_id:
            target = t
            break
    if not target:
        return aiohttp.web.json_response({"ok": False, "error": f"Team {group_id} not found"})

    accounts = target.get("accounts", [])
    clan_id = str(target.get("clan_id") or "")
    region = str(target.get("region") or "IND").upper()

    try:
        if action == "stop":
            _user_stopped_clans.add(str(clan_id))
            _stuck_since.pop(group_id, None)
            _retry_in_progress.discard(group_id)
            await _abort_team_internal(group_id, target, clan_id, region)
            bot_state.log(f"[TEAM {group_id}] Stopped and removed", "success")
            return aiohttp.web.json_response({"ok": True})

        if action == "toggle_pause":
            all_paused = all(
                bot_state.is_paused(str(a.get("uid") or a.get("account_id") or ""))
                for a in accounts
            ) if accounts else False
            new_state = not all_paused
            for a in accounts:
                uid_s = str(a.get("uid") or a.get("account_id") or "")
                if uid_s:
                    bot_state.toggle_pause(uid_s, new_state)
                    if getattr(squad_pool, "_started", False):
                        try:
                            squad_pool.pause_uid(uid_s, new_state)
                        except Exception:
                            pass
            update_team_file(group_id, is_paused=new_state)
            if new_state:
                _stuck_since.pop(group_id, None)
            bot_state.log(f"[TEAM {group_id}] {'Paused' if new_state else 'Resumed'}", "info")
            return aiohttp.web.json_response({"ok": True, "is_paused": new_state})

        if action == "restart":
            try:
                br_engine.cancel_matches_for_uid(group_id)
            except Exception:
                pass
            pool_accs = []
            for a in accounts:
                uid_s = str(a.get("uid") or "")
                acc_id = str(a.get("account_id") or "")
                pwd = str(a.get("password") or "")
                resolved = bot_state._resolve_uid(uid_s or acc_id)
                for k in {uid_s, acc_id, resolved, bot_state.game_to_auth_id.get(resolved)}:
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
                if uid_s and pwd:
                    pool_accs.append({
                        "uid": uid_s, "account_id": acc_id or uid_s,
                        "password": pwd,
                        "nickname": str(a.get("nickname") or a.get("name") or _generate_xirus_name()),
                        "level": int(a.get("level", 2) or 2),
                        "exp": int(a.get("exp", 48) or 48),
                        "token": a.get("jwt_token") or a.get("token"),
                    })
                    bot_state.update_status(resolved, "CONNECTING", 0)
            if getattr(squad_pool, "_started", False) and pool_accs:
                try:
                    squad_pool.restart_squad(group_id, "", region, pool_accs)
                except Exception as e:
                    bot_state.log(f"[TEAM {group_id}] Restart via pool failed: {e}", "warning")
                    for a in accounts:
                        uid_s = str(a.get("uid") or "")
                        pwd = str(a.get("password") or "")
                        if uid_s and pwd:
                            task = asyncio.create_task(br_engine.account_loop_guest(
                                uid_s, pwd, region_override=region,
                                clan_override="", group_id=group_id
                            ))
                            bot_state.account_workers[uid_s] = task
            else:
                for a in accounts:
                    uid_s = str(a.get("uid") or "")
                    pwd = str(a.get("password") or "")
                    if uid_s and pwd:
                        task = asyncio.create_task(br_engine.account_loop_guest(
                            uid_s, pwd, region_override=region,
                            clan_override="", group_id=group_id
                        ))
                        bot_state.account_workers[uid_s] = task
            _stuck_since.pop(group_id, None)
            bot_state.log(f"[TEAM {group_id}] Restarted", "success")
            return aiohttp.web.json_response({"ok": True})

        if action == "sync":
            await fetch_clan_info_live(clan_id, region=region, force=True)
            _seed_group_bot_baselines(clan_id, group_id, accounts)
            bot_state.log(f"[TEAM {group_id}] Synced clan info", "info")
            return aiohttp.web.json_response({"ok": True})

        return aiohttp.web.json_response({"ok": False, "error": f"Unknown action: {action}"})

    except Exception as e:
        bot_state.log(f"[TEAM {group_id}] Action '{action}' error: {e}", "error")
        return aiohttp.web.json_response({"ok": False, "error": str(e)})


async def api_logs_clear(request):
    bot_state.logs = []
    return aiohttp.web.json_response({"ok": True})


async def api_teams_compat(request):
    teams_raw = load_all_team_files()
    teams = [_build_team_state(t, i + 1) for i, t in enumerate(teams_raw)]
    return aiohttp.web.json_response({"ok": True, "teams": teams})


async def api_progress(request):
    return aiohttp.web.json_response({
        "creating": bot_state.creating,
        "create_meta": bot_state.create_meta,
        "create_progress": bot_state.create_progress[-50:],
    })


async def api_stats(request):
    accs = list(bot_state.accounts.values())
    online = sum(
        1 for a in accs
        if not a.get("is_paused")
        and any(k in str(a.get("status", "")).upper()
                for k in ("ONLINE", "IN_MATCH", "SEARCHING", "IN_TEAM", "JOINING", "CONNECTING"))
    )
    active_matches = sum(int(a.get("active_matches", 0) or 0) for a in accs)
    uptime = max(1, int(time.time() - bot_state.start_time))
    uptime_h = max(0.016, uptime / 3600.0)

    teams_raw = load_all_team_files()
    teams = [_build_team_state(t, i + 1) for i, t in enumerate(teams_raw)]
    team_total_gained = sum(int(t.get("gained_glory", 0) or 0) for t in teams)
    file_glory = _read_glory_file()
    global_diff = max(0, file_glory - int(bot_state.started_glory or 0))
    total_gained = max(team_total_gained, int(bot_state.total_gained_glory or 0),
                       int(bot_state.parsed_glory_gained or 0), global_diff)

    data = {
        "accounts": accs,
        "logs": bot_state.logs[-150:],
        "teams": teams,
        "total_accounts": len(accs),
        "total_online": online,
        "total_matches": max(int(bot_state.total_matches or 0), int(bot_state.parsed_match_closed or 0)),
        "total_matches_started": bot_state.matches_started,
        "total_active_matches": active_matches,
        "total_gained_exp": bot_state.total_exp_gained,
        "total_gained_glory": total_gained,
        "total_glory": total_gained,
        "uptime": uptime,
        "instance_id": _INSTANCE_ID,
        "max_concurrent_guilds": bot_state.max_concurrent_guilds,
        "exp_per_hour": int(bot_state.total_exp_gained / uptime_h),
        "matches_per_hour": int(bot_state.matches_started / uptime_h),
        "creating": bot_state.creating,
        "create_meta": bot_state.create_meta,
        "create_progress": bot_state.create_progress[-30:],
        "today": {
            "launched": bot_state.launches_today,
            "completed": bot_state.matches_completed_today,
            "matches_started": bot_state.matches_started_today,
        },
    }
    return aiohttp.web.Response(
        text=json.dumps(data, default=str, ensure_ascii=False),
        content_type="application/json",
        charset="utf-8"
    )


async def api_clan_info(request):
    clan_id = str(request.rel_url.query.get("clan_id", "")).strip()
    region = str(request.rel_url.query.get("region", "IND")).strip() or "IND"
    force = request.rel_url.query.get("refresh") in ("1", "true", "yes")
    data = await fetch_clan_info_live(clan_id, region=region, force=force)
    return aiohttp.web.json_response(data)


async def api_clan_members(request):
    clan_id = str(request.rel_url.query.get("clan_id") or request.rel_url.query.get("clanid") or "").strip()
    region = str(request.rel_url.query.get("region", "IND")).strip() or "IND"
    if not clan_id or not clan_id.isdigit():
        return aiohttp.web.json_response(
            {"ok": False, "success": False, "status_code": 400, "message": "clan_id query parameter required"},
            status=400
        )
    data = await fetch_clan_info_live(clan_id, region=region, force=True)
    members = list((data.get("member_details") or {}).values())
    if not members and data.get("member_glory"):
        members = [
            {"uid": int(k) if str(k).isdigit() else k,
             "weekly_glory": v,
             "total_glory": (data.get("member_total_glory") or {}).get(k, v)}
            for k, v in (data.get("member_glory") or {}).items()
        ]
    return aiohttp.web.json_response({
        "ok": True, "success": True,
        "clan_id": int(clan_id),
        "total_members": len(members),
        "bots_glory": int(data.get("bots_glory") or 0),
        "bots_gained": int(data.get("bots_gained") or 0),
        "members": members,
    })


async def api_guild_stop(request):
    try:
        body = await request.json()
    except Exception:
        return aiohttp.web.json_response({"ok": False, "error": "JSON body required"}, status=400)
    group_id = str(body.get("group_id") or "").strip()
    clan_id = str(body.get("clan_id") or body.get("guild_id") or "").strip()
    if not group_id and not clan_id:
        return aiohttp.web.json_response({"ok": False, "error": "group_id or clan_id required"}, status=400)

    if clan_id:
        _user_stopped_clans.add(str(clan_id))
    target_gids = []
    if group_id:
        target_gids.append(group_id)
    else:
        for t in load_all_team_files():
            if str(t.get("clan_id") or "") == clan_id:
                gid = str(t.get("group_id") or clan_id or "")
                if gid:
                    target_gids.append(gid)

    stopped = []
    for gid in target_gids:
        t = bot_state._timer_tasks.pop(str(gid), None)
        if t and not t.done():
            t.cancel()
        target = None
        for tt in load_all_team_files():
            if str(tt.get("group_id") or "") == gid:
                target = tt
                break
        if not target:
            continue
        _stuck_since.pop(gid, None)
        _retry_in_progress.discard(gid)
        await _abort_team_internal(gid, target, str(target.get("clan_id") or ""), str(target.get("region") or "IND"))
        stopped.append(gid)

    if stopped:
        bot_state.log(f"[STOP] Stopped groups: {stopped}", "success")
        return aiohttp.web.json_response({"ok": True, "stopped_groups": stopped})
    return aiohttp.web.json_response({"ok": False, "error": "Group or guild not found"})


async def api_guild_timers(request):
    return aiohttp.web.json_response({"ok": True, "timers": bot_state.group_timers})


# ==================== APP FACTORY ====================
def create_web_app():
    app = aiohttp.web.Application()

    if os.path.exists(ASSETS_DIR):
        app.router.add_static("/assets/", ASSETS_DIR, name="assets")

    # Public panel (no login)
    app.router.add_get("/", serve_index)
    app.router.add_get("/index", serve_index)
    app.router.add_get("/dashboard", serve_index)

    # Core API used by index.html
    app.router.add_get("/api/ping", api_ping)
    app.router.add_get("/api/state", api_state)
    app.router.add_get("/api/progress", api_progress)
    app.router.add_post("/api/launch", api_launch)
    app.router.add_post("/api/team/action", api_team_action)
    app.router.add_post("/api/logs/clear", api_logs_clear)

    # Compat endpoints
    app.router.add_get("/api/teams", api_teams_compat)
    app.router.add_get("/api/stats", api_stats)
    app.router.add_get("/api/clan/info", api_clan_info)
    app.router.add_get("/api/clan/members", api_clan_members)
    app.router.add_post("/api/guild/stop", api_guild_stop)
    app.router.add_get("/api/guild/timers", api_guild_timers)

    return app


# ==================== MAIN ====================
async def main():
    print_colored("=" * 58, Colors.MAGENTA)
    print_colored("            X I R U S   M O D Z                          ", Colors.MAGENTA)
    print_colored("     Battle Royale Auto Glory System · Public Panel       ", Colors.CYAN)
    print_colored("=" * 58, Colors.MAGENTA)

    br_engine.MAX_CONCURRENT_MATCHES = MAX_CONCURRENT_PER_MEMBER
    br_engine.MAX_TOTAL_MATCHES = MAX_CONCURRENT_MATCHES

    loop = asyncio.get_running_loop()

    try:
        ready_workers = squad_pool.start(
            loop, bot_state,
            {
                "max_concurrent_matches": br_engine.MAX_CONCURRENT_MATCHES,
                "max_total_matches": br_engine.MAX_TOTAL_MATCHES,
                "match_idle_timeout": getattr(br_engine, "MATCH_IDLE_TIMEOUT", MATCH_IDLE_TIMEOUT),
                "match_search_timeout": getattr(br_engine, "MATCH_SEARCH_TIMEOUT", 60.0),
                "token_cache_ttl": getattr(br_engine, "TOKEN_CACHE_TTL", TOKEN_CACHE_TTL),
            },
        )
        bot_state.log(f"[POOL] Worker pool online: {ready_workers} processes", "info")
    except Exception as e:
        bot_state.log(f"[POOL] Failed to start multi-core pool: {e}", "warning")
        bot_state.log("[POOL] Falling back to single-process mode", "warning")

    app = create_web_app()
    runner = aiohttp.web.AppRunner(app)
    await runner.setup()
    site = aiohttp.web.TCPSite(runner, WEB_HOST, WEB_PORT)
    await site.start()

    print_success(f"XIRUS MODZ Web Server Online -> http://localhost:{WEB_PORT}")
    print_info(f"Open the panel in your browser: http://localhost:{WEB_PORT}/")

    # Auto-retry monitor
    asyncio.create_task(_squad_retry_monitor())
    print_info(f"Auto-retry monitor active — stuck squads rebuild after {int(RETRY_DELAY_SECONDS)}s")

    # Autoload existing teams
    existing_teams = load_all_team_files()
    if existing_teams:
        print_info(f"Auto-loading {len(existing_teams)} active teams...")
        for team in existing_teams:
            gid = str(team.get("group_id", "default"))
            reg = str(team.get("region", "IND")).upper()
            clan = str(team.get("clan_id", ""))
            is_completed_group = (bot_state.group_timers.get(gid, {}).get("status") == "completed")
            pool_accs = []
            pool_cached = []
            for a in team.get("accounts", []):
                uid = str(a.get("uid"))
                pwd = str(a.get("password"))
                if not uid or not pwd:
                    continue
                ak_val = a.get("aes_ak")
                if isinstance(ak_val, str) and ak_val:
                    try:
                        ak_val = bytes.fromhex(ak_val)
                    except Exception:
                        ak_val = AES_KEY
                elif not isinstance(ak_val, (bytes, bytearray)):
                    ak_val = AES_KEY
                iv_val = a.get("iv_i")
                if isinstance(iv_val, str) and iv_val:
                    try:
                        iv_val = bytes.fromhex(iv_val)
                    except Exception:
                        iv_val = AES_IV
                elif not isinstance(iv_val, (bytes, bytearray)):
                    iv_val = AES_IV
                st_val = int(a.get("server_time") or time.time())
                tok_val = a.get("jwt_token") or a.get("token")
                cached_entry = {
                    "uid": uid, "password": pwd,
                    "account_id": str(a.get("account_id") or uid),
                    "nickname": str(a.get("nickname") or a.get("name") or _generate_xirus_name()),
                    "region": reg,
                    "level": int(a.get("level", 2) or 2),
                    "exp": int(a.get("exp", 48) or 48),
                    "likes": 0, "token": tok_val,
                    "server_url": _normalize_server_url(a.get("server_url"), reg),
                    "functional_addrs": a.get("functional_addrs") or "202.81.106.94:39698",
                    "informational_addrs": a.get("informational_addrs") or "202.81.106.13:39800",
                    "access_token": a.get("access_token", ""),
                    "auth_type": "guest", "auth_uid": uid, "auth_password": pwd,
                    "release_version": "OB56", "client_version": "1.135.2",
                    "aes_ak": ak_val, "iv_i": iv_val,
                    "server_time": st_val,
                }
                is_fresh = (time.time() - float(team.get("created_at") or 0)) < TOKEN_CACHE_TTL
                try:
                    _existing_c = br_engine.cache_get(uid) or {}
                except Exception:
                    _existing_c = {}
                if not cached_entry.get("access_token") and isinstance(_existing_c, dict) and _existing_c.get("access_token"):
                    cached_entry["access_token"] = _existing_c["access_token"]
                if tok_val and cached_entry.get("access_token") and is_fresh:
                    try:
                        br_engine.cache_set(uid, cached_entry)
                    except Exception:
                        pass
                    pool_cached.append(cached_entry)

                bot_state.register_account(
                    uid=str(cached_entry["account_id"]),
                    nickname=cached_entry["nickname"],
                    region=reg,
                    level=cached_entry["level"],
                    exp=cached_entry["exp"],
                    likes=0, token=tok_val,
                    auth_uid=uid, group_id=gid, clan_id=clan,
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
                if getattr(squad_pool, "_started", False):
                    try:
                        wid = squad_pool.start_squad(gid, "", reg, pool_accs, pool_cached)
                        print_success(f"Autoloaded team #{gid} ({len(pool_accs)} bots) -> Core worker #{wid} | Clan: {clan}")
                    except Exception as e:
                        print_warning(f"Autoload pool start failed for {gid}: {e}")
                        for a in pool_accs:
                            task = asyncio.create_task(br_engine.account_loop_guest(
                                a["uid"], a["password"],
                                region_override=reg, clan_override="", group_id=gid,
                            ))
                            bot_state.account_workers[a["uid"]] = task
                else:
                    for a in pool_accs:
                        task = asyncio.create_task(br_engine.account_loop_guest(
                            a["uid"], a["password"],
                            region_override=reg, clan_override="", group_id=gid,
                        ))
                        bot_state.account_workers[a["uid"]] = task
                    print_success(f"Autoloaded team #{gid} ({len(pool_accs)} bots) in single-process mode")

    try:
        while True:
            await asyncio.sleep(3600)
    finally:
        try:
            squad_pool.shutdown()
        except Exception:
            pass


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print_warning("XIRUS MODZ Web System stopped.")
