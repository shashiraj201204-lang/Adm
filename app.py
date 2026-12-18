# -*- coding: utf-8 -*-
# ==============================================================================
#  XIRUS MODZ — Battle Royale Auto Glory System
#  Brand: XIRUS MODZ | Mode: BR Rank Glory | Architecture: AIOHTTP Web
#  Public panel — no login required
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

# Existing engine modules (must exist in codebase)
import br_engine
from squad_pool import SquadWorkerPool
from guest_generator import AccountGenerator, build_login_and_data_payloads
from cluster_router import cluster_router

try:
    import infoClan_pb2
except Exception:
    infoClan_pb2 = None

# ==================== CONFIG ====================
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
WEB_HOST = "0.0.0.0"
WEB_PORT = int(os.environ.get("PORT", 25573))
_INSTANCE_ID = uuid.uuid4().hex[:12]
BRAND = "XIRUS MODZ"

TEAMS_DIR = os.path.join(CURRENT_DIR, "teams")
TEMPLATES_DIR = os.path.join(CURRENT_DIR, "")
ASSETS_DIR = os.path.join(CURRENT_DIR, "assets")
CLAN_HISTORY_FILE = os.path.join(CURRENT_DIR, "clan_history.json")
DEVICES_FILE = os.path.join(CURRENT_DIR, "devices.json")
TOKEN_CACHE_FILE = os.path.join(CURRENT_DIR, "token_cache.json")

os.makedirs(TEAMS_DIR, exist_ok=True)
os.makedirs(TEMPLATES_DIR, exist_ok=True)
os.makedirs(ASSETS_DIR, exist_ok=True)

BR_MODE_ID = 1
BR_MAP_ID = 1
TEAM_SIZE = 4
TEAM_BOTS = 4
MAX_CONCURRENT_PER_MEMBER = 250
MAX_CONCURRENT_SQUAD = 1
MAX_CONCURRENT_MATCHES = 2000
TOKEN_CACHE_TTL = 21600


# ==================== AES KEYS (same obfuscated unwrap as original) ====================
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

HEX_KEY = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"

REGION_CLIENT_URLS = {
    "IND": "https://clientbp.freefireind.in",
    "BR": "https://client.us.freefiremobile.com",
    "US": "https://client.us.freefiremobile.com",
    "NA": "https://client.us.freefiremobile.com",
    "SAC": "https://client.us.freefiremobile.com",
    "SG": "https://client.us.freefiremobile.com",
}


def _default_client_url(region="IND"):
    return REGION_CLIENT_URLS.get(str(region or "IND").upper(), "https://clientbp.ppmainecoonghj.com")


def _normalize_server_url(url, region="IND"):
    reg = str(region or "IND").upper()
    u = str(url or "").strip().rstrip("/")
    if reg == "IND":
        if not u or "client.ind.freefiremobile.com" in u or "ppmainecoonghj.com" in u:
            return "https://clientbp.freefireind.in"
    return u or _default_client_url(reg)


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


def print_colored(text, color=Colors.WHITE):
    print(f"{color}{text}{Colors.RESET}", flush=True)


def print_success(t): print_colored(f"[XIRUS OK] {t}", Colors.GREEN)
def print_error(t):   print_colored(f"[XIRUS ERR] {t}", Colors.RED)
def print_warning(t): print_colored(f"[XIRUS WARN] {t}", Colors.YELLOW)
def print_info(t):    print_colored(f"[XIRUS INFO] {t}", Colors.CYAN)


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
        self.start_time = time.time()
        self.paused: set = set()
        self.total_matches = 0
        self.matches_started = 0
        self.total_exp_gained = 0
        self.total_gained_glory = 0
        self.creating = False
        self.create_progress: List[str] = []
        self.create_meta: Dict[str, Any] = {
            "active": False, "step": 0, "done": 0, "total": 4,
            "region": "IND", "clan_id": "", "started_at": 0.0,
            "stage_text": "Idle",
        }
        self.group_timers: Dict[str, dict] = {}
        self.max_concurrent_guilds: int = int(os.environ.get("MAX_CONCURRENT_GUILDS", "3"))
        self.guild_queue: List[dict] = []
        self._queue_lock = asyncio.Lock()
        self._timer_tasks: Dict[str, asyncio.Task] = {}
        self.on_match_complete_cb = None
        self.guild_join_feedback: Dict[str, dict] = {}
        self.launch_requests: List[dict] = []
        self.request_logs: List[dict] = []
        self.day_key = datetime.now().strftime("%Y-%m-%d")
        self.launches_today = 0
        self.matches_completed_today = 0
        self.matches_started_today = 0
        self._api_key_lock = asyncio.Lock()

    def log(self, msg, level="info"):
        try:
            text = str(msg)
            t = datetime.now().strftime("%H:%M:%S")
            self.logs.append({"t": time.time(), "time": t, "message": text, "level": level})
            if len(self.logs) > 500:
                self.logs = self.logs[-500:]
            lvl = (level or "info").lower()
            color = Colors.CYAN if lvl == "info" else (Colors.GREEN if lvl in ("success", "ok") else (Colors.RED if lvl == "error" else Colors.YELLOW))
            print_colored(f"[{t}] [XIRUS-{lvl.upper()}] {text}", color)
        except Exception:
            pass

    def _resolve_uid(self, uid):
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

    def get_account(self, uid):
        if not uid:
            return {}
        return self.accounts.get(self._resolve_uid(uid), {})

    def register_account(self, uid, nickname, region="IND", level=2, exp=48, likes=0,
                         token=None, auth_uid=None, group_id=None, clan_id=None):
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
            "matches_played": existing.get("matches", 0),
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
        self.matches_started += 1
        self.matches_started_today += 1

    def is_paused(self, uid):
        s = str(uid)
        key = self._resolve_uid(s)
        alt = self.game_to_auth_id.get(key)
        return (s in self.paused) or (key in self.paused) or (bool(alt) and alt in self.paused)

    def toggle_pause(self, uid, state=None):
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

    def record_launch(self, guild_id, count, region):
        self.launches_today += 1
        self.log(f"[LAUNCH] Guild {guild_id} ({count} bots, {region})", "success")

    def record_join_feedback(self, clan_id, ok, err="", reset=False):
        cid = str(clan_id or "").strip()
        if not cid or not cid.isdigit():
            return
        if reset or cid not in self.guild_join_feedback:
            self.guild_join_feedback[cid] = {"ok": 0, "fail": 0, "errors": [], "updated_at": time.time()}
        rec = self.guild_join_feedback[cid]
        rec["updated_at"] = time.time()
        if ok:
            rec["ok"] = int(rec.get("ok", 0)) + 1
        else:
            rec["fail"] = int(rec.get("fail", 0)) + 1
            err_clean = str(err or "").strip()
            if err_clean and err_clean not in rec["errors"]:
                rec["errors"].append(err_clean)

    def record_request(self, method, path, source, status, duration_ms):
        self.request_logs.append({
            "t": time.time(), "time": datetime.now().strftime("%H:%M:%S"),
            "method": method, "path": path, "source": source,
            "status": int(status), "duration_ms": int(duration_ms),
        })
        if len(self.request_logs) > 400:
            self.request_logs = self.request_logs[-400:]


