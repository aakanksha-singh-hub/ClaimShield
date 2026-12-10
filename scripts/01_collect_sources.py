"""Step 1: download approved public sources into raw/ and log them in sources/sources.md.

Usage: python scripts/01_collect_sources.py [--only ID ...]
raw/ is gitignored and never uploaded (hard rules 3 and 4).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import time
from pathlib import Path

import requests
import yaml

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "raw"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 Chrome/120 Safari/537.36"


def fetch(url: str, tries: int = 4) -> bytes | None:
    for i in range(tries):
        try:
            r = requests.get(url, headers={"User-Agent": UA}, timeout=120)
            if r.status_code == 200 and r.content:
                return r.content
            print(f"  HTTP {r.status_code}")
            if r.status_code in (403, 404):
                return None
        except requests.RequestException as e:
            print(f"  {type(e).__name__}: {e}")
        time.sleep(5 * (i + 1))
    return None


def wayback(url: str) -> bytes | None:
    for i in range(4):
        try:
            r = requests.get(
                "https://archive.org/wayback/available", params={"url": url}, timeout=60
            )
            snap = r.json().get("archived_snapshots", {}).get("closest")
            if snap and snap.get("available"):
                ts = snap["timestamp"]
                raw_url = f"https://web.archive.org/web/{ts}id_/{url}"
                return fetch(raw_url)
            return None
        except Exception as e:  # noqa: BLE001
            print(f"  wayback retry {i}: {e}")
            time.sleep(15 * (i + 1))
    return None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*")
    args = ap.parse_args()
    cfg = yaml.safe_load((ROOT / "configs/sources.yaml").read_text())
    today = dt.date.today().isoformat()
    rows = []
    for s in cfg["sources"]:
        if args.only and s["id"] not in args.only:
            continue
        dest = RAW / s["file"]
        dest.parent.mkdir(parents=True, exist_ok=True)
        print(f"[{s['id']}] {s['url']}")
        if dest.exists() and dest.stat().st_size > 0:
            data = dest.read_bytes()
            how = "cached"
        elif s["status"] == "manual":
            print(f"  MANUAL: save from a browser to {dest}")
            rows.append((s, "manual-pending", "", ""))
            continue
        else:
            data = wayback(s["url"]) if s["status"] == "wayback" else fetch(s["url"])
            how = s["status"]
            if data is None:
                rows.append((s, "FAILED", "", ""))
                continue
            dest.write_bytes(data)
        sha = hashlib.sha256(data).hexdigest()[:16]
        rows.append((s, how, f"{len(data)//1024} KB", sha))
    # append log
    log = ROOT / "sources/download_log.md"
    with log.open("a") as f:
        f.write(f"\n## Run {today}\n\n| id | kind | status | size | sha256[:16] | url |\n|---|---|---|---|---|---|\n")
        for s, how, size, sha in rows:
            f.write(f"| {s['id']} | {s['kind']} | {how} | {size} | {sha} | {s['url']} |\n")
    print(f"logged to {log}")


if __name__ == "__main__":
    main()
