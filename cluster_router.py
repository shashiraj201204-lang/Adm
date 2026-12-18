# -*- coding: utf-8 -*-
"""Multi-server Cluster Router & Global Queue Dispatcher for Hardik Glory."""

import asyncio
import json
import os
import secrets
import time
from typing import Any, Dict, List, Optional, Tuple

import httpx

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
CLUSTER_NODES_FILE = os.path.join(CURRENT_DIR, "cluster_nodes.json")
CLUSTER_QUEUE_FILE = os.path.join(CURRENT_DIR, "cluster_queue.json")

_RESERVATION_TTL_SEC = 45.0
_NODE_STATUS_TTL_SEC = 3.0


def _atomic_write_json(path: str, data: Any) -> None:
    tmp = f"{path}.tmp.{os.getpid()}"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)


def _read_json(path: str, default: Any) -> Any:
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def _normalize_base_url(url: str) -> str:
    u = str(url or "").strip().rstrip("/")
    if u and not u.startswith(("http://", "https://")):
        u = "http://" + u
    return u


def _mask_key(k: str) -> str:
    s = str(k or "").strip()
    if len(s) <= 8:
        return "****"
    return f"{s[:6]}...{s[-4:]}"


def _derive_running_from_teams(teams: list, timers: Optional[dict] = None) -> Tuple[int, List[str]]:
    """Fallback counter when querying an older worker panel without running_guilds in /api/v1/info."""
    running_cids: List[str] = []
    seen = set()
    now = time.time()
    timers = timers or {}
    for t in (teams or []):
        cid = str(t.get("clan_id") or t.get("guild_id") or "").strip()
        gid = str(t.get("group_id") or cid).strip()
        if not cid or cid in seen:
            continue
        timer = timers.get(gid) or {}
        if timer.get("status") == "completed":
            continue
        dur = int(timer.get("duration_minutes") or 0) * 60
        started = float(timer.get("started_at") or 0)
        if timer.get("status") == "running" and (dur <= 0 or (now - started) < dur):
            seen.add(cid)
            running_cids.append(cid)
            continue
        # Otherwise treat present team without completed timer as active
        seen.add(cid)
        running_cids.append(cid)
    return len(running_cids), running_cids


def _is_remote_team_running(t: dict, acc_by_uid: Dict[str, dict], run_set: set) -> bool:
    cid = str(t.get("clan_id") or t.get("guild_id") or "")
    if cid and cid in run_set:
        return True
    if int(t.get("active_matches") or 0) > 0:
        return True
    bots = t.get("bots_live")
    if isinstance(bots, list) and bots:
        for b in bots:
            st = str(b.get("status") or "").upper()
            if not b.get("is_paused") and any(k in st for k in ("ONLINE", "IN_MATCH", "SEARCHING", "IN_TEAM", "JOINING", "CONNECTING")):
                return True
        return False
    for a in (t.get("accounts") or []):
        auid = str(a.get("uid") or "")
        gid = str(a.get("account_id") or auid)
        live = acc_by_uid.get(auid) or acc_by_uid.get(gid) or {}
        st = str(live.get("status") or "").upper()
        if st and not live.get("is_paused") and any(k in st for k in ("ONLINE", "IN_MATCH", "SEARCHING", "IN_TEAM", "JOINING", "CONNECTING")):
            return True
    return False


