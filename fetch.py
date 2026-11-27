#!/usr/bin/env python3
"""Fetch the BBC /programmes JSON for every episode of a brand (default: Mastermind).

Walks /programmes/{pid}/children.json recursively (series can contain series,
and a brand can hold episodes directly), then saves /programmes/{pid}.json for
every episode found.

Output layout:
    data/{brand}.json
    data/series/{pid}.json            each series' own JSON
    data/episodes/{pid}.json          each episode's JSON
    data/index.json                   list of episodes with their parent chain
"""
import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE = "https://www.bbc.co.uk/programmes"
UA = "programmes-fetcher/1.0"


def get_json(url, delay):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                data = json.load(r)
            time.sleep(delay)
            return data
        except urllib.error.HTTPError as e:
            if e.code in (403, 404):
                return None
            if attempt == 3:
                raise
        except (urllib.error.URLError, TimeoutError):
            if attempt == 3:
                raise
        time.sleep(2 ** attempt)


def children(pid, delay):
    page = 1
    while True:
        d = get_json(f"{BASE}/{pid}/children.json?page={page}", delay)
        if not d:
            return
        c = d["children"]
        yield from c["programmes"]
        if c["offset"] + c["limit"] >= c["total"]:
            return
        page += 1


def is_future(prog):
    fbd = prog.get("first_broadcast_date")
    if not fbd:
        return False
    return datetime.fromisoformat(fbd) > datetime.now(timezone.utc)


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def walk(pid, chain, out, args, index):
    for prog in children(pid, args.delay):
        cpid, ptype = prog["pid"], prog["type"]
        title = prog.get("title")
        if ptype == "episode":
            dest = out / "episodes" / f"{cpid}.json"
            entry = {"pid": cpid, "title": title, "parents": chain,
                     "first_broadcast_date": prog.get("first_broadcast_date")}
            if dest.exists() and not args.refresh:
                entry["status"] = "cached"
            else:
                data = get_json(f"{BASE}/{cpid}.json", args.delay)
                if data is None:
                    # Not-yet-broadcast episodes are sometimes refused.
                    entry["status"] = "future" if is_future(prog) else "unavailable"
                else:
                    save(dest, data)
                    entry["status"] = "fetched"
            index.append(entry)
            print(f"  {entry['status']:11} {cpid} {' / '.join(c['title'] or '' for c in chain)} / {title}",
                  file=sys.stderr)
        else:
            print(f"{ptype} {cpid} {title}", file=sys.stderr)
            data = get_json(f"{BASE}/{cpid}.json", args.delay)
            if data:
                save(out / "series" / f"{cpid}.json", data)
            walk(cpid, chain + [{"pid": cpid, "type": ptype, "title": title}], out, args, index)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("brand", nargs="?", default="b006mk1s", help="brand PID (default: Mastermind)")
    ap.add_argument("-o", "--out", default="data", help="output directory")
    ap.add_argument("--delay", type=float, default=0.25, help="seconds between requests")
    ap.add_argument("--refresh", action="store_true", help="re-fetch episodes already on disk")
    args = ap.parse_args()

    out = Path(args.out)
    brand = get_json(f"{BASE}/{args.brand}.json", args.delay)
    if brand:
        save(out / f"{args.brand}.json", brand)
    index = []
    walk(args.brand, [], out, args, index)
    save(out / "index.json", index)

    counts = {}
    for e in index:
        counts[e["status"]] = counts.get(e["status"], 0) + 1
    print(f"\n{len(index)} episodes: {counts}", file=sys.stderr)


if __name__ == "__main__":
    main()
