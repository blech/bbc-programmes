# BBC Programmes Tools

This repository contains some Claude-authored tools to fetch series from the BBC Programmes listings, using the JSON alternative views to build a directory full of JSON files for each episode.

It also contains some data for the [Mastermind](www.bbc.co.uk/iplayer/episodes/b006mk1s/mastermind), 2003-date series specifically, a JSON file with one entry per episode, lightly parsed to extract specialist subject listings. These are in `mastermind/subjects.json` and have been hand-edited to fix parsing issues with entries mixing commas and ands. It also has the same JSON file for the episodes of [Classic Mastermind](https://www.bbc.co.uk/programmes/m0031lxn) that have listings on the programmes site - in other words, the ones that have been rebroadcast in the iPlayer era.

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

## TODO

It would be nice to be able to do something similar for the episodes in the Radio Times derived listings for pre-iPlayer programmes at [genome.ch.bbc.co.uk/](https://genome.ch.bbc.co.uk/) (although it looks like episode listings don't contain specialist subjects until [perhaps 1975](https://genome.ch.bbc.co.uk/search/100/20?order=first&q=mastermind&before=2026-12-31T23%3A59%3A59.999Z#top)).