bot_state = BotState()
br_engine.set_bot_state(bot_state)
squad_pool = SquadWorkerPool()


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
_clan_history_memo = None
_clan_history_time = 0.0


def _load_clan_history():
    global _clan_history_memo, _clan_history_time
    now = time.time()
    if _clan_history_memo is not None and (now - _clan_history_time) < 5.0:
        return _clan_history_memo
    data = load_json_file(CLAN_HISTORY_FILE, {})
    _clan_history_memo = data if isinstance(data, dict) else {}
    _clan_history_time = now
    return _clan_history_memo


def _save_clan_history(data):
    global _clan_history_memo, _clan_history_time
    _clan_history_memo = data
    _clan_history_time = time.time()
    save_json_file(CLAN_HISTORY_FILE, data)


# ==================== TEAM FILES ====================
def _next_unique_group_id(clan_id):
    base = str(clan_id).strip()
    if not os.path.exists(os.path.join(TEAMS_DIR, f"group_{base}.json")) and not any(
        f.startswith(f"group_{base}_") and f.endswith(".json") for f in os.listdir(TEAMS_DIR)
    ):
        return base
    idx = 2
    while os.path.exists(os.path.join(TEAMS_DIR, f"group_{base}_{idx}.json")):
        idx += 1
    return f"{base}_{idx}"


def save_team_file(clan_id, region, accounts, group_id=None):
    gid = str(group_id).strip() if group_id else _next_unique_group_id(str(clan_id))
    path = os.path.join(TEAMS_DIR, f"group_{gid}.json")
    data = {
        "clan_id": str(clan_id), "region": str(region).upper(),
        "group_id": gid, "created_at": time.time(),
        "accounts": accounts, "is_paused": False, "status": "CONNECTING",
    }
    save_json_file(path, data)
    return gid


def load_all_team_files():
    teams = []
    if not os.path.exists(TEAMS_DIR):
        return teams
    for f in os.listdir(TEAMS_DIR):
        if f.startswith("group_") and f.endswith(".json"):
            try:
                with open(os.path.join(TEAMS_DIR, f), "r", encoding="utf-8") as fp:
                    d = json.load(fp)
                if isinstance(d, dict) and d.get("accounts"):
                    teams.append(d)
            except Exception:
                pass
    return teams


def delete_team_file(group_id):
    path = os.path.join(TEAMS_DIR, f"group_{group_id}.json")
    if os.path.exists(path):
        try:
            os.remove(path)
            return True
        except Exception:
            pass
    return False


def update_team_file(group_id, **kwargs):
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


# ==================== PROTOBUF HELPERS ====================
def _encode_varint(n):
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


def _decode_varint(data, offset):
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


def _create_proto(fields):
    buf = bytearray()
    for fn, value in fields.items():
        fn = int(fn)
        if isinstance(value, int):
            buf.extend(_encode_varint((fn << 3) | 0))
            buf.extend(_encode_varint(value))
        elif isinstance(value, str):
            enc = value.encode("utf-8")
            buf.extend(_encode_varint((fn << 3) | 2))
            buf.extend(_encode_varint(len(enc)))
            buf.extend(enc)
        elif isinstance(value, (bytes, bytearray)):
            buf.extend(_encode_varint((fn << 3) | 2))
            buf.extend(_encode_varint(len(value)))
            buf.extend(value)
        elif isinstance(value, dict):
            sub = _create_proto(value)
            buf.extend(_encode_varint((fn << 3) | 2))
            buf.extend(_encode_varint(len(sub)))
            buf.extend(sub)
    return bytes(buf)