def _extract_remote_teams(node_id: str, node_name: str, base_url: str, data: dict, run_ids: List[str]) -> List[dict]:
    stats = data.get("stats") or {}
    clans_map = stats.get("clans") or {}
    acc_by_uid: Dict[str, dict] = {}
    for a in (stats.get("accounts") or []):
        for k in (a.get("uid"), a.get("auth_uid"), a.get("account_id")):
            if k:
                acc_by_uid[str(k)] = a
    run_set = {str(x) for x in (run_ids or []) if x}
    out: List[dict] = []
    for t in (data.get("teams") or []):
        if not isinstance(t, dict):
            continue
        cid = str(t.get("clan_id") or t.get("guild_id") or "")
        if not cid or not _is_remote_team_running(t, acc_by_uid, run_set):
            continue
        reg = str(t.get("region") or "BD").upper()
        cinfo = dict(t.get("clan_info") or clans_map.get(cid) or {})
        cinfo.setdefault("clan_id", cid)
        cinfo.setdefault("clan_name", str(t.get("clan_name") or f"Guild {cid}"))
        cinfo.setdefault("region", reg)

        bots_live = t.get("bots_live")
        if not isinstance(bots_live, list) or not bots_live:
            bots_live = []
            active_list, played_list = [], []
            alive = 0
            for a in (t.get("accounts") or []):
                auid = str(a.get("uid") or "")
                gid = str(a.get("account_id") or auid)
                live = acc_by_uid.get(auid) or acc_by_uid.get(gid) or {}
                st = str(live.get("status") or "ONLINE").upper()
                paused = bool(live.get("is_paused") or st == "PAUSED")
                am = int(live.get("active_matches") or 0)
                mp = int(live.get("matches_played") or live.get("matches") or 0)
                if not paused and any(k in st for k in ("ONLINE", "IN_MATCH", "SEARCHING", "IN_TEAM", "JOINING", "CONNECTING")):
                    alive += 1
                active_list.append(am)
                played_list.append(mp)
                bots_live.append({
                    "uid": str(live.get("uid") or gid),
                    "auth_uid": auid,
                    "nickname": live.get("nickname") or a.get("nickname") or f"SG_{auid[-4:]}",
                    "status": st,
                    "is_paused": paused,
                    "active_matches": am,
                    "matches_played": mp,
                    "level": int(live.get("level") or 2),
                    "clan_glory": int(live.get("clan_glory") or 0),
                    "in_guild": bool(live.get("clan_glory", 0) > 0),
                })
            act_m = max(active_list) if active_list else 0
            done_m = max(played_list) if played_list else 0
        else:
            alive = int(t.get("alive_bots") or sum(1 for b in bots_live if not b.get("is_paused")))
            act_m = int(t.get("active_matches") or 0)
            done_m = int(t.get("matches_played") or 0)

        out.append({
            "group_id": str(t.get("group_id") or cid),
            "clan_id": cid,
            "clan_name": str(cinfo.get("clan_name") or t.get("clan_name") or f"Guild {cid}"),
            "region": reg,
            "count": int(t.get("count") or len(bots_live) or 4),
            "alive_bots": alive,
            "active_matches": act_m,
            "matches_played": done_m,
            "group_glory": int(t.get("group_glory") or 0),
            "group_glory_gained": int(t.get("group_glory_gained") or 0),
            "uptime_seconds": int(t.get("uptime_seconds") or 1),
            "join_warning": t.get("join_warning") or cinfo.get("join_warning"),
            "clan_info": cinfo,
            "bots_live": bots_live,
            "_is_remote": True,
            "node_id": node_id,
            "node_name": node_name,
            "node_url": base_url,
        })
    return out


