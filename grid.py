#!/usr/bin/env python3
"""Build an HTML grid of Mastermind specialist subjects: series across, episodes down.

Reads the hand-corrected subjects file and writes one self-contained page.
"""
import argparse
import json
import re
from pathlib import Path

TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Mastermind specialist subjects</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Archivo:wght@400;600;800&family=Archivo+Narrow:wght@400;600&display=swap" rel="stylesheet">
<style>
/* VOICE work: a reference grid, dense and ordered
   IDEA the studio: one black chair under a single spotlight, the contenders' subjects on cards
   PICTURE the grid itself, series across and heats down, finals lit like the chair
   COLOUR white or studio black, ink, one cold spotlight blue, warm highlight for search hits
   TYPE Archivo 800 for heads, Archivo Narrow for the dense cells
   LAYOUT title and search across the top; the grid fills the rest of the screen and scrolls both ways */
:root{color-scheme:light dark;--bg:light-dark(#ffffff,#0b0c0e);--ink:light-dark(#121316,#eef0f3);--soft:light-dark(#5d626b,#9aa1ab);--rule:light-dark(#e3e5e9,#23262c);--head:light-dark(#121316,#000000);--headink:#ffffff;--lit:light-dark(#e8f1ff,#14233a);--spot:light-dark(#1d5fd1,#8fb8ff);--hit:light-dark(#ffe27a,#6b5400);--empty:light-dark(#f6f7f9,#111317)}
:root[data-theme=light]{color-scheme:light}
:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
html,body{height:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 "Archivo",system-ui,sans-serif;display:flex;flex-direction:column;overflow-x:clip}
header{padding:20px max(3vw,16px) 14px;display:flex;flex-wrap:wrap;gap:12px 32px;align-items:end;justify-content:space-between}
h1{margin:0;font-weight:800;font-size:clamp(28px,4vw,44px);line-height:1.05;letter-spacing:-.02em;text-wrap:balance}
.sub{margin:6px 0 0;color:var(--soft);max-width:62ch;font-size:15px}
.find{display:flex;flex-direction:column;gap:4px;width:min(360px,100%)}
.find label{font-size:14px;font-weight:600}
.find input{font:16px "Archivo",sans-serif;padding:10px 12px;min-height:44px;border:1.5px solid var(--soft);border-radius:6px;background:var(--bg);color:var(--ink)}
.find input:focus{outline:3px solid var(--spot);outline-offset:1px;border-color:var(--spot)}
#count{font-size:14px;color:var(--soft);min-height:1.5em}
.wrap{flex:1;overflow:auto;border-top:1px solid var(--rule);margin:0 max(3vw,16px);border:1px solid var(--rule);border-radius:8px;min-height:320px}
table{border-collapse:separate;border-spacing:0;font:14px/1.35 "Archivo Narrow","Arial Narrow",sans-serif}
th,td{border-right:1px solid var(--rule);border-bottom:1px solid var(--rule);vertical-align:top;text-align:left}
thead th{position:sticky;top:0;z-index:2;background:var(--head);color:var(--headink);padding:10px 12px;font:600 15px/1.2 "Archivo",sans-serif;white-space:nowrap}
thead th small{display:block;font-weight:400;font-size:13px;opacity:.7}
thead th:first-child{left:0;z-index:3}
tbody th{position:sticky;left:0;z-index:1;background:var(--bg);padding:10px 8px;font:600 14px "Archivo",sans-serif;color:var(--soft);text-align:right;width:44px;font-variant-numeric:tabular-nums}
td{width:210px;min-width:210px;padding:8px 12px 10px}
td.none{background:var(--empty)}
td.final{background:var(--lit)}
td a{color:inherit;text-decoration:none;display:block}
td a:hover .ep,td a:focus-visible .ep{color:var(--spot);text-decoration:underline}
td a:focus-visible{outline:2px solid var(--spot);outline-offset:2px}
.ep{display:block;font:600 13px "Archivo",sans-serif;color:var(--soft);margin-bottom:3px}
td.final .ep{color:var(--spot)}
ul{margin:0;padding:0;list-style:none}
li{padding:2px 0;text-wrap:pretty}
li+li{border-top:1px dotted var(--rule)}
.missing{color:var(--soft);font-style:italic}
mark{background:var(--hit);color:inherit;border-radius:2px;padding:0 1px}
.searching td:not(.match){opacity:.28}
.searching td.match{opacity:1}
footer{padding:14px max(3vw,16px) 20px;font-size:14px;color:var(--soft);display:flex;flex-wrap:wrap;gap:8px 40px}
footer h2{font-size:14px;margin:0 0 4px;color:var(--ink)}
footer ul li{border:0;padding:1px 0}
footer a{color:var(--spot)}
@media(max-width:600px){header{padding-top:14px}td{width:170px;min-width:170px;padding:6px 8px}tbody th{width:34px;padding:8px 4px}.wrap{margin:0 8px}}
@media(prefers-reduced-motion:no-preference){td{transition:opacity .15s}}
</style>
</head>
<body>
<header>
  <div>
    <h1>Mastermind specialist subjects</h1>
    <p class="sub" id="sub"></p>
  </div>
  <div class="find">
    <label for="q">Find a subject</label>
    <input id="q" type="search" placeholder="e.g. Doctor Who, Tudor, novels of" autocomplete="off">
    <div id="count" aria-live="polite"></div>
  </div>
</header>
<div class="wrap"><table id="grid"></table></div>
<footer>
  <div>
    <h2>Specials</h2>
    <ul id="specials"></ul>
  </div>
  <div>
    <h2>About the data</h2>
    <p style="margin:0;max-width:62ch">Subjects are taken from the BBC programme synopses and corrected by hand. Some older episodes list only some of their subjects. Highlighted cells are finals. Each cell links to its BBC programme page.</p>
  </div>
</footer>
<script>
{
const D = __DATA__;
const esc = s => String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const grid = document.getElementById("grid");
const maxPos = Math.max(...D.series.map(s => s.n));
const cell = {};
for (const e of D.episodes) cell[e.c + ":" + e.pos] = e;
const total = D.episodes.reduce((n, e) => n + (e.s ? e.s.length : 0), 0);
const listed = D.episodes.filter(e => e.s).length;
document.getElementById("sub").textContent =
  `${total.toLocaleString()} subjects from ${listed} episodes in ${D.series.length} series, ${D.first} to ${D.last}.`;

const url = p => "https://www.bbc.co.uk/programmes/" + encodeURIComponent(p);
function render(q) {
  const re = q ? new RegExp(q.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "gi") : null;
  const hl = s => re ? esc(s).replace(new RegExp(esc(q).replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "gi"), m => `<mark>${m}</mark>`) : esc(s);
  let hits = 0, eps = 0;
  const head = `<thead><tr><th scope="col"><span class="sr">#</span></th>${D.series.map(s =>
    `<th scope="col">${esc(s.t)}<small>${s.n} episodes</small></th>`).join("")}</tr></thead>`;
  const rows = [];
  for (let p = 1; p <= maxPos; p++) {
    const tds = D.series.map((s, c) => {
      const e = cell[c + ":" + p];
      if (!e) return `<td class="none"></td>`;
      const m = re && e.s ? e.s.filter(x => { re.lastIndex = 0; return re.test(x); }).length : 0;
      if (m) { hits += m; eps++; }
      const cls = [e.f ? "final" : "", m ? "match" : ""].join(" ").trim();
      const body = e.s
        ? `<ul>${e.s.map(x => `<li>${hl(x)}</li>`).join("")}</ul>`
        : `<span class="missing">Subjects not listed</span>`;
      const tip = [e.r, e.d].filter(Boolean).join("\n");
      return `<td${cls ? ` class="${cls}"` : ""}><a href="${url(e.p)}" title="${esc(tip)}"><span class="ep">${esc(e.t || ("Episode " + p))}</span>${body}</a></td>`;
    }).join("");
    rows.push(`<tr><th scope="row">${p}</th>${tds}</tr>`);
  }
  grid.innerHTML = head + `<tbody>${rows.join("")}</tbody>`;
  grid.classList.toggle("searching", !!re);
  document.getElementById("count").textContent = re
    ? (hits ? `${hits} subject${hits === 1 ? "" : "s"} in ${eps} episode${eps === 1 ? "" : "s"}` : "No subjects match")
    : "";
}

document.getElementById("specials").innerHTML = D.specials.map(e =>
  `<li><a href="${url(e.p)}">${esc(e.t)}</a> (${esc(e.d || "date unknown")})${e.s ? ": " + esc(e.s.join(", ")) : ""}</li>`).join("");

const q = document.getElementById("q");
let timer;
q.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(() => render(q.value.trim()), 120); });
render("");
}
</script>
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("subjects", nargs="?", default="mastermind/subjects.json")
    ap.add_argument("-o", "--out", default="mastermind/grid.html")
    args = ap.parse_args()

    rows = json.loads(Path(args.subjects).read_text())

    # Columns in the order series first appear (the file is sorted by series start).
    series, col = [], {}
    for r in rows:
        if r["series_pid"] and r["position"] and r["series_pid"] not in col:
            col[r["series_pid"]] = len(series)
            series.append({"t": r["series"], "n": 0})

    cells, specials = {}, []
    for r in rows:
        title = r["episode"] or ""
        generic = re.fullmatch(r"Episode \d+", title)
        ep = {
            "p": r["episode_pid"],
            "t": None if generic else title,
            "s": r["specialist_subjects"],
            "r": r["raw_string"],
            "d": (r["first_broadcast_date"] or "")[:10] or None,
        }
        if r["series_pid"] not in col or not r["position"]:
            specials.append(ep)
            continue
        key = (col[r["series_pid"]], r["position"])
        # A few episodes appear twice under different PIDs; keep the fuller one.
        old = cells.get(key)
        if old is None or len(ep["s"] or []) > len(old["s"] or []):
            cells[key] = ep

    for (c, pos), ep in cells.items():
        series[c]["n"] = max(series[c]["n"], pos)
    newest = len(series) - 1
    episodes = []
    for (c, pos), ep in sorted(cells.items()):
        t = ep["t"] or ""
        is_final = bool(re.search(r"\bfinal\b", t, re.I) and not re.search(r"semi", t, re.I))
        # Untitled finals: the last episode of a complete full-length series.
        if not t and c != newest and series[c]["n"] >= 17 and pos == series[c]["n"]:
            is_final = True
        episodes.append({"c": c, "pos": pos, **ep, "f": is_final})

    years = [int(m.group()) for s in series for m in [re.match(r"\d{4}", s["t"])] if m]
    data = {
        "series": series,
        "episodes": episodes,
        "specials": specials,
        "first": min(years),
        "last": max(int(e["d"][:4]) for e in episodes if e["d"]),
    }
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    Path(args.out).write_text(TEMPLATE.replace("__DATA__", blob))
    print(f"wrote {args.out}: {len(series)} series, {len(episodes)} episodes, {len(specials)} specials")


if __name__ == "__main__":
    main()
