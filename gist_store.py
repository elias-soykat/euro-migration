#!/usr/bin/env python3
"""
Lightweight persistent storage via a private GitHub Gist.
Stores newly fetched BMET cards per (country_code, year) in overlay_<CODE>_<YEAR>.json
so ephemeral cloud hosts (e.g. Render Free) keep new cards across sleeps and restarts.
When GITHUB_TOKEN or GITHUB_GIST_ID is unset, remote persistence is disabled (local mode).
"""

import os
import re
import json
import threading
import requests

GIST_API_BASE = "https://api.github.com/gists"
OVERLAY_FILE_RE = re.compile(r"^overlay_([A-Z]{2})_(\d{4})\.json$")

_LOCK = threading.Lock()
_SYNCED = False
_OVERLAY_CACHE = {}


def _get_config():
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    gist_id = os.environ.get("GITHUB_GIST_ID", "").strip()
    if not token or not gist_id:
        return None
    return token, gist_id


def is_enabled():
    return _get_config() is not None


def _headers(token):
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "euro-migration-directory"
    }


def _fetch_overlays_unlocked(token, gist_id):
    resp = requests.get(f"{GIST_API_BASE}/{gist_id}", headers=_headers(token), timeout=15)
    resp.raise_for_status()
    gist_data = resp.json()
    files = gist_data.get("files") or {}

    loaded = {}
    for fname, file_obj in files.items():
        match = OVERLAY_FILE_RE.match(fname)
        if not match or not isinstance(file_obj, dict):
            continue
        code, year = match.group(1), match.group(2)

        content = file_obj.get("content")
        if file_obj.get("truncated") and file_obj.get("raw_url"):
            raw_resp = requests.get(file_obj["raw_url"], headers=_headers(token), timeout=20)
            raw_resp.raise_for_status()
            content = raw_resp.text

        if not content:
            continue

        records = json.loads(content)
        if isinstance(records, list):
            loaded[(code, year)] = records

    _OVERLAY_CACHE.clear()
    _OVERLAY_CACHE.update(loaded)
    return {k: list(v) for k, v in _OVERLAY_CACHE.items()}


def load_all_overlays(force=False):
    cfg = _get_config()
    if not cfg:
        return {}
    token, gist_id = cfg

    with _LOCK:
        global _SYNCED
        if _SYNCED and not force:
            return {k: list(v) for k, v in _OVERLAY_CACHE.items()}
        overlays = _fetch_overlays_unlocked(token, gist_id)
        _SYNCED = True
        return overlays


def save_overlay_records(code, year, new_records):
    cfg = _get_config()
    if not cfg or not new_records:
        return
    token, gist_id = cfg
    code = code.upper()
    year = str(year)

    with _LOCK:
        global _SYNCED
        if not _SYNCED:
            _fetch_overlays_unlocked(token, gist_id)
            _SYNCED = True

        existing = _OVERLAY_CACHE.get((code, year), [])
        sn_map = {int(r["serial_number"]): r for r in existing if "serial_number" in r}
        for rec in new_records:
            if "serial_number" in rec:
                sn_map[int(rec["serial_number"])] = rec

        merged = sorted(sn_map.values(), key=lambda x: int(x["serial_number"]))
        filename = f"overlay_{code}_{year}.json"
        payload = {
            "files": {
                filename: {
                    "content": json.dumps(merged, indent=2, ensure_ascii=False)
                }
            }
        }

        resp = requests.patch(
            f"{GIST_API_BASE}/{gist_id}",
            headers=_headers(token),
            json=payload,
            timeout=20
        )
        resp.raise_for_status()
        _OVERLAY_CACHE[(code, year)] = merged