def _create_clan_payload(clan_id):
    try:
        raw = _encode_varint(0x08) + _encode_varint(int(clan_id))
        return AES.new(AES_KEY, AES.MODE_CBC, AES_IV).encrypt(pad(raw, AES.block_size))
    except Exception:
        return None


def decode_protobuf_dict(data):
    result = {}
    offset = 0
    while offset < len(data):
        tag, offset = _decode_varint(data, offset)
        if tag is None:
            break
        wt = tag & 0x07
        fn = str(tag >> 3)
        if wt == 0:
            val, offset = _decode_varint(data, offset)
            result[fn] = {"type": "int", "data": val}
        elif wt == 2:
            ln, offset = _decode_varint(data, offset)
            if ln is None or offset + ln > len(data):
                break
            val = data[offset:offset + ln]
            offset += ln
            try:
                result[fn] = {"type": "str", "data": val.decode("utf-8")}
            except Exception:
                result[fn] = {"type": "bytes", "data": val}
        else:
            break
    return result


# ==================== TEAM/GLORY HELPERS ====================
def _bot_candidate_ids(acc, live=None):
    auid = str(acc.get("uid") or "").strip()
    aid = str(acc.get("account_id") or "").strip()
    l_aid = str((live or {}).get("account_id") or "").strip()
    l_uid = str((live or {}).get("uid") or "").strip()
    mapped = str(bot_state.auth_to_game_id.get(auid) or "").strip() if auid else ""
    out = []
    for x in (aid, l_aid, l_uid, mapped, auid):
        if x and x != "0" and x not in out:
            out.append(x)
    return out


def _seed_group_bot_baselines(clan_id, group_id, accounts):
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


def _get_team_glory_data(gid, cid, accounts):
    hist = _load_clan_history()
    ch = hist.get(cid, {})
    w_map = ch.get("member_glory", {}) or {}
    t_map = ch.get("member_total_glory", {}) or {}
    d_map = ch.get("member_details", {}) or {}
    baselines = ch.get("group_bot_baselines", {}).get(gid, {}) or {}
    bots = []
    total_before = 0
    total_now = 0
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
        if matched_id:
            det = d_map.get(matched_id) or {}
            now_w = int(det.get("weekly_glory") if det.get("weekly_glory") is not None else (w_map.get(matched_id) or 0))
            now_t = int(det.get("total_glory") if det.get("total_glory") is not None else (t_map.get(matched_id) or 0))
        else:
            now_w = 0
            now_t = 0
        now = now_w if now_w > 0 else now_t
        gained = max(0, now - before)
        st = str(live.get("status", "CONNECTING")).upper()
        bots.append({
            "uid": str(live.get("uid") or aid or auid),
            "auth_uid": auid,
            "nickname": live.get("nickname") or acc.get("nickname") or f"Bot_{auid[-4:]}",
            "status": st,
            "active_matches": int(live.get("active_matches", 0) or 0),
            "matches_played": int(live.get("matches_played", live.get("matches", 0)) or 0),
            "before_glory": before,
            "now_glory": now,
            "gained_glory": gained,
        })
        total_before += before
        total_now += now
    return bots, total_before, total_now, max(0, total_now - total_before)


def _build_team_state(team_data, team_slot):
    gid = str(team_data.get("group_id", ""))
    cid = str(team_data.get("clan_id", ""))
    reg = str(team_data.get("region", "IND")).upper()
    hist = _load_clan_history()
    ch = hist.get(cid, {})
    clan_name = ""
    try:
        cached = _clan_info_cache.get(cid, {})
        clan_name = cached.get("data", {}).get("clan_name") or ch.get("last_info", {}).get("clan_name") or ""
    except Exception:
        pass
    if not clan_name:
        clan_name = f"Guild {cid}"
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
        active_matches = max(active_matches, b.get("active_matches", 0))
        matches_played = max(matches_played, b.get("matches_played", 0))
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
    is_paused = team_data.get("is_paused", False) or all_paused
    return {
        "group_id": gid, "clan_id": cid, "clan_name": clan_name,
        "region": reg, "status": status, "is_paused": is_paused,
        "team_slot": team_slot,
        "before_glory": total_before, "now_glory": total_now, "gained_glory": total_gained,
        "alive_bots": alive, "total_bots": len(bots),
        "active_matches": active_matches, "matches_played": matches_played,
        "bots": bots,
    }


# ==================== CLAN INFO FETCH ====================
_clan_info_cache: Dict[str, dict] = {}
_CLAN_CACHE_TTL = 8.0


def _pick_clan_auth(region="IND"):
    candidates = []
    for t in load_all_team_files():
        treg = str(t.get("region") or "").upper()
        tcat = t.get("created_at")
        for a in t.get("accounts", []):
            tok = a.get("jwt_token") or a.get("token")
            if tok:
                candidates.append((0 if treg == region else 3, str(tok), treg,
                                   str(a.get("server_url") or ""), a.get("server_time"), tcat))
    for a in bot_state.accounts.values():
        tok = a.get("token")
        if tok:
            candidates.append((2, str(tok), str(a.get("region") or "").upper(),
                               "", a.get("updated_at"), a.get("updated_at")))
    try:
        for uid, entry in (getattr(br_engine, "_token_cache", {}) or {}).items():
            if isinstance(entry, dict):
                tok = entry.get("token")
                if tok:
                    candidates.append((3, str(tok), str(entry.get("region") or "").upper(),
                                       str(entry.get("server_url") or ""),
                                       entry.get("server_time"), entry.get("cached_at")))
    except Exception:
        pass
    candidates.sort(key=lambda x: (x[0], 0 if x[2] == region else 1))
    for prio, tok, ireg, isrv, st, ca in candidates:
        eff_reg = ireg or region
        eff_url = _normalize_server_url(isrv or _default_client_url(eff_reg), eff_reg)
        return tok, eff_url
    return "", _default_client_url(region)