class ClusterRouter:
    """Manages unlimited worker panel nodes and distributes guild launches by free slot capacity."""

    def __init__(self) -> None:
        self._nodes_lock = asyncio.Lock()
        self._queue_lock = asyncio.Lock()
        self._route_lock = asyncio.Lock()
        self._reservations: Dict[str, List[float]] = {}
        self._status_cache: Dict[str, Tuple[float, dict]] = {}
        self._watcher_task: Optional[asyncio.Task] = None
        self._http: Optional[httpx.AsyncClient] = None
        self._last_peer_sync: float = 0.0
        self._peer_sync_inflight: bool = False

    def _client(self) -> httpx.AsyncClient:
        if self._http is None or self._http.is_closed:
            self._http = httpx.AsyncClient(
                timeout=httpx.Timeout(12.0, connect=6.0),
                limits=httpx.Limits(max_connections=80, max_keepalive_connections=20),
                verify=False,
            )
        return self._http

    async def close(self) -> None:
        if self._watcher_task and not self._watcher_task.done():
            self._watcher_task.cancel()
            try:
                await self._watcher_task
            except Exception:
                pass
        if self._http is not None and not self._http.is_closed:
            try:
                await self._http.aclose()
            except Exception:
                pass

    # -------------------- Node Registry --------------------
    def load_nodes(self) -> List[dict]:
        raw = _read_json(CLUSTER_NODES_FILE, [])
        if not isinstance(raw, list):
            return []
        out = []
        for item in raw:
            if isinstance(item, dict) and item.get("id") and item.get("base_url"):
                out.append(item)
        return out

    def save_nodes(self, nodes: List[dict]) -> None:
        _atomic_write_json(CLUSTER_NODES_FILE, nodes)

    def load_queue(self) -> List[dict]:
        raw = _read_json(CLUSTER_QUEUE_FILE, [])
        return raw if isinstance(raw, list) else []

    def save_queue(self, q: List[dict]) -> None:
        _atomic_write_json(CLUSTER_QUEUE_FILE, q)

    async def add_node(
        self,
        name: str,
        base_url: str,
        api_key: str,
        max_guilds: int = 0,
        enabled: bool = True,
    ) -> dict:
        clean_url = _normalize_base_url(base_url)
        clean_key = str(api_key or "").strip()
        if not clean_url:
            raise ValueError("Server URL is required")
        if not clean_key:
            raise ValueError("API Key is required")
        node = {
            "id": "node_" + secrets.token_hex(4),
            "name": str(name or "").strip() or clean_url.split("://")[-1],
            "base_url": clean_url,
            "api_key": clean_key,
            "max_guilds": max(0, int(max_guilds or 0)),
            "enabled": bool(enabled),
            "created_at": time.time(),
        }
        async with self._nodes_lock:
            nodes = self.load_nodes()
            nodes.append(node)
            self.save_nodes(nodes)
        self._status_cache.pop(node["id"], None)
        return node

    async def update_node(self, node_id: str, patch: dict) -> Optional[dict]:
        async with self._nodes_lock:
            nodes = self.load_nodes()
            target = None
            for n in nodes:
                if n.get("id") == node_id:
                    target = n
                    break
            if not target:
                return None
            if "name" in patch and str(patch["name"]).strip():
                target["name"] = str(patch["name"]).strip()[:60]
            if "base_url" in patch and str(patch["base_url"]).strip():
                target["base_url"] = _normalize_base_url(patch["base_url"])
            if "api_key" in patch and str(patch["api_key"]).strip():
                target["api_key"] = str(patch["api_key"]).strip()
            if "max_guilds" in patch:
                target["max_guilds"] = max(0, int(patch["max_guilds"] or 0))
            if "enabled" in patch:
                target["enabled"] = bool(patch["enabled"])
            self.save_nodes(nodes)
        self._status_cache.pop(node_id, None)
        return target

    async def delete_node(self, node_id: str) -> bool:
        async with self._nodes_lock:
            nodes = self.load_nodes()
            filtered = [n for n in nodes if n.get("id") != node_id]
            if len(filtered) == len(nodes):
                return False
            self.save_nodes(filtered)
        self._status_cache.pop(node_id, None)
        self._reservations.pop(node_id, None)
        return True

    async def merge_peers(self, peers: List[dict], self_urls: Optional[set] = None) -> int:
        """Add missing peer nodes received via authenticated mesh sync (never overrides own limits)."""
        if not peers:
            return 0
        skip = {_normalize_base_url(u).lower() for u in (self_urls or set()) if u}
        added = 0
        async with self._nodes_lock:
            nodes = self.load_nodes()
            existing_urls = {_normalize_base_url(n.get("base_url", "")).lower() for n in nodes}
            for p in peers:
                if not isinstance(p, dict):
                    continue
                burl = _normalize_base_url(p.get("base_url") or "")
                bkey = str(p.get("api_key") or "").strip()
                if not burl or not bkey:
                    continue
                low = burl.lower()
                if low in skip or low in existing_urls:
                    continue
                nodes.append({
                    "id": "node_" + secrets.token_hex(4),
                    "name": str(p.get("name") or burl.split("://")[-1]).strip()[:60],
                    "base_url": burl,
                    "api_key": bkey,
                    "max_guilds": 0,
                    "enabled": True,
                    "created_at": time.time(),
                })
                existing_urls.add(low)
                added += 1
            if added:
                self.save_nodes(nodes)
        return added

    async def _sync_peers_once(self, self_peer: Optional[dict] = None) -> None:
        try:
            nodes = self.load_nodes()
            enabled = [n for n in nodes if n.get("enabled", True) and n.get("base_url") and n.get("api_key")]
            if not enabled:
                return
            mesh: List[dict] = []
            seen_u = set()
            if isinstance(self_peer, dict) and self_peer.get("base_url") and self_peer.get("api_key"):
                su = _normalize_base_url(self_peer["base_url"])
                if su and su.lower() not in seen_u:
                    seen_u.add(su.lower())
                    mesh.append({
                        "name": str(self_peer.get("name") or su.split("://")[-1]),
                        "base_url": su,
                        "api_key": str(self_peer["api_key"]).strip(),
                    })
            for n in enabled:
                nu = _normalize_base_url(n["base_url"])
                if nu and nu.lower() not in seen_u:
                    seen_u.add(nu.lower())
                    mesh.append({
                        "name": str(n.get("name") or nu.split("://")[-1]),
                        "base_url": nu,
                        "api_key": str(n["api_key"]).strip(),
                    })
            if len(mesh) < 2:
                return

            async def _push(target_n: dict):
                tb = _normalize_base_url(target_n["base_url"])
                tk = str(target_n["api_key"]).strip()
                peers_for_target = [m for m in mesh if _normalize_base_url(m["base_url"]).lower() != tb.lower()]
                if not peers_for_target:
                    return
                try:
                    await self._client().post(
                        f"{tb}/api/v1/cluster/peers/sync",
                        headers={"X-API-Key": tk, "Content-Type": "application/json"},
                        json={"peers": peers_for_target},
                    )
                except Exception:
                    pass

            await asyncio.gather(*(_push(n) for n in enabled), return_exceptions=True)
        finally:
            self._peer_sync_inflight = False

    def schedule_peer_mesh_sync(self, self_peer: Optional[dict] = None, force: bool = False) -> None:
        now = time.time()
        if self._peer_sync_inflight or (not force and (now - self._last_peer_sync) < 20.0):
            return
        self._last_peer_sync = now
        self._peer_sync_inflight = True
        try:
            asyncio.create_task(self._sync_peers_once(self_peer))
        except Exception:
            self._peer_sync_inflight = False

    # -------------------- Reservations --------------------
    def _active_reserved_count(self, node_id: str, running_guild_ids: Optional[List[str]] = None) -> int:
        now = time.time()
        running_set = {str(x) for x in (running_guild_ids or [])}
        lst = [
            (gid, ts) for (gid, ts) in self._reservations.get(node_id, [])
            if (now - ts) < _RESERVATION_TTL_SEC and gid not in running_set
        ]
        self._reservations[node_id] = lst
        return len({gid for gid, _ in lst})

    def _add_reservation(self, node_id: str, guild_id: str) -> float:
        ts = time.time()
        self._reservations.setdefault(node_id, []).append((str(guild_id), ts))
        return ts

    def _release_reservation(self, node_id: str, ts: float) -> None:
        lst = self._reservations.get(node_id)
        if lst:
            self._reservations[node_id] = [(g, t) for (g, t) in lst if t != ts]

    # -------------------- Node Health & Telemetry --------------------
    async def fetch_node_status(self, node: dict, force: bool = False) -> dict:
        nid = str(node["id"])
        now = time.time()
        cached = self._status_cache.get(nid)
        if not force and cached and (now - cached[0]) < _NODE_STATUS_TTL_SEC:
            snap = dict(cached[1])
            reserved = self._active_reserved_count(nid, snap.get("running_guild_ids"))
            eff_run = min(snap["max_guilds"], snap["reported_running"] + reserved) if snap["max_guilds"] > 0 else (snap["reported_running"] + reserved)
            snap["reserved"] = reserved
            snap["running_guilds"] = max(snap["reported_running"], eff_run)
            snap["free_slots"] = max(0, snap["max_guilds"] - snap["running_guilds"]) if snap["online"] else 0
            return snap

        base_url = _normalize_base_url(node.get("base_url", ""))
        api_key = str(node.get("api_key") or "").strip()
        override_max = int(node.get("max_guilds") or 0)
        snap = {
            "id": nid,
            "name": str(node.get("name") or base_url),
            "base_url": base_url,
            "api_key_masked": _mask_key(api_key),
            "enabled": bool(node.get("enabled", True)),
            "online": False,
            "error": "",
            "reported_running": 0,
            "running_guilds": 0,
            "max_guilds": override_max or 3,
            "remote_max_guilds": 3,
            "override_max_guilds": override_max,
            "queued": 0,
            "free_slots": 0,
            "reserved": 0,
            "running_guild_ids": [],
            "total_online": 0,
            "total_accounts": 0,
            "total_active_matches": 0,
            "api_key_remaining": None,
            "latency_ms": 0,
            "instance_id": "",
            "creating": False,
            "create_meta": None,
            "remote_teams": [],
        }
        if not snap["enabled"]:
            snap["error"] = "Disabled"
            self._status_cache[nid] = (now, dict(snap))
            return snap

        t0 = time.time()
        try:
            r = await self._client().get(
                f"{base_url}/api/v1/info",
                headers={"X-API-Key": api_key},
            )
            snap["latency_ms"] = int((time.time() - t0) * 1000)
            if r.status_code != 200:
                try:
                    err_j = r.json()
                    snap["error"] = str(err_j.get("error") or f"HTTP {r.status_code}")
                except Exception:
                    snap["error"] = f"HTTP {r.status_code}"
                self._status_cache[nid] = (now, dict(snap))
                return snap

            data = r.json()
            if not data.get("ok"):
                snap["error"] = str(data.get("error") or "Invalid response")
                self._status_cache[nid] = (now, dict(snap))
                return snap

            stats = data.get("stats") or {}
            teams = data.get("teams") or []
            key_info = data.get("api_key") or {}
            remote_max = int(
                data.get("max_concurrent_guilds")
                or stats.get("max_concurrent_guilds")
                or 3
            )
            if "running_guilds" in data:
                rep_running = int(data.get("running_guilds") or 0)
                run_ids = [str(x) for x in (data.get("running_guild_ids") or [])]
                if not run_ids and rep_running > 0:
                    _, run_ids = _derive_running_from_teams(teams)
            else:
                rep_running, run_ids = _derive_running_from_teams(teams)

            eff_max = override_max if override_max > 0 else max(1, remote_max)
            reserved = self._active_reserved_count(nid, run_ids)
            eff_running = rep_running + reserved

            snap["online"] = True
            snap["reported_running"] = rep_running
            snap["remote_max_guilds"] = remote_max
            snap["max_guilds"] = eff_max
            snap["reserved"] = reserved
            snap["running_guilds"] = eff_running
            snap["queued"] = int(data.get("queued") or 0)
            snap["free_slots"] = max(0, eff_max - eff_running)
            snap["running_guild_ids"] = run_ids
            snap["total_online"] = int(stats.get("total_online") or 0)
            snap["total_accounts"] = int(stats.get("total_accounts") or 0)
            snap["total_active_matches"] = int(stats.get("total_active_matches") or 0)
            snap["api_key_remaining"] = key_info.get("launches_remaining")
            snap["instance_id"] = str(data.get("instance_id") or stats.get("instance_id") or "")
            snap["creating"] = bool(stats.get("creating"))
            snap["create_meta"] = stats.get("create_meta") if snap["creating"] else None
            snap["remote_teams"] = _extract_remote_teams(nid, snap["name"], base_url, data, run_ids)
        except Exception as e:
            snap["latency_ms"] = int((time.time() - t0) * 1000)
            snap["error"] = str(e)[:120]

        self._status_cache[nid] = (now, dict(snap))
        return snap

    async def get_cluster_status(
        self,
        force: bool = False,
        include_secret_keys: bool = False,
        local_instance_id: str = "",
    ) -> dict:
        nodes = self.load_nodes()
        snaps = []
        if nodes:
            snaps = list(await asyncio.gather(*(self.fetch_node_status(n, force=force) for n in nodes)))
        if include_secret_keys:
            raw_by_id = {n["id"]: n for n in nodes}
            for s in snaps:
                s["api_key"] = raw_by_id.get(s["id"], {}).get("api_key", "")
        queue = self.load_queue()
        enabled_snaps = [s for s in snaps if s.get("enabled")]
        online_snaps = [s for s in enabled_snaps if s.get("online")]
        total_max = sum(int(s.get("max_guilds") or 0) for s in online_snaps)
        total_running = sum(int(s.get("running_guilds") or 0) for s in online_snaps)
        total_free = sum(int(s.get("free_slots") or 0) for s in online_snaps)

        remote_teams: List[dict] = []
        remote_creating: List[dict] = []
        for s in online_snaps:
            if local_instance_id and s.get("instance_id") and s.get("instance_id") == local_instance_id:
                continue
            remote_teams.extend(s.get("remote_teams") or [])
            if s.get("creating") and isinstance(s.get("create_meta"), dict):
                cm = dict(s["create_meta"])
                if cm.get("clan_id"):
                    remote_creating.append({
                        "node_id": s["id"],
                        "node_name": s["name"],
                        "node_url": s["base_url"],
                        **cm,
                    })

        return {
            "ok": True,
            "nodes": snaps,
            "node_count": len(snaps),
            "online_nodes": len(online_snaps),
            "total_max_guilds": total_max,
            "total_running_guilds": total_running,
            "total_free_slots": total_free,
            "cluster_queue": queue,
            "cluster_queue_length": len(queue),
            "remote_teams": remote_teams,
            "remote_creating": remote_creating,
        }

    # -------------------- Routing & Dispatch --------------------
    async def _forward_launch_to_node(self, node_snap: dict, node_cfg: dict, launch_body: dict) -> Tuple[bool, dict]:
        base_url = _normalize_base_url(node_cfg["base_url"])
        api_key = str(node_cfg["api_key"]).strip()
        try:
            r = await self._client().post(
                f"{base_url}/api/v1/launch",
                headers={"X-API-Key": api_key, "Content-Type": "application/json"},
                json=launch_body,
            )
            try:
                resp = r.json()
            except Exception:
                resp = {"ok": False, "error": f"HTTP {r.status_code}"}
            if r.status_code == 200 and resp.get("ok") and not resp.get("queued"):
                return True, resp
            if r.status_code == 200 and resp.get("queued"):
                return False, {"ok": False, "error": "Node reached concurrent limit", "remote_queued": True}
            return False, resp
        except Exception as e:
            return False, {"ok": False, "error": str(e)}

    async def cluster_launch(self, launch_body: dict, source: str = "api", target_node_id: Optional[str] = None) -> dict:
        """Route a guild launch to whichever node has free slots; queue globally if all are full."""
        async with self._route_lock:
            nodes = [n for n in self.load_nodes() if n.get("enabled", True)]
            if not nodes:
                return {"ok": False, "error": "No enabled cluster servers configured. Add servers in the Cluster Nodes tab."}

            if target_node_id:
                nodes = [n for n in nodes if n.get("id") == target_node_id]
                if not nodes:
                    return {"ok": False, "error": f"Target node {target_node_id} not found or disabled"}

            snaps = list(await asyncio.gather(*(self.fetch_node_status(n, force=True) for n in nodes)))
            cfg_by_id = {n["id"]: n for n in nodes}

            # Candidate nodes: online, API key not exhausted, and free_slots > 0
            candidates = [
                s for s in snaps
                if s.get("online")
                and s.get("free_slots", 0) > 0
                and (s.get("api_key_remaining") is None or int(s.get("api_key_remaining")) > 0)
            ]
            # Pick node with highest free_slots first, then fewest running guilds
            candidates.sort(
                key=lambda s: (
                    -int(s.get("free_slots") or 0),
                    int(s.get("running_guilds") or 0),
                    int(s.get("latency_ms") or 0),
                )
            )

            errors: List[str] = []
            req_gid = str(launch_body.get("guild_id") or "")
            for cand in candidates:
                nid = cand["id"]
                res_ts = self._add_reservation(nid, req_gid)
                ok, resp = await self._forward_launch_to_node(cand, cfg_by_id[nid], launch_body)
                if ok:
                    # Invalidate cache slightly so next poll picks up real running count cleanly
                    self._status_cache.pop(nid, None)
                    resp["routed_to"] = {
                        "node_id": nid,
                        "node_name": cand.get("name"),
                        "base_url": cand.get("base_url"),
                        "slots_after": f"{min(cand['max_guilds'], cand['running_guilds'] + 1)}/{cand['max_guilds']}",
                    }
                    resp["cluster_queued"] = False
                    return resp
                self._release_reservation(nid, res_ts)
                errors.append(f"{cand.get('name')}: {resp.get('error', 'failed')}")

            online_count = sum(1 for s in snaps if s.get("online"))
            if online_count == 0 and not target_node_id:
                return {
                    "ok": False,
                    "error": "All cluster servers are currently offline or unreachable.",
                    "node_errors": errors or [f"{s.get('name')}: {s.get('error')}" for s in snaps],
                }

            # No free slots right now -> enqueue into Global Cluster Queue
            entry = {
                "id": "cq_" + secrets.token_hex(5),
                "guild_id": str(launch_body.get("guild_id") or ""),
                "count": int(launch_body.get("count") or 4),
                "region": str(launch_body.get("region") or "BD").upper(),
                "bio_prefix": str(launch_body.get("bio_prefix") or ""),
                "guest_prefix": str(launch_body.get("guest_prefix") or ""),
                "timer_minutes": int(launch_body.get("timer_minutes") or 0),
                "target_node_id": target_node_id or "",
                "source": source,
                "queued_at": time.time(),
            }
            async with self._queue_lock:
                q = self.load_queue()
                q.append(entry)
                self.save_queue(q)
                q_len = len(q)
            self.ensure_watcher()
            return {
                "ok": True,
                "status": "queued",
                "queued": True,
                "cluster_queued": True,
                "queue_id": entry["id"],
                "queue_position": q_len,
                "guild_id": entry["guild_id"],
                "count": entry["count"],
                "region": entry["region"],
                "message": f"All servers full — Guild {entry['guild_id']} added to Global Cluster Queue (#{q_len})",
                "online_nodes": online_count,
                "node_errors": errors,
            }

    async def remove_queue_item(self, queue_id: str = "", index: Optional[int] = None) -> bool:
        async with self._queue_lock:
            q = self.load_queue()
            orig_len = len(q)
            if queue_id:
                q = [x for x in q if str(x.get("id") or "") != queue_id]
            elif index is not None and 0 <= index < len(q):
                q.pop(index)
            if len(q) == orig_len:
                return False
            self.save_queue(q)
            return True

    async def process_cluster_queue(self) -> int:
        """Dispatch queued guilds to any cluster server that now has free slots."""
        async with self._route_lock:
            async with self._queue_lock:
                q = self.load_queue()
            if not q:
                return 0
            nodes = [n for n in self.load_nodes() if n.get("enabled", True)]
            if not nodes:
                return 0
            snaps = list(await asyncio.gather(*(self.fetch_node_status(n, force=True) for n in nodes)))
            cfg_by_id = {n["id"]: n for n in nodes}

            dispatched = 0
            remaining: List[dict] = []
            # Maintain mutable free_slots counter across iterations
            free_by_id = {
                s["id"]: int(s.get("free_slots") or 0)
                for s in snaps
                if s.get("online") and (s.get("api_key_remaining") is None or int(s.get("api_key_remaining")) > 0)
            }
            snap_by_id = {s["id"]: s for s in snaps}

            for idx, item in enumerate(q):
                tgt = str(item.get("target_node_id") or "").strip()
                cands = [
                    nid for nid, free in free_by_id.items()
                    if free > 0 and (not tgt or nid == tgt)
                ]
                if not cands:
                    remaining.extend(q[idx:])
                    break
                cands.sort(key=lambda nid: (-free_by_id[nid], snap_by_id[nid].get("running_guilds", 0)))
                chosen = None
                for nid in cands:
                    res_ts = self._add_reservation(nid, str(item["guild_id"]))
                    payload = {
                        "guild_id": item["guild_id"],
                        "count": item.get("count", 4),
                        "region": item.get("region", "BD"),
                        "bio_prefix": item.get("bio_prefix", ""),
                        "guest_prefix": item.get("guest_prefix", ""),
                        "timer_minutes": item.get("timer_minutes", 0),
                    }
                    ok, _ = await self._forward_launch_to_node(snap_by_id[nid], cfg_by_id[nid], payload)
                    if ok:
                        free_by_id[nid] = max(0, free_by_id[nid] - 1)
                        self._status_cache.pop(nid, None)
                        chosen = nid
                        dispatched += 1
                        break
                    self._release_reservation(nid, res_ts)
                if not chosen:
                    remaining.append(item)

            if dispatched > 0 or len(remaining) != len(q):
                async with self._queue_lock:
                    # Preserve any brand new items appended while forwarding
                    latest_q = self.load_queue()
                    handled_ids = {x.get("id") for x in q}
                    extra = [x for x in latest_q if x.get("id") not in handled_ids]
                    self.save_queue(remaining + extra)
            return dispatched

    def ensure_watcher(self) -> None:
        if self._watcher_task and not self._watcher_task.done():
            return
        try:
            loop = asyncio.get_running_loop()
            self._watcher_task = loop.create_task(self._queue_watcher_loop())
        except RuntimeError:
            pass

    async def _queue_watcher_loop(self) -> None:
        try:
            while True:
                q = self.load_queue()
                if not q:
                    return
                await self.process_cluster_queue()
                if not self.load_queue():
                    return
                await asyncio.sleep(5.0)
        except asyncio.CancelledError:
            pass

    # -------------------- Cluster Stop --------------------
    async def cluster_stop(self, guild_id: str, target_node_id: Optional[str] = None) -> dict:
        cid = str(guild_id or "").strip()
        tnid = str(target_node_id or "").strip() or None
        if not cid:
            return {"ok": False, "error": "guild_id is required"}

        # Remove from global cluster queue if waiting there (when stopping globally or matching target node)
        removed_from_queue = 0
        if not tnid:
            async with self._queue_lock:
                q = self.load_queue()
                new_q = [x for x in q if str(x.get("guild_id") or "") != cid]
                removed_from_queue = len(q) - len(new_q)
                if removed_from_queue:
                    self.save_queue(new_q)

        nodes = self.load_nodes()
        snaps = list(await asyncio.gather(*(self.fetch_node_status(n, force=True) for n in nodes))) if nodes else []
        cfg_by_id = {n["id"]: n for n in nodes}

        stopped_nodes: List[dict] = []
        for s in snaps:
            if not s.get("online"):
                continue
            nid = s["id"]
            if tnid and nid != tnid:
                continue
            run_ids = s.get("running_guild_ids") or []
            if not tnid and run_ids and cid not in run_ids:
                continue
            cfg = cfg_by_id[nid]
            base_url = _normalize_base_url(cfg["base_url"])
            api_key = str(cfg["api_key"]).strip()
            try:
                r = await self._client().post(
                    f"{base_url}/api/v1/stop",
                    headers={"X-API-Key": api_key, "Content-Type": "application/json"},
                    json={"guild_id": cid, "clan_id": cid},
                )
                if r.status_code == 200 and r.json().get("ok"):
                    self._status_cache.pop(nid, None)
                    self._reservations[nid] = [
                        (g, t) for (g, t) in self._reservations.get(nid, []) if g != cid
                    ]
                    stopped_nodes.append({"node_id": nid, "node_name": s["name"], "status": "stopped"})
            except Exception:
                pass

        dispatched = 0
        if stopped_nodes and self.load_queue():
            dispatched = await self.process_cluster_queue()

        return {
            "ok": True,
            "guild_id": cid,
            "stopped_nodes": stopped_nodes,
            "removed_from_queue": removed_from_queue,
            "dispatched_from_queue": dispatched,
        }


cluster_router = ClusterRouter()
