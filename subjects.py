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

SENTENCE_SPLIT = re.compile(
    r"(?<=[.!?])(?<!\bNo\.)(?<!\bSt\.)(?<!\bDr\.)(?<!\bMr\.)\s+(?=[\"'‘“(]?[A-Z0-9])|\n+"
)

# What comes before the list, tried in order of preference.
LEAD_RES = [re.compile(p, re.I) for p in (
    r"^.*?\b(?:subjects?|topics?)\b[^.]*?\b(?:are|is|include|includes|including|were)\b:?\s*",
    r"^.*?\b(?:subjects?|topics?)\b(?:\s+[^\s,]+){0,3}?\s*:\s*",
    r"^.*?\bquestions on\s+(?:the contenders'? |their )?(?:specialist subjects?,?\s+)?",
    r"^.*?\bspecialist subjects?\s+",
)]

APPOSITIVE_RE = re.compile(
    r"\d{4}\s*[-–]|\d+(?:st|nd|rd|th)\s+(?:Earl|Viscount|Duke|Baron|Marquess|Count|Lord)\b"
)


def is_protected_and(left, right):
    """Is this " and " part of a subject rather than the list's last separator?

    "the life and work of", "the life and times of", "the 1960s and 1970s".
    """
    lw = left.split()[-1].lower() if left.split() else ""
    rw = right.split()[0].lower() if right.split() else ""
    return lw == "life" or rw == "times" or (re.fullmatch(r"\d+0s", lw) and rw[:1].isdigit())


def split_subjects(raw):
    """Split the raw sentence into a list of subjects ("a, b, c and d")."""
    body = raw
    for lead in LEAD_RES:
        m = lead.match(raw)
        if m:
            body = raw[m.end():]
            break
    # "One contender's subject is X. The others are: Y, Z."
    body = re.sub(r"\.\s+(?:The others?|Others)\b[^:]*?(?:are|:)\s*:?\s*", ", ", body, flags=re.I)
    body = body.strip().rstrip(".").strip()

    # Usually "a, b, c and d"; older lists use semicolons, sometimes mixed.
    semicolons = ";" in body
    parts = [p.strip(" -–:") for p in re.split(r"[;,]", body)]
    parts = [p for p in parts if p]

    # Commas inside a subject: "John George Lambton, 1st Earl of Durham",
    # "Formula 1, 1960-1980".
    joined = []
    for p in parts:
        if joined and APPOSITIVE_RE.match(p):
            joined[-1] += f", {p}"
        else:
            joined.append(p)
    parts = joined

    # ", and d" (Oxford comma) marks the last subject; anything after it is
    # part of that subject: "..., and Gerrard Winstanley and the 17th-century
    # protest movement, the Diggers."
    for i, p in enumerate(parts):
        if i and re.match(r"and\s", p, re.I):
            return parts[:i] + [", ".join([p[4:].strip()] + parts[i + 1:])]

    # Otherwise the last part is "c and d": split at the first " and " that
    # isn't inside a subject. Semicolon lists that already have four parts
    # don't end that way ("...; The Hitchhiker's Guide Radio Series and Books").
    if semicolons and len(parts) >= 4:
        return parts
    last = parts[-1]
    for m in re.finditer(r"\s+and\s+", last):
        left, right = last[:m.start()], last[m.end():]
        if not is_protected_and(left, right):
            parts[-1:] = [left.strip(), right.strip()]
            break
    return [p for p in parts if p]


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


def append(path, rows):
    """Add rows whose episode_pid isn't already in the hand-corrected file."""
    existing = json.loads(path.read_text())
    seen = {r["episode_pid"] for r in existing}
    new = [r for r in rows if r["episode_pid"] not in seen]
    if new:
        path.write_text(json.dumps(existing + new, indent=2, ensure_ascii=False) + "\n")
    for r in new:
        print(f"added {r['episode_pid']} {r['series']} / {r['episode']}")
    print(f"{len(new)} added, {len(existing)} already in {path}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-d", "--data", default="data", help="directory written by fetch.py")
    ap.add_argument("-o", "--out", default="subjects", help="output path stem (.json and .csv are added)")
    ap.add_argument("--append", metavar="FILE",
                    help="instead of writing --out, add episodes missing from this hand-corrected JSON "
                         "file to its end; rows already in it are left untouched")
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
            "specialist_subjects": split_subjects(raw) if raw else None,
        })

    # Older episodes' first_broadcast_date is often a later repeat, so order
    # by the series' start date, then position within the series.
    def order(r):
        start = series_dates.get(r["series_pid"]) or r["first_broadcast_date"] or ""
        return (start[:10], r["position"] or 0, r["first_broadcast_date"] or "")

    rows.sort(key=order)

    if args.append:
        append(Path(args.append), rows)
        return

    Path(args.out + ".json").write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n")
    with open(args.out + ".csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        for r in rows:
            subjects = r["specialist_subjects"]
            w.writerow({**r, "specialist_subjects": " | ".join(subjects) if subjects else None})

    found = sum(1 for r in rows if r["raw_string"])
    print(f"{len(rows)} episodes, {found} with subjects, {len(rows) - found} without")


if __name__ == "__main__":
    main()
