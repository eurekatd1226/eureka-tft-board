#!/usr/bin/env python3
"""Generate static TFT board page (index.html) from board-data.json. Stdlib only."""
import json, html, re, sys, os

SRC = sys.argv[1] if len(sys.argv) > 1 else "board-data.json"
OUT = sys.argv[2] if len(sys.argv) > 2 else "index.html"

data = json.load(open(SRC, encoding="utf-8"))
cards = data.get("cards", [])
stats = sorted(data.get("stats", []), key=lambda s: s.get("avgPlace") or 99)
np_ = data.get("nextPatch") or {}
meta = data.get("meta") or {}

CAT = {"na": "NAプロ", "cn": "中国", "ja": "日本語解説", "patch": "パッチ",
       "tournament": "大会", "stats": "統計", "kr": "韓国"}

def esc(s):
    return html.escape(str(s or ""))

def body_html(text):
    out = []
    for line in str(text or "").split("\n"):
        line = line.strip()
        if not line:
            continue
        line = esc(line)
        line = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", line)
        if line.startswith("・"):
            out.append(f"<li>{line[1:]}</li>")
        elif line.startswith("※"):
            out.append(f'<p class="note">{line}</p>')
        else:
            out.append(f"<p>{line}</p>")
    # wrap consecutive li
    res, buf = [], []
    for x in out:
        if x.startswith("<li>"):
            buf.append(x)
        else:
            if buf:
                res.append("<ul>" + "".join(buf) + "</ul>"); buf = []
            res.append(x)
    if buf:
        res.append("<ul>" + "".join(buf) + "</ul>")
    return "".join(res)

cats_present = []
for c in cards:
    k = c.get("category") or "other"
    if k not in cats_present:
        cats_present.append(k)

tabs = ['<button class="tab active" data-cat="all">すべて</button>']
for k in cats_present:
    tabs.append(f'<button class="tab" data-cat="{esc(k)}">{esc(CAT.get(k, k))}</button>')

card_html = []
for c in cards:
    cat = c.get("category") or "other"
    search = esc((c.get("title","") + " " + c.get("body","") + " " + " ".join(c.get("champions") or [])).lower())
    card_html.append(f'''<article class="card" data-cat="{esc(cat)}" data-search="{search}">
<div class="meta"><span class="date">{esc(c.get("dateLabel"))}</span><span class="patch">{esc(c.get("patchLabel"))}</span><span class="cat">{esc(CAT.get(cat, cat))}</span></div>
<h3>{esc(c.get("title"))}</h3>
<div class="body">{body_html(c.get("body"))}</div>
<div class="foot"><span class="conf">確かめた範囲: {esc(c.get("confidence"))}</span><a href="{esc(c.get("sourceUrl"))}" target="_blank" rel="noopener">出典: {esc(c.get("sourceLabel"))}</a></div>
</article>''')

stat_rows = []
for s in stats:
    board = "、".join(s.get("board") or [])
    stat_rows.append(f'''<tr><td>{esc(s.get("avgPlace"))}</td><td><a href="{esc(s.get("sourceUrl"))}" target="_blank" rel="noopener">{esc(s.get("comp"))}</a><div class="board">{esc(board)}</div></td><td>{esc(s.get("top4Rate"))}%</td><td>{esc(s.get("winRate"))}%</td><td>{esc(s.get("sourceLabel"))}</td></tr>''')

np_cats = "".join(
    f'<li>{esc(g.get("label"))}: {esc(g.get("count"))}件</li>' for g in (np_.get("categories") or [])
)