def _fix_clan_nickname(raw):
    if not isinstance(raw, str):
        return str(raw) if raw else ""
    try:
        return raw.encode("latin-1").decode("utf-8", "replace")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return raw


def _extract_member_glory_maps(raw_bytes):
    weekly_map = {}
    total_map = {}
    details_map = {}
    if not raw_bytes or len(raw_bytes) < 4:
        return weekly_map, total_map, details_map
    body = raw_bytes
    if body[:2] == b"\x1f\x8b":
        try:
            body = gzip.decompress(body)
        except OSError:
            pass
    if infoClan_pb2 is not None:
        for off in (0, 64, 48, 32, 16):
            if len(body) <= off + 3:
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
                            details_map[muid] = {
                                "uid": muid,
                                "nickname": _fix_clan_nickname(getattr(m.basicInfo, "nickname", "")),
                                "weekly_glory": wg, "total_glory": tg,
                                "level": int(getattr(m.basicInfo, "level", 0) or 0),
                            }
                    if weekly_map:
                        return weekly_map, total_map, details_map
            except Exception:
                pass
    return weekly_map, total_map, details_map


def _extract_guild_main_info(raw_bytes, cid, default_region):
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
                }
                m_map = {}
                for m in getattr(resp_pb, "members", []) or []:
                    muid = str(getattr(m.basicInfo, "uid", 0) or 0)
                    if muid and muid != "0":
                        m_map[muid] = int(getattr(m, "weeklyActivity", 0) or getattr(m, "contribution", 0) or getattr(m, "totalActivity", 0) or 0)
                return info, m_map
        except Exception:
            pass
    return None


async def fetch_clan_info_live(clan_id, region="IND", force=False):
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
    info_res = {}
    member_glory_map = {}
    member_total_map = {}
    member_details_map = {}
    sync_ok = False
    tok, base_url = _pick_clan_auth(region)
    if tok and base_url:
        try:
            hdrs = {
                "User-Agent": "UnityPlayer/2022.3.47f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
                "Accept": "*/*", "Accept-Encoding": "deflate, gzip",
                "Authorization": f"Bearer {tok}",
                "Content-Type": "application/x-www-form-urlencoded",
                "X-GA": "v1 1", "X-GA-SV": str(int(now)),
                "ReleaseVersion": "OB56", "X-Unity-Version": "2022.3.47f1",
                "Host": base_url.replace("https://", "").replace("http://", "").split("/")[0],
            }
            if infoClan_pb2 is not None:
                req_msg = infoClan_pb2.GuildReq()
                req_msg.guildId = int(cid)
                req_msg.garena = 1
                payload_main = AES.new(AES_KEY, AES.MODE_CBC, AES_IV).encrypt(
                    pad(req_msg.SerializeToString(), AES.block_size))
            else:
                payload_main = _create_clan_payload(cid) or b""
            payload_members = AES.new(AES_KEY, AES.MODE_CBC, AES_IV).encrypt(
                pad(_create_proto({1: int(cid)}), AES.block_size))
            async with httpx.AsyncClient(verify=False, timeout=10.0) as client:
                try:
                    r = await client.post(f"{base_url}/GetClanMainPageInfo", headers=hdrs, content=payload_main)
                    if r.status_code == 200 and r.content and len(r.content) >= 10:
                        parsed = _extract_guild_main_info(r.content, cid, region)
                        if parsed:
                            info_res, m_map = parsed
                            for k, v in m_map.items():
                                member_glory_map.setdefault(k, v)
                            sync_ok = True
                except Exception:
                    pass
                try:
                    rm = await client.post(f"{base_url}/GetClanMembers", headers=hdrs, content=payload_members)
                    if rm.status_code == 200 and rm.content and len(rm.content) >= 4:
                        w_map, t_map, d_map = _extract_member_glory_maps(rm.content)
                        if w_map or d_map:
                            member_glory_map.update(w_map)
                            member_total_map.update(t_map)
                            member_details_map.update(d_map)
                            sync_ok = True
                except Exception:
                    pass
        except Exception as e:
            bot_state.log(f"[CLAN] Fetch error for {cid}: {e}", "warning")
    if sync_ok:
        ch["last_sync_ok"] = True
        ch["last_sync_at"] = int(now)
    if member_glory_map:
        ch["member_glory"] = member_glory_map
    if member_total_map:
        ch["member_total_glory"] = member_total_map
    if member_details_map:
        ch["member_details"] = member_details_map
    cur_t = int(info_res.get("total_glory", 0) or 0)
    cur_w = int(info_res.get("weekly_glory", 0) or 0)
    if sync_ok and (cur_t > 0 or cur_w > 0):
        if not ch.get("initial_total_glory") and cur_t > 0:
            ch["initial_total_glory"] = cur_t
        if not ch.get("initial_weekly_glory") and cur_w > 0:
            ch["initial_weekly_glory"] = cur_w
    if info_res:
        ch["last_info"] = info_res
    hist[cid] = ch
    _save_clan_history(hist)
    out = {
        "ok": True, **info_res,
        "member_glory": ch.get("member_glory", {}),
        "member_total_glory": ch.get("member_total_glory", {}),
        "member_details": ch.get("member_details", {}),
        "sync_ok": sync_ok or ch.get("last_sync_ok", False),
    }
    _clan_info_cache[cid] = {"ts": now, "data": out}
    return out


