"""Self-contained static report and interactive discard explorer."""

from __future__ import annotations

import base64
import csv
import html
import json
from pathlib import Path

import numpy as np

from .cards import RANK_NAMES, card_id, rank_of, suit_of
from .crib import PAIR_TRIPLE_SCORE, TRIPLES
from .scoring import RANK_MULTISETS_5, RANK_TABLE

PALETTE = {
    "blue": "#0072B2",
    "orange": "#E69F00",
    "green": "#009E73",
    "red": "#D55E00",
    "purple": "#CC79A7",
}


def _read_csv(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _b64_int16(arr: np.ndarray) -> str:
    return base64.b64encode(np.ascontiguousarray(arr, dtype="<i2").tobytes()).decode("ascii")


def _pack(ranks) -> str:
    key = 0
    for r in ranks:
        key = key * 14 + int(r)
    return str(key)


def _explorer_data() -> dict:
    rank_map = {_pack(m): int(RANK_TABLE[i]) for i, m in enumerate(RANK_MULTISETS_5)}
    triples = [list(t) for t in TRIPLES]
    triple_map = {_pack(t): i for i, t in enumerate(TRIPLES)}
    pairs = [[a, b] for a in range(1, 14) for b in range(a, 14)]
    pair_map = {f"{a}-{b}": i for i, (a, b) in enumerate(pairs)}
    from .crib import model_table

    return {
        "rankMap": rank_map,
        "triples": triples,
        "tripleMap": triple_map,
        "pairs": pairs,
        "pairMap": pair_map,
        "pairTriple": _b64_int16(PAIR_TRIPLE_SCORE),
        "mu1": [round(float(x), 6) for x in model_table("mu1")],
        "mu2": [round(float(x), 6) for x in model_table("mu2")],
    }


EXPLORER_HTML = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Cribbage discard explorer</title>
<style>
:root{--blue:#0072B2;--orange:#E69F00;--green:#009E73;--red:#D55E00;--purple:#CC79A7}
body{font:15px/1.45 system-ui,-apple-system,Segoe UI,sans-serif;max-width:1180px;margin:2rem auto;padding:0 1rem;color:#1b1b1b}
h1{font-size:1.4rem;margin-bottom:.2rem} .muted{color:#555}
.grid{display:grid;grid-template-columns:repeat(13,2.1rem);gap:.25rem;margin:1rem 0}
.card{font:600 .82rem/1 system-ui;padding:.55rem .1rem;border:1px solid #888;border-radius:5px;background:#fff;cursor:pointer}
.card[aria-pressed=true]{background:var(--blue);color:#fff;border-color:var(--blue)}
.card:focus{outline:3px solid var(--orange);outline-offset:2px}
table{border-collapse:collapse;width:100%;font-size:.86rem} th,td{padding:.3rem .4rem;border-bottom:1px solid #ddd;text-align:right}
th:first-child,td:first-child{text-align:left}
.bar{height:.7rem;background:var(--green);display:inline-block;vertical-align:middle}
.warn{background:#fff3cd;border:1px solid #e0b100;padding:.6rem .8rem;border-radius:6px;margin:.8rem 0}
.small{font-size:.78rem;color:#555}
select,label{margin-right:1rem}
</style></head><body>
<h1>Cribbage discard explorer</h1>
<p class="muted">Model: <strong id="modelLabel">μ0 uniform (exact)</strong> &middot; Opponent policy: <strong>D_add + P_greedy</strong> &middot; <span id="roleLabel">dealer (σ=+1)</span></p>
<div class="warn" id="warning" hidden></div>
<div class="grid" id="cards" role="grid" aria-label="Card selector"></div>
<div>
  <label>Role <select id="role"><option value="dealer">dealer (σ=+1)</option><option value="pone">non-dealer (σ=−1)</option></select></label>
  <label>Model <select id="model"><option value="mu0">μ0 exact</option><option value="mu1">μ1 rank table</option><option value="mu2">μ2 rank table</option></select></label>
  <span class="small" id="count">0 / 6 cards</span>
</div>
<table id="out"><thead><tr><th>discard</th><th>keep</th><th>U(H,K)</th><th>crib term</th><th>objective</th><th>46 starter scores</th></tr></thead><tbody></tbody></table>
<p class="small">Click six cards. Arrow keys move focus; Enter or Space toggles a card. The header always names the crib model and opponent policy. A warning appears when the three models choose different discards.</p>
<script>
const DATA = __DATA__;
const RANKNAMES = ["","A","2","3","4","5","6","7","8","9","10","J","Q","K"];
const SUITS = ["C","D","H","S"];
const state = {sel: new Set(), role: "dealer", model: "mu0"};
function b64ToInt16(b64){const bin=atob(b64);const buf=new ArrayBuffer(bin.length);const u8=new Uint8Array(buf);for(let i=0;i<bin.length;i++)u8[i]=bin.charCodeAt(i);return new Int16Array(buf);}
const PAIR_TRIPLE = b64ToInt16(DATA.pairTriple);
const RANKMAP = DATA.rankMap, TRIPLEMAP = DATA.tripleMap, TRIPLES = DATA.triples, PAIRMAP = DATA.pairMap;
function pack(a){let k=0;for(const r of a)k=k*14+r;return String(k);}
function rank(id){return Math.floor(id/4)+1;}
function suit(id){return id%4;}
function comb(n,k){if(k<0||k>n)return 0;let r=1;for(let i=1;i<=k;i++)r=r*(n-k+i)/i;return r;}
function pairIndex(a,b){if(a>b)[a,b]=[b,a];return PAIRMAP[a+"-"+b];}
function score5(held, starter){
  const all=[...held,starter].map(rank).sort((a,b)=>a-b);
  let s=RANKMAP[pack(all)]||0;
  const sh=held.map(suit), ss=suit(starter);
  if(sh.every(x=>x===sh[0])){s+=4;if(ss===sh[0])s+=1;}
  if(held.some(c=>rank(c)===11&&suit(c)===ss))s+=1;
  return s;
}
function counts(cards){const c=new Array(14).fill(0);for(const x of cards)c[rank(x)]++;return c;}
function cribExact(d,pool){
  const dr=d.map(rank).sort((a,b)=>a-b); const pidx=pairIndex(dr[0],dr[1]); const pc=counts(pool);
  let s=0;
  for(let j=0;j<TRIPLES.length;j++){
    const t=TRIPLES[j]; let w=1;
    for(const r of new Set(t)){const k=t.filter(x=>x===r).length; w*=comb(pc[r],k);}
    s += (w/comb(46,3)) * PAIR_TRIPLE[pidx*TRIPLES.length+j];
  }
  if(suit(d[0])===suit(d[1])){const t=suit(d[0]);const nt=pool.filter(c=>suit(c)===t).length;if(nt>=3)s+=5*comb(nt,3)/comb(46,3);}
  for(let t=0;t<4;t++){const J=4*(11-1)+t;const nt=pool.filter(c=>suit(c)===t).length;
    if(d.includes(J))s+=nt/46; else if(pool.includes(J))s+=(2/46)*((nt-1)/45);}
  return s;
}
function cribTerm(d,pool){
  if(state.model==="mu0")return cribExact(d,pool);
  const a=rank(d[0]),b=rank(d[1]); const idx=pairIndex(a,b);
  return (state.model==="mu1"?DATA.mu1: DATA.mu2)[idx];
}
function update(){
  const cards=[...state.sel].sort((a,b)=>a-b);
  document.getElementById("count").textContent=cards.length+" / 6 cards";
  const modelLabel={mu0:"μ0 uniform (exact)",mu1:"μ1 self-interested (rank table)",mu2:"μ2 adversarial-oracle bound (rank table)"}[state.model];
  document.getElementById("modelLabel").textContent=modelLabel;
  document.getElementById("roleLabel").textContent=state.role==="dealer"?"dealer (σ=+1)":"non-dealer (σ=−1)";
  const tbody=document.querySelector("#out tbody"); tbody.innerHTML="";
  const warning=document.getElementById("warning");
  if(cards.length!==6){warning.hidden=true;return;}
  const pool=[];for(let c=0;c<52;c++)if(!cards.includes(c))pool.push(c);
  const sign=state.role==="dealer"?1:-1;
  const rows=[]; const argmax={};
  for(let a=0;a<6;a++)for(let b=a+1;b<6;b++){
    const d=[cards[a],cards[b]];const keep=cards.filter(c=>!d.includes(c));
    let u=0;for(const s of pool)u+=score5(keep,s);u/=46;
    const ct=cribTerm(d,pool);const obj=u+sign*ct;
    rows.push({d,keep,u,ct,obj});
  }
  // disagreement across models, rank-table models use their own objective
  for(const m of ["mu0","mu1","mu2"]){
    state.model=m; let best=null,bv=-1e9;
    for(let a=0;a<6;a++)for(let b=a+1;b<6;b++){
      const d=[cards[a],cards[b]];const keep=cards.filter(c=>!d.includes(c));
      let u=0;for(const s of pool)u+=score5(keep,s);u/=46;
      const obj=u+sign*cribTerm(d,pool); if(obj>bv){bv=obj;best=d.slice().sort((x,y)=>x-y).join(",");}
    }
    argmax[m]=best;
  }
  state.model=document.getElementById("model").value;
  const vals=new Set(Object.values(argmax));
  if(vals.size>1){warning.hidden=false;warning.innerHTML="<strong>Models disagree on the argmax.</strong> "+Object.entries(argmax).map(([k,v])=>k+": "+(v===""?"—":v.split(",").map(c=>RANKNAMES[rank(+c)]+SUITS[suit(+c)]).join(" "))).join(" &middot; ")+" &middot; see crib_model_sensitivity.csv";}
  else warning.hidden=true;
  rows.sort((x,y)=>y.obj-x.obj);
  for(const r of rows){
    const tr=document.createElement("tr");
    tr.innerHTML=`<td>${r.d.map(c=>RANKNAMES[rank(c)]+SUITS[suit(c)]).join(" ")}</td>
      <td>${r.keep.map(c=>RANKNAMES[rank(c)]+SUITS[suit(c)]).join(" ")}</td>
      <td>${r.u.toFixed(3)}</td><td>${r.ct.toFixed(3)}</td><td>${r.obj.toFixed(3)}</td>
      <td>${starterGrid(r.keep,pool)}</td>`;
    tbody.appendChild(tr);
  }
}
function starterGrid(keep,pool){
  let cells="";
  for(let r=1;r<=13;r++)for(let s=0;s<4;s++){
    const c=4*(r-1)+s; const sc=pool.includes(c)?score5(keep,c):null;
    cells+=`<span title="${RANKNAMES[r]}${SUITS[s]}: ${sc===null?"held":sc}" style="display:inline-block;width:7px;height:7px;margin:1px;background:${sc===null?"#ddd":sc>=8?"#0072B2":sc>=4?"#56B4E9":sc>0?"#E69F00":"#f4f4f4"}"></span>`;
  }
  return `<span style="white-space:nowrap">${cells}</span>`;
}
function buildCards(){
  const grid=document.getElementById("cards"); grid.innerHTML="";
  for(let r=1;r<=13;r++)for(let s=0;s<4;s++){
    const id=4*(r-1)+s; const b=document.createElement("button");
    b.className="card"; b.type="button"; b.textContent=RANKNAMES[r]+SUITS[s];
    b.setAttribute("aria-pressed","false"); b.dataset.id=id; b.tabIndex=0;
    b.addEventListener("click",()=>toggle(id));
    b.addEventListener("keydown",e=>{
      if(e.key==="Enter"||e.key===" "){e.preventDefault();toggle(id);}
      else if(e.key==="ArrowRight"){e.preventDefault();focusCard(id+1);}
      else if(e.key==="ArrowLeft"){e.preventDefault();focusCard(id-1);}
      else if(e.key==="ArrowDown"){e.preventDefault();focusCard(id+4);}
      else if(e.key==="ArrowUp"){e.preventDefault();focusCard(id-4);}
    });
    grid.appendChild(b);
  }
}
function focusCard(id){const el=document.querySelector(`.card[data-id="${Math.max(0,Math.min(51,id))}"]`);if(el)el.focus();}
function toggle(id){if(state.sel.has(id))state.sel.delete(id);else if(state.sel.size<6)state.sel.add(id);else return;
  for(const b of document.querySelectorAll(".card"))b.setAttribute("aria-pressed",state.sel.has(+b.dataset.id)?"true":"false");update();}
document.getElementById("role").addEventListener("change",e=>{state.role=e.target.value;update();});
document.getElementById("model").addEventListener("change",e=>{state.model=e.target.value;update();});
buildCards(); update();
</script></body></html>
"""


def write_explorer(path: Path):
    data = _explorer_data()
    payload = json.dumps(data, separators=(",", ":"))
    path.write_text(EXPLORER_HTML.replace("__DATA__", payload), encoding="utf-8")


def write_report(summaries: Path, reports: Path, mode: str = "smoke"):
    summaries = Path(summaries)
    reports = Path(reports)
    reports.mkdir(parents=True, exist_ok=True)
    headline = {}
    if (summaries / "headline.json").exists():
        headline = json.loads((summaries / "headline.json").read_text(encoding="utf-8"))
    decomp = _read_csv(summaries / "decomposition.csv")
    comps = _read_csv(summaries / "comparisons.csv")
    rows_html = ""
    for r in decomp:
        rows_html += (
            f"<tr><td>{html.escape(r['component'])}</td><td>{r['estimate']}</td>"
            f"<td>[{r['ci_lo']}, {r['ci_hi']}]</td><td>{r['share']}</td></tr>"
        )
    comps_html = ""
    for r in comps:
        comps_html += (
            f"<tr><td>{html.escape(r['comparison'])}</td><td>{r['estimate']}</td>"
            f"<td>[{r['ci_lo']}, {r['ci_hi']}]</td><td>[{r['adjusted_lo']}, {r['adjusted_hi']}]</td>"
            f"<td>{html.escape(r['family'])}</td><td>{r['effect_dz']}</td></tr>"
        )
    figures = sorted((reports.parent / "figures").glob("fig*.png"))
    n_pairs = headline.get("n_pairs", "—")
    loss_n = 200 if mode != "smoke" else 40
    census_n = 1000 if mode != "smoke" else 40
    pimc_n = 1000 if mode != "smoke" else 40
    captions = {
        "fig01_total_gap.png": (
            f"Total gap T in points per game with its 95% paired-bootstrap "
            f"interval; n = {n_pairs} pairs."
        ),
        "fig02_decomposition.png": (
            f"T split into A, B and C with 95% paired-bootstrap intervals; "
            f"n = {n_pairs} pairs."
        ),
        "fig03_loss_distribution.png": (
            f"ECDF of per-deal discard loss by policy level; n = {loss_n} deals; "
            f"no interval."
        ),
        "fig04_keep_ev_surface.png": (
            "Mean hand expectation U(H,K) in points per hand for keeps whose two "
            "lowest ranks are (a,b), pooled over all 270,725 keeps; no interval."
        ),
        "fig05_crib_model.png": (
            f"Hand-conditioning component B(m) in points per game with 95% "
            f"intervals; n = {census_n} sampled hands; two models."
        ),
        "fig06_pegging.png": (
            f"Pegging points per deal under greedy, exact and PIMC pegging; "
            f"n = {n_pairs} pairs; no interval on the bars."
        ),
        "fig07_explorer_fallback.png": (
            "Static explorer fallback: the 15 keep/discard rows for one documented "
            "hand; no interval."
        ),
    }
    figs_html = "".join(
        f'<figure><img src="../figures/{f.name}" alt="{f.name}" style="max-width:100%">'
        f"<figcaption>{html.escape(captions.get(f.name, f.name))}</figcaption></figure>"
        for f in figures
    )
    model_line = ""
    if "model_bound" in headline:
        model_line = (
            f"<p>Model bound: B-only <strong>{headline['model_bound']}</strong>; "
            f"discard-null (A+B) bound <strong>{headline.get('discard_null_bound','—')}</strong>; "
            f"arm resolution <strong>{headline.get('model_resolution','—')}</strong> "
            "points per game at 2,400 pairs. Bounded, not excluded.</p>"
        )
    title = "Cribbage exact crib value — smoke report" if mode == "smoke" else "Cribbage exact crib value — report"
    body = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>{title}</title>
<style>body{{font:15px/1.5 system-ui,sans-serif;max-width:980px;margin:2rem auto;padding:0 1rem;color:#1b1b1b}}
table{{border-collapse:collapse;width:100%;margin:1rem 0}}th,td{{border-bottom:1px solid #ddd;padding:.35rem .5rem;text-align:right}}
th:first-child,td:first-child{{text-align:left}}figure{{margin:1.5rem 0}}figcaption{{color:#555;font-size:.85rem}}
.warn{{background:#fff3cd;border:1px solid #e0b100;padding:.6rem .8rem;border-radius:6px}}</style></head>
<body><h1>{title}</h1>
<p>Smoke results are never findings. This report is a schema and reproducibility check; the full campaign is run separately.</p>
<p>n_pairs = {headline.get('n_pairs','—')}; n_games = {headline.get('n_games','—')}; master seed = {headline.get('master_seed','—')}</p>
<div class="warn">T includes pegging C. The discard-only gain is A+B. The exact policy is clairvoyant in pegging and conditional on the declared crib model; it is not perfect cribbage.</div>
{model_line}
<h2>Decomposition (A+B is the primary result)</h2><table><thead><tr><th>component</th><th>points/game</th><th>95% CI</th><th>share</th></tr></thead><tbody>{rows_html}</tbody></table>
<h2>Comparisons</h2><table><thead><tr><th>comparison</th><th>estimate</th><th>95% CI</th><th>adjusted CI</th><th>family</th><th>d_z</th></tr></thead><tbody>{comps_html}</tbody></table>
<h2>Figures</h2>{figs_html}
<p><a href="explorer.html">Open the interactive discard explorer</a> (self-contained, works from file://).</p>
</body></html>"""
    (reports / "index.html").write_text(body, encoding="utf-8")
    write_explorer(reports / "explorer.html")
