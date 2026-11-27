#!/usr/bin/env python3
"""Normalise capitalisation inside the specialist_subjects arrays of the hand-corrected file.

- Generic words are lowercased: "Life and Work of" -> "life and work of",
  "History of", "Novels of", "TV Series The Wire" -> "TV series The Wire".
- A leading "The" is lowercased when it is the article for a description
  ("The Life and Times of", "The Battle of Britain", "The Discworld novels"),
  and kept when it belongs to a title or name ("The Who", "The Wire").

Only the specialist_subjects arrays change; everything else in the file is
left as it is. Shows the changes by default; pass --write to save them.
"""
import argparse
import json
import re
import sys
from pathlib import Path

# Words that describe a subject rather than name it.
GENERIC = {
    "life", "lives", "work", "works", "times", "music", "reign", "career", "careers",
    "film", "films", "novel", "novels", "poetry", "poems", "history", "genealogy",
    "plays", "recordings", "travels", "writings", "books", "series", "stories",
    "songs", "operas", "paintings", "art", "geography", "fiction", "adaptations",
    "trilogy", "journeys", "cartoons", "stage", "feature",
}
# A leading "The" before these is an article: "The Battle of Britain".
ARTICLE_BEFORE = GENERIC | {
    "battle", "age", "presocratics", "lake", "franco-prussian", "french", "old", "harrier",
}
# Descriptors later in the subject that show a leading "The" is an article:
# "The Discworld novels", "The Hannibal Lecter Novels of Thomas Harris".
DESCRIPTOR = re.compile(r"\b(?:novels?|books|films|stories|series|trilogy|plays|cartoons|sessions)\b", re.I)
# Titles and names that contain generic words; left exactly as they are.
PROTECT = re.compile(
    r"The Hitchhiker['’]s Guide to the Galaxy|Dance to the Music of Time|Lives of the Artists"
    r"|Life on Mars|Radio \d|Department of Guadeloupe and Its Dependencies"
)

WORD = re.compile(r"\b([A-Z][a-z]+)\b")


def tidy(s):
    protected = [m.span() for m in PROTECT.finditer(s)]

    def is_protected(i):
        return any(a <= i < b for a, b in protected)

    out = s
    m = re.match(r"The\s+(\S+)", out)
    if m and not is_protected(0):
        nxt = m.group(1).strip("'‘’").lower()
        if nxt in ARTICLE_BEFORE or DESCRIPTOR.search(out[m.end():]):
            out = "the" + out[3:]

    # Lowercase generic words only where they read as description: at the
    # start, after "the", "and" or "of", or before "of", "and", "by" etc.
    # Elsewhere they may be part of a title.
    def fix(m):
        w = m.group(1)
        if is_protected(m.start()):
            return w
        before, after = out[:m.start()], out[m.end():]
        if w == "Of" and re.search(r"\b(?:%s)\s+$" % "|".join(GENERIC), before, re.I):
            return "of"  # "History Of Manchester United"
        if w.lower() not in GENERIC:
            return w
        if (not before.strip() or re.search(r"(?:^|\s)(?:the|and|of|&)\s+$", before)
                or re.match(r"\s+(?:of|and|by|from|since|in)\b", after)):
            return w.lower()
        return w
    return WORD.sub(fix, out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", nargs="?", default="mastermind/subjects.json")
    ap.add_argument("--write", action="store_true", help="save the changes")
    args = ap.parse_args()

    path = Path(args.file)
    text = path.read_text()
    rows = json.loads(text)
    if json.dumps(rows, indent=2, ensure_ascii=False) + "\n" != text:
        sys.exit(f"{path} isn't in the expected layout (2-space JSON); not touching it")

    changes, kept = 0, []
    for r in rows:
        subjects = r.get("specialist_subjects")
        if not subjects:
            continue
        for i, s in enumerate(subjects):
            new = tidy(s)
            if new != s:
                changes += 1
                print(f"{r['episode_pid']}  {s}\n{'':10}{new}")
                subjects[i] = new
            if new.startswith("The "):
                kept.append(new)

    print(f"\n{changes} subjects changed")
    print(f"{len(kept)} still start with 'The' (treated as titles or names):")
    for s in sorted(set(kept)):
        print("  " + s)

    if args.write and changes:
        path.write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n")
        print(f"wrote {path}")
    elif changes:
        print("dry run: pass --write to save")


if __name__ == "__main__":
    main()