# ==================== LOGIN / AUTH ====================
_APP_HTTP_CLIENT: Optional[httpx.AsyncClient] = None


def _get_app_http_client():
    global _APP_HTTP_CLIENT
    if _APP_HTTP_CLIENT is None:
        lim = httpx.Limits(max_connections=60, max_keepalive_connections=20)
        try:
            tr = httpx.AsyncHTTPTransport(verify=False, retries=1)
            _APP_HTTP_CLIENT = httpx.AsyncClient(timeout=8.0, verify=False, limits=lim, transport=tr)
        except Exception:
            _APP_HTTP_CLIENT = httpx.AsyncClient(timeout=8.0, verify=False, limits=lim)
    return _APP_HTTP_CLIENT


def _get_device_for_uid(uid):
    devs = load_json_file(DEVICES_FILE, {})
    if not isinstance(devs, dict):
        devs = {}
    k = str(uid)
    if k in devs and isinstance(devs[k], dict) and devs[k].get("unique_device_id"):
        return devs[k]
    nd = {
        "unique_device_id": f"Google|{uuid.uuid4()}",
        "client_ip": random.choice([
            f"103.{random.randint(4,15)}.{random.randint(0,255)}.{random.randint(1,254)}",
            f"27.{random.randint(123,147)}.{random.randint(0,255)}.{random.randint(1,254)}",
            f"202.{random.randint(134,140)}.{random.randint(0,255)}.{random.randint(1,254)}",
        ]),
    }
    devs[k] = nd
    save_json_file(DEVICES_FILE, devs)
    return nd


def _extract_raw_key_iv(resp_bytes, offset=0):
    try:
        buf = resp_bytes[offset:]
        pos = 0
        raw_fields = {}
        while pos < len(buf):
            tag, pos = _decode_varint(buf, pos)
            if tag is None:
                break
            fn, wt = tag >> 3, tag & 7
            if wt == 0:
                _, pos = _decode_varint(buf, pos)
            elif wt == 2:
                ln, pos = _decode_varint(buf, pos)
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


async def gl_major_login(payload, login_url, release_version):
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
                low = resp_bytes.decode("latin1", errors="ignore").lower()
                if any(w in low for w in ("protection bypass", "suspended", "account banned")):
                    return "BANNED"
                best, best_score, best_off = None, -1, 0
                for off in [0, 64, 48, 32, 80, 16, 128, 8, 96, 60, 56, 40, 24, 20]:
                    if off >= len(resp_bytes):
                        continue
                    cb = resp_bytes[off:]
                    cand = decode_protobuf_dict(cb)
                    if not cand:
                        continue
                    keys = set(cand.keys())
                    has_jwt = ("8" in keys)
                    has_url = ("10" in keys)
                    if not has_jwt:
                        st = cand.get("2", {}).get("data") if isinstance(cand.get("2"), dict) else cand.get("2")
                        msg = cand.get("5", {}).get("data") if isinstance(cand.get("5"), dict) else cand.get("5")
                        if st in _BAN_STATUS or (msg and any(w in str(msg).lower() for w in _BAN_WORDS)):
                            return "BANNED"
                    score = len(cand) + (100 if has_jwt else 0) + (50 if has_url else 0)
                    if score > best_score:
                        best, best_score, best_off = cand, score, off
                    if has_jwt and has_url:
                        break
                if best:
                    ak, iv = _extract_raw_key_iv(resp_bytes, best_off)
                    best["__AES_AK__"] = ak
                    best["__IV_I__"] = iv
                return best
    except Exception:
        return None


