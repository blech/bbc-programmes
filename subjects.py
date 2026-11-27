#!/usr/bin/env python3
"""Extract the specialist-subjects sentence from each fetched Mastermind episode.

Reads data/ (written by fetch.py) and writes subjects.json and subjects.csv
with one row per episode: series, episode, first broadcast date, and the raw
sentence naming the specialist subjects (null if none could be found).

The synopses are free text, so this looks, in order, at long_synopsis,
medium_synopsis and short_synopsis, and takes the first that contains a
sentence listing subjects. Longer synopses tend to list all of them; shorter
ones often give only a subset ("Subjects include ...").
"""
import argparse
import csv
import json
import re
from pathlib import Path

FIELDS = ("long_synopsis", "medium_synopsis", "short_synopsis")

# A sentence that introduces the list: "...subjects are", "Topics include",
# "Their specialist subjects:", "subject is", "questions on ...".
LIST_RE = re.compile(
    r"\b(?:subjects?|topics?)\b[^.]*?(?:\b(?:are|is|include|includes|including|range from|cover)\b|:)"
    r"|\bquestions on\b(?! (?:their (?:chosen )?specialist subjects?|general knowledge)\b)",
    re.I,
)
# Sentences that mention subjects but don't list any.
GENERIC_RE = re.compile(
    r"(?:on|in|answer(?:ing)? questions on) (?:their|a) (?:chosen )?specialist subjects?"
    r"(?: of their choice)?(?: and (?:on )?general knowledge)?\W*$",
    re.I,
)
# "One contender's subject is X. The others are Y and Z."
CONTINUATION_RE = re.compile(r"^(?:The others?|Others|And|Plus|Also)\b", re.I)

SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[\"'‘“(]?[A-Z0-9])|\n+")


def sentences(text):
    return [s.strip() for s in SENTENCE_SPLIT.split(text) if s.strip()]


def find_subjects(text):
    sents = sentences(text)
    for i, s in enumerate(sents):
        if LIST_RE.search(s) and not GENERIC_RE.search(s):
            out = [s]
            for nxt in sents[i + 1:]:
                # "...subjects are:" with the list in the next paragraph.
                if out[-1].endswith(":") or CONTINUATION_RE.match(nxt):
                    out.append(nxt)
                else:
                    break
            return " ".join(out)
    return None


def extract(prog):
    for field in FIELDS:
        text = prog.get(field)
        if text:
            raw = find_subjects(text)
            if raw:
                return raw, field
    return None, None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-d", "--data", default="data", help="directory written by fetch.py")
    ap.add_argument("-o", "--out", default="subjects", help="output path stem (.json and .csv are added)")
    args = ap.parse_args()

    data = Path(args.data)
    index = json.loads((data / "index.json").read_text())
    series_dates = {}
    for path in (data / "series").glob("*.json"):
        sp = json.loads(path.read_text())["programme"]
        series_dates[sp["pid"]] = sp.get("first_broadcast_date")

    rows = []
    for entry in index:
        path = data / "episodes" / f"{entry['pid']}.json"
        if not path.exists():
            continue
        prog = json.loads(path.read_text())["programme"]
        parent = entry["parents"][-1] if entry["parents"] else None
        raw, field = extract(prog)
        rows.append({
            "series": parent["title"] if parent else None,
            "series_pid": parent["pid"] if parent else None,
            "episode": prog.get("title"),
            "episode_pid": prog["pid"],
            "position": prog.get("position"),
            "first_broadcast_date": prog.get("first_broadcast_date"),
            "raw_string": raw,
            "source_field": field,
        })

    # Older episodes' first_broadcast_date is often a later repeat, so order
    # by the series' start date, then position within the series.
    def order(r):
        start = series_dates.get(r["series_pid"]) or r["first_broadcast_date"] or ""
        return (start[:10], r["position"] or 0, r["first_broadcast_date"] or "")

    rows.sort(key=order)

    Path(args.out + ".json").write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n")
    with open(args.out + ".csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    found = sum(1 for r in rows if r["raw_string"])
    print(f"{len(rows)} episodes, {found} with subjects, {len(rows) - found} without")


if __name__ == "__main__":
    main()
