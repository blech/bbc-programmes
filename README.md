# BBC Programmes Tools

This repository contains some Claude-authored tools to fetch series from the BBC Programmes listings, using the JSON alternative views to build a directory full of JSON files for each episode.

It also contains some data for the Mastermind, 2003-date series: specifically, a JSON file with one entry per episode, lightly parsed to extract specialist subject listings. These are in `mastermind/subjects.json` and have been hand-edited to fix parsing issues with entries mixing commas and ands.

## Example commands

Fetch Mastermind Classic listings from bbc.co.uk/programmes/m0031lxn

```
python3 fetch.py -o data/mastermind-classic/ m0031lxn
```

Extract specialist subjects

```
python3 subjects.py -d data/mastermind-classic/ -o mastermind-classic/subjects
```

Fetch listings for all episodes of The Fall

```
python3 fetch.py -o data/the-fall p0295tcf
```