async def gl_get_login_data(payload, jwt_token, server_url, release_version):
    base = (server_url or "https://clientbp.ppmainecoonghj.com").rstrip("/")
    url = f"{base}/GetLoginData"
    host = base.replace("https://", "").replace("http://", "").split("/")[0] or "clientbp.ppmainecoonghj.com"
    hdrs = {
        "Host": host,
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


async def process_account_uid_pass(uid, password, region_override=None):
    """Full login for custom (user-provided) accounts."""
    # Try existing cache first
    try:
        be_cached = br_engine.cache_get(str(uid))
        if be_cached:
            return be_cached
    except Exception:
        pass

    region = (region_override or "IND").upper()

    # Also check team files for already-logged-in accounts
    for t in load_all_team_files():
        for a in t.get("accounts", []):
            if str(a.get("uid")) == str(uid) and a.get("jwt_token"):
                return {
                    "uid": str(uid),
                    "password": password,
                    "account_id": str(a.get("account_id") or uid),
                    "nickname": a.get("name") or f"Bot_{str(uid)[-4:]}",
                    "region": region,
                    "level": int(a.get("level", 2) or 2),
                    "exp": int(a.get("exp", 48) or 48),
                    "likes": 0,
                    "token": a["jwt_token"],
                    "server_url": a.get("server_url") or _default_client_url(region),
                    "functional_addrs": a.get("functional_addrs") or "202.81.106.94:39698",
                    "informational_addrs": a.get("informational_addrs") or "202.81.106.13:39800",
                    "access_token": a.get("access_token", ""),
                    "aes_ak": a.get("aes_ak") or AES_KEY,
                    "iv_i": a.get("iv_i") or AES_IV,
                    "server_time": int(a.get("server_time") or time.time()),
                }

    release_v, app_version, login_url = "OB56", "1.135.2", "https://loginbp.ppmainecoonghj.com/"
    _BAN_CODES = {1013, 1014, 1015, 10013, 10014, 10015, 4026531857}
    _BAN_WORDS = ("ban", "suspend", "frozen", "freeze", "terminated", "blocked", "disabled", "restricted")

    try:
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
        open_id = access_token = None
        platform = 4
        for attempt in range(3):
            try:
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
            except Exception:
                pass
            await asyncio.sleep(0.4)
        if not (open_id and access_token):
            return None
        dev = _get_device_for_uid(str(uid))
        major_payload, login_payload = build_login_and_data_payloads(
            access_token, open_id, platform, app_version,
            region=region,
            client_ip=dev.get("client_ip"),
            device_id=dev.get("unique_device_id")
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

        nickname = _gf(4) or f"Bot_{str(uid)[-4:]}"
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


# ==================== LAUNCH LOGIC ====================
async def _launch_team(guild_id, region, mode, accounts_input):
    """Handles both 'generate' and 'custom' launch modes."""
    bot_state.creating = True
    bot_state.create_progress = []
    bot_state.create_meta = {
        "active": True, "step": 1, "done": 0, "total": TEAM_BOTS,
        "region": region, "clan_id": guild_id,
        "started_at": time.time(), "stage_text": "Starting...",
    }

    def _prog(msg):
        bot_state.create_progress.append(msg)
        bot_state.create_meta["stage_text"] = str(msg)
        bot_state.log(msg, "info")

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
                            "name": ad.get("nickname", f"Bot_{uid[-4:]}"),
                            "jwt_token": ad.get("token"),
                            "server_url": ad.get("server_url"),
                            "functional_addrs": ad.get("functional_addrs"),
                            "informational_addrs": ad.get("informational_addrs"),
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
                _prog("[ERR] No accounts could be authenticated — aborting")
                return
        else:
            _prog(f"[XIRUS] Generating {TEAM_BOTS} guest accounts for {region}...")
            bot_state.create_meta["step"] = 2
            loop = asyncio.get_running_loop()
            generated = await loop.run_in_executor(
                None,
                lambda: AccountGenerator.generate_batch(
                    count=TEAM_BOTS, region=region,
                    prefix="XIRUS", active_mode=True, callback=_prog
                )
            )
            if not generated:
                _prog("[ERR] Account generation failed")
                return
            for a in generated:
                accounts.append({
                    "uid": str(a["uid"]),
                    "password": str(a["password"]),
                    "account_id": str(a.get("account_id", "")),
                    "name": str(a.get("name", "")),
                    "jwt_token": str(a.get("jwt_token") or a.get("token") or ""),
                    "server_url": _normalize_server_url(a.get("server_url"), region),
                    "functional_addrs": str(a.get("functional_addrs") or ""),
                    "informational_addrs": str(a.get("informational_addrs") or ""),
                    "server_time": int(a.get("server_time") or time.time()),
                    "aes_ak": a.get("aes_ak", ""),
                    "iv_i": a.get("iv_i", ""),
                    "level": int(a.get("level", 2) or 2),
                    "exp": int(a.get("exp", 48) or 48),
                    "access_token": a.get("access_token", ""),
                })

        bot_state.create_meta["done"] = len(accounts)
        bot_state.create_meta["step"] = 3
        _prog(f"[XIRUS] {len(accounts)} accounts ready. Saving team...")

        gid = save_team_file(guild_id, region, accounts)
        _prog(f"[XIRUS] Team saved: {gid}")

        # Populate br_engine cache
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
            entry = {
                "uid": uid_s,
                "password": str(a["password"]),
                "account_id": str(a.get("account_id") or uid_s),
                "nickname": str(a.get("name") or a.get("nickname") or f"Bot_{uid_s[-4:]}"),
                "region": region,
                "level": int(a.get("level", 2) or 2),
                "exp": int(a.get("exp", 48) or 48),
                "likes": 0,
                "token": tok_val,
                "server_url": _normalize_server_url(a.get("server_url"), region),
                "functional_addrs": a.get("functional_addrs") or ("202.81.106.94:39698" if region != "IND" else ""),
                "informational_addrs": a.get("informational_addrs") or ("202.81.106.13:39800" if region != "IND" else ""),
                "access_token": a.get("access_token", ""),
                "aes_ak": ak_val, "iv_i": iv_val,
                "server_time": int(a.get("server_time") or time.time()),
            }
            try:
                br_engine.cache_set(uid_s, entry)
            except Exception:
                pass

        _seed_group_bot_baselines(guild_id, gid, accounts)

        # Register accounts & start workers
        _prog(f"[XIRUS] Starting {len(accounts)} bot workers...")
        pool_accounts = []
        for i, a in enumerate(accounts):
            uid_s = str(a["uid"])
            acc_id_s = str(a.get("account_id") or uid_s)
            nick_s = str(a.get("name") or a.get("nickname") or f"Bot_{uid_s[-4:]}")
            lvl_i = int(a.get("level", 2) or 2)
            exp_i = int(a.get("exp", 48) or 48)
            tok_s = a.get("jwt_token") or a.get("token")
            bot_state.register_account(
                uid=acc_id_s, nickname=nick_s, region=region,
                level=lvl_i, exp=exp_i, likes=0, token=tok_s,
                auth_uid=uid_s, group_id=gid, clan_id=str(guild_id),
            )
            bot_state.update_status(acc_id_s, "CONNECTING", 0)
            pool_accounts.append({
                "uid": uid_s, "account_id": acc_id_s,
                "password": str(a["password"]), "nickname": nick_s,
                "level": lvl_i, "exp": exp_i, "token": tok_s,
            })

        if squad_pool._started and pool_accounts:
            wid = squad_pool.start_squad(gid, str(guild_id), region, pool_accounts, [])
            _prog(f"[XIRUS] Squad started on CPU core worker #{wid}")
        else:
            for a in accounts:
                uid_s = str(a["uid"])
                task = asyncio.create_task(br_engine.account_loop_guest(
                    uid_s, str(a["password"]),
                    region_override=region,
                    clan_override=str(guild_id),
                    group_id=gid,
                ))
                bot_state.account_workers[uid_s] = task

        bot_state.create_meta["stage_text"] = f"Team ready · {len(accounts)}/{TEAM_BOTS} bots live"
        bot_state.record_launch(guild_id, len(accounts), region)
        _prog(f"[XIRUS] Team launched successfully!")

        try:
            asyncio.create_task(fetch_clan_info_live(str(guild_id), region=region))
        except Exception:
            pass

    except Exception as e:
        _prog(f"[ERR] Launch failed: {e}")
        traceback.print_exc()
    finally:
        bot_state.creating = False
        bot_state.create_meta["active"] = False


# ==================== WEB HANDLERS ====================
async def serve_index(request):
    path = os.path.join("index.html")
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return aiohttp.web.Response(text=f.read(), content_type="text/html", charset="utf-8")
    return aiohttp.web.Response(text="<h1>XIRUS MODZ</h1><p>index.html not found</p>", content_type="text/html")


async def api_ping(request):
    return aiohttp.web.json_response({"pong": True, "app": "XIRUS MODZ", "version": "OB56"})


async def api_state(request):
    """Main polling endpoint for the Xirus Modz index.html."""
    teams_raw = load_all_team_files()
    teams = []
    total_gained = 0
    for idx, t in enumerate(teams_raw):
        team_state = _build_team_state(t, idx + 1)
        teams.append(team_state)
        total_gained += team_state.get("gained_glory", 0)
    return aiohttp.web.json_response({
        "ok": True,
        "summary": {"total_gained_glory": total_gained},
        "teams": teams,
        "max_teams": bot_state.max_concurrent_guilds,
        "creating": bot_state.creating,
        "create_meta": bot_state.create_meta,
        "logs": bot_state.logs[-100:],
    })


async def api_launch(request):
    """Launch a new team. Supports generate + custom modes."""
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

    # Concurrent limit check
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

    asyncio.create_task(_launch_team(guild_id, region, mode, accounts_input))
    return aiohttp.web.json_response({
        "ok": True,
        "message": f"Launching team for Guild {guild_id}...",
    })


async def api_team_action(request):
    """Pause / resume / restart / stop / sync actions on a team."""
    try:
        body = await request.json()
    except Exception:
        return aiohttp.web.json_response({"ok": False, "error": "Invalid JSON"}, status=400)

    group_id = str(body.get("group_id") or "").strip()
    action = str(body.get("action") or "").strip().lower()

    if not group_id:
        return aiohttp.web.json_response({"ok": False, "error": "group_id required"})

    # Find the team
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
            # Cancel all workers and matches
            try:
                squad_pool.stop_squad(group_id, accounts)
            except Exception:
                pass
            for a in accounts:
                uid_s = str(a.get("uid") or "")
                acc_id = str(a.get("account_id") or "")
                for k in {uid_s, acc_id,
                          bot_state.auth_to_game_id.get(uid_s),
                          bot_state.game_to_auth_id.get(acc_id)}:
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
            delete_team_file(group_id)
            _team_states.pop(group_id, None)
            bot_state.log(f"[TEAM {group_id}] Stopped and removed", "success")
            return aiohttp.web.json_response({"ok": True})

        if action == "toggle_pause":
            # Determine new state
            all_paused = all(
                bot_state.is_paused(str(a.get("uid") or a.get("account_id") or ""))
                for a in accounts
            ) if accounts else False
            new_state = not all_paused
            for a in accounts:
                uid_s = str(a.get("uid") or a.get("account_id") or "")
                if uid_s:
                    bot_state.toggle_pause(uid_s, new_state)
                    if squad_pool._started:
                        try:
                            squad_pool.pause_uid(uid_s, new_state)
                        except Exception:
                            pass
            update_team_file(group_id, is_paused=new_state)
            bot_state.log(f"[TEAM {group_id}] {'Paused' if new_state else 'Resumed'}", "info")
            return aiohttp.web.json_response({"ok": True, "is_paused": new_state})

        if action == "restart":
            # Cancel existing workers, start fresh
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
                        "nickname": str(a.get("nickname") or f"Bot_{uid_s[-4:]}"),
                        "level": int(a.get("level", 2) or 2),
                        "exp": int(a.get("exp", 48) or 48),
                        "token": a.get("jwt_token") or a.get("token"),
                    })
                    bot_state.update_status(resolved, "CONNECTING", 0)
            if squad_pool._started and pool_accs:
                try:
                    squad_pool.restart_squad(group_id, clan_id, region, pool_accs)
                except Exception as e:
                    bot_state.log(f"[TEAM {group_id}] Restart via pool failed: {e}", "warning")
                    for a in accounts:
                        uid_s = str(a.get("uid") or "")
                        pwd = str(a.get("password") or "")
                        if uid_s and pwd:
                            task = asyncio.create_task(br_engine.account_loop_guest(
                                uid_s, pwd, region_override=region,
                                clan_override=clan_id, group_id=group_id
                            ))
                            bot_state.account_workers[uid_s] = task
            else:
                for a in accounts:
                    uid_s = str(a.get("uid") or "")
                    pwd = str(a.get("password") or "")
                    if uid_s and pwd:
                        task = asyncio.create_task(br_engine.account_loop_guest(
                            uid_s, pwd, region_override=region,
                            clan_override=clan_id, group_id=group_id
                        ))
                        bot_state.account_workers[uid_s] = task
            bot_state.log(f"[TEAM {group_id}] Restarted", "success")
            return aiohttp.web.json_response({"ok": True})

        if action == "sync":
            # Refresh clan info + re-seed baselines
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
    """Compatibility endpoint — same shape as /api/state but just teams."""
    teams_raw = load_all_team_files()
    teams = [_build_team_state(t, i + 1) for i, t in enumerate(teams_raw)]
    return aiohttp.web.json_response({"ok": True, "teams": teams})


