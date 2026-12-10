"""Step 1b: fetch archived 2021-23 ombudsman health award compilations from the Wayback Machine.

cioins.co.in/AwardsMonthwise/* now returns 404 on the live site. Archive.org rate-limits
hard, so this backs off for minutes between attempts. Files go to raw/awards/ (gitignored).
"""
from __future__ import annotations

import time
from pathlib import Path
from urllib.parse import quote, unquote

import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "raw" / "awards" / "wayback"
UA = {"User-Agent": "claimshield-research/0.1 (academic; contact via repo)"}


def get(url, **kw):
    for i in range(8):
        try:
            r = requests.get(url, headers=UA, timeout=180, **kw)
            if r.status_code == 200:
                return r
            print(f"  {r.status_code} {url[:90]}")
        except requests.RequestException as e:
            print(f"  {type(e).__name__}")
        time.sleep(min(600, 60 * (i + 1)))
    return None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    r = get("https://web.archive.org/cdx/search/cdx",
            params={"url": "cioins.co.in/AwardsMonthwise/", "matchType": "prefix", "output": "json",
                    "fl": "original,timestamp,statuscode", "filter": "statuscode:200", "collapse": "urlkey",
                    "limit": "5000"})
    if r is None:
        print("CDX unavailable")
        return
    rows = r.json()[1:]
    health = [(u, ts) for u, ts, _ in rows
              if "health" in u.lower() and any(y in u for y in ("2021", "2022", "2023"))]
    (OUT / "cdx_health.tsv").write_text("\n".join(f"{u}\t{ts}" for u, ts in health))
    print(f"{len(rows)} archived award files; {len(health)} health 2021-23")
    for u, ts in health:
        name = unquote(u.split("/AwardsMonthwise/")[-1]).replace("/", "__").replace(" ", "_")
        dest = OUT / name
        if dest.exists():
            continue
        time.sleep(20)
        f = get(f"https://web.archive.org/web/{ts}id_/{u}")
        if f is not None and f.content[:4] == b"%PDF":
            dest.write_bytes(f.content)
            print(f"  saved {name} ({len(f.content)//1024} KB)")


if __name__ == "__main__":
    main()