page = f'''<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>ユリーカ用TFTまとめ（共有版）</title>
<style>
:root{{--bg:#161824;--card:#202336;--line:#343a55;--tx:#eef0f7;--mut:#a7aec7;--acc:#8fb7ff}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--tx);font-family:"Hiragino Kaku Gothic ProN","Noto Sans JP",sans-serif;line-height:1.65}}
.wrap{{max-width:920px;margin:0 auto;padding:20px 14px 60px}}
h1{{font-size:26px;margin:8px 0 4px}}.sub{{color:var(--mut);font-size:14px}}
.panel{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px;margin:18px 0}}
.panel h2{{margin:0 0 8px;font-size:19px}}
.tabs{{display:flex;flex-wrap:wrap;gap:8px;margin:16px 0 10px}}
.tab{{background:#262b44;color:var(--tx);border:1px solid var(--line);border-radius:999px;padding:6px 14px;cursor:pointer;font-size:14px}}
.tab.active{{background:var(--acc);color:#10131f;border-color:var(--acc);font-weight:700}}
input[type=search]{{width:100%;padding:10px 12px;border-radius:10px;border:1px solid var(--line);background:#1b1e30;color:var(--tx);font-size:15px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px;margin:14px 0}}
.card h3{{margin:6px 0 8px;font-size:17px;line-height:1.5}}
.meta{{display:flex;gap:8px;flex-wrap:wrap;font-size:12px;color:var(--mut)}}
.meta span{{border:1px solid var(--line);border-radius:999px;padding:2px 9px}}
.body p{{margin:6px 0}}.body ul{{margin:6px 0;padding-left:20px}}.body .note{{color:var(--mut);font-size:13px}}
.foot{{margin-top:10px;font-size:13px;color:var(--mut);display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap}}
a{{color:var(--acc);text-decoration:none}}a:hover{{text-decoration:underline}}
table{{width:100%;border-collapse:collapse;font-size:14px}}th,td{{border-bottom:1px solid var(--line);padding:8px 6px;text-align:left;vertical-align:top}}
.board{{color:var(--mut);font-size:12px;margin-top:2px}}
.count{{color:var(--mut);font-size:13px;margin:8px 0}}
</style></head><body><div class="wrap">
<h1>ユリーカ用TFTまとめ（共有版）</h1>
<div class="sub">最終確認: {esc(meta.get("last_check"))} ／ {esc(meta.get("patch_status"))}</div>

<div class="panel"><h2>次パッチ {esc(np_.get("version"))}</h2>
<p>{esc(np_.get("scheduleJst"))}</p>
<p>{esc(np_.get("contentsNote"))}</p>
<ul>{np_cats}</ul>
<p><a href="{esc(np_.get("sourceUrl"))}" target="_blank" rel="noopener">出典: {esc(np_.get("sourceLabel"))}</a></p></div>

<div class="panel"><h2>構成統計（平均順位順）</h2>
<p class="sub">{esc(meta.get("stats_note"))}</p>
<table><thead><tr><th>平均順位</th><th>構成</th><th>Top4</th><th>1位</th><th>出典</th></tr></thead>
<tbody>{''.join(stat_rows)}</tbody></table></div>

<h2 style="margin-top:26px">最新情報カード</h2>
<div class="tabs">{''.join(tabs)}</div>
<input type="search" id="q" placeholder="キーワード検索（チャンピオン名・本文）">
<div class="count" id="count"></div>
<div id="cards">{''.join(card_html)}</div>
</div>
<script>
const cards=[...document.querySelectorAll('.card')];let cat='all';
function apply(){{const q=document.getElementById('q').value.trim().toLowerCase();let n=0;
cards.forEach(c=>{{const ok=(cat==='all'||c.dataset.cat===cat)&&(!q||c.dataset.search.includes(q));c.style.display=ok?'':'none';if(ok)n++;}});
document.getElementById('count').textContent=n+'件';}}
document.querySelectorAll('.tab').forEach(t=>t.addEventListener('click',()=>{{document.querySelectorAll('.tab').forEach(x=>x.classList.remove('active'));t.classList.add('active');cat=t.dataset.cat;apply();}}));
document.getElementById('q').addEventListener('input',apply);apply();
</script></body></html>'''

open(OUT, "w", encoding="utf-8").write(page)
print(f"wrote {OUT}: cards={len(cards)} stats={len(stats)} bytes={len(page.encode('utf-8'))}")