async def api_progress(request):
    return aiohttp.web.json_response({
        "creating": bot_state.creating,
        "create_meta": bot_state.create_meta,
        "create_progress": bot_state.create_progress[-50:],
    })


# ==================== APP FACTORY ====================
def create_web_app():
    app = aiohttp.web.Application()

    # Static
    if os.path.exists(ASSETS_DIR):
        app.router.add_static("/assets/", ASSETS_DIR, name="assets")

    # Main panel (no login)
    app.router.add_get("/", serve_index)
    app.router.add_get("/index", serve_index)
    app.router.add_get("/dashboard", serve_index)

    # Core API
    app.router.add_get("/api/ping", api_ping)
    app.router.add_get("/api/state", api_state)
    app.router.add_get("/api/progress", api_progress)
    app.router.add_post("/api/launch", api_launch)
    app.router.add_post("/api/team/action", api_team_action)
    app.router.add_post("/api/logs/clear", api_logs_clear)
    app.router.add_get("/api/teams", api_teams_compat)

    return app


# Global team state dict (referenced by stop handler)
_team_states: Dict[str, dict] = {}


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
                "match_idle_timeout": getattr(br_engine, "MATCH_IDLE_TIMEOUT", 25.0),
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

    # Autoload existing teams
    existing_teams = load_all_team_files()
    if existing_teams:
        print_info(f"Auto-loading {len(existing_teams)} active teams...")
        for team in existing_teams:
            gid = str(team.get("group_id", "default"))
            reg = str(team.get("region", "IND"))
            clan = str(team.get("clan_id", ""))
            pool_accs = []
            for a in team.get("accounts", []):
                uid = str(a.get("uid"))
                pwd = str(a.get("password"))
                if not uid or not pwd:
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
                tok_val = a.get("jwt_token") or a.get("token")
                cached_entry = {
                    "uid": uid, "password": pwd,
                    "account_id": str(a.get("account_id") or uid),
                    "nickname": str(a.get("nickname") or f"Bot_{uid[-4:]}"),
                    "region": reg,
                    "level": int(a.get("level", 2) or 2),
                    "exp": int(a.get("exp", 48) or 48),
                    "likes": 0, "token": tok_val,
                    "server_url": _normalize_server_url(a.get("server_url"), reg),
                    "functional_addrs": a.get("functional_addrs") or ("202.81.106.94:39698" if reg.upper() != "IND" else ""),
                    "informational_addrs": a.get("informational_addrs") or ("202.81.106.13:39800" if reg.upper() != "IND" else ""),
                    "access_token": a.get("access_token", ""),
                    "aes_ak": ak_val, "iv_i": iv_val,
                    "server_time": int(a.get("server_time") or time.time()),
                }
                if tok_val and cached_entry.get("access_token"):
                    try:
                        br_engine.cache_set(uid, cached_entry)
                    except Exception:
                        pass
                bot_state.register_account(
                    uid=str(cached_entry["account_id"]),
                    nickname=cached_entry["nickname"],
                    region=reg,
                    level=cached_entry["level"],
                    exp=cached_entry["exp"],
                    likes=0, token=tok_val,
                    auth_uid=uid, group_id=gid, clan_id=clan,
                )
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
            if pool_accs:
                if squad_pool._started:
                    try:
                        wid = squad_pool.start_squad(gid, clan, reg, pool_accs, [])
                        print_success(f"Autoloaded team #{gid} ({len(pool_accs)} bots) -> Core worker #{wid}")
                    except Exception as e:
                        print_warning(f"Autoload pool start failed for {gid}: {e}")
                else:
                    for a in pool_accs:
                        task = asyncio.create_task(br_engine.account_loop_guest(
                            a["uid"], a["password"],
                            region_override=reg, clan_override=clan, group_id=gid,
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