#!/usr/bin/env python3
"""Generate the shared TFT board page (index.html) from board-data.json.

Mirrors the look of the Muse board space (warm theme, unified comp table,
freshness groups, next-patch section). Stdlib only; champion JP names and
icons come from champions.json (Data Dragon). Run: python generate_board.py
[board-data.json] [index.html]
"""
import json, html, re, sys
from datetime import date, datetime, timezone, timedelta

SRC = sys.argv[1] if len(sys.argv) > 1 else "board-data.json"
OUT = sys.argv[2] if len(sys.argv) > 2 else "index.html"
JST = timezone(timedelta(hours=9))
TODAY = datetime.now(JST).date()

data = json.load(open(SRC, encoding="utf-8"))
CHAMPS = json.load(open("champions.json", encoding="utf-8"))
try:
    ICONS = json.load(open("icons.json", encoding="utf-8"))
except Exception:
    ICONS = {"champions": {}, "sources": {}}
CH_ICONS = ICONS.get("champions") or {}
SRC_ICONS = ICONS.get("sources") or {}

# Extract board icons as files so the page stays light and icons cache.
import base64, os
def _slug(s):
    return re.sub(r"[^A-Za-z0-9]+", "-", str(s)).strip("-").lower()
def _extract(mapping, subdir):
    out = {}
    d = os.path.join(os.path.dirname(os.path.abspath(OUT)), "icons", subdir)
    os.makedirs(d, exist_ok=True)
    for k, uri in mapping.items():
        if not isinstance(uri, str) or not uri.startswith("data:"):
            continue
        b64 = uri.split(",", 1)[-1]
        fn = _slug(k) + ".webp"
        with open(os.path.join(d, fn), "wb") as f:
            f.write(base64.b64decode(b64))
        out[k] = f"icons/{subdir}/{fn}"
    return out
CH_ICON_FILES = _extract(CH_ICONS, "champions")
SRC_ICON_FILES = _extract(SRC_ICONS, "sources")
cards = [c for c in data.get("cards", [])]
stats = data.get("stats", [])
meta = data.get("meta") or {}
np_raw = meta.get("next_patch") or data.get("nextPatch") or {}
np_ = json.loads(np_raw) if isinstance(np_raw, str) else np_raw
patch_status = meta.get("patch_status") or ""
m = re.search(r"(\d+\.\d+[a-z]?)", patch_status)
CURRENT_PATCH = m.group(1) if m else ""

CAT = {"na": ("NAプロ", "#c2410c"), "cn": ("中国", "#b91c1c"), "ja": ("日本語解説", "#0e7490"),
       "patch": ("パッチ", "#b45309"), "tournament": ("大会", "#6d28d9"), "stats": ("統計", "#15803d"),
       "kr": ("韓国", "#2563eb")}
MOBILE_SOURCES = ("Data TFT", "DataTFT", "金铲铲", "Golden Spatula")

def esc(s):
    return html.escape(str(s or ""))

def jp(name):
    return (CHAMPS.get(name) or {}).get("jp") or name

def icon_url(name):
    return CH_ICON_FILES.get(name) or (CHAMPS.get(name) or {}).get("icon") or ""

def champ_icon(name, size, round_=False, ring=False):
    u = icon_url(name)
    cls = "ci" + (" rnd" if round_ else "") + (" ring" if ring else "")
    if u:
        return f'<img class="{cls}" style="width:{size}px;height:{size}px" src="{esc(u)}" alt="{esc(jp(name))}" loading="lazy">'
    return f'<span class="{cls} tile" style="width:{size}px;height:{size}px">{esc(jp(name)[:1])}</span>'

def champ_with_name(name, size):
    return (f'<span class="cwn">{champ_icon(name, size)}'
            f'<span class="cwn-n">{esc(jp(name))}</span></span>')

def source_tile(label, size):
    return f'<span class="stile" style="width:{size}px;height:{size}px">{esc(str(label)[:2])}</span>'

def source_icon(key_or_label, size, label=""):
    u = SRC_ICON_FILES.get(key_or_label or "") or SRC_ICON_FILES.get(label or "")
    if u:
        return f'<img class="sicon" style="width:{size}px;height:{size}px" src="{esc(u)}" alt="{esc(label or key_or_label)}" loading="lazy">'
    return source_tile(label or key_or_label, size)

def parse_dates(text):
    return [(int(a), int(b)) for a, b in re.findall(r"(\d{1,2})/(\d{1,2})", str(text or ""))]

def latest_date(text):
    ds = parse_dates(text)
    if not ds:
        return None
    mo, da = ds[-1]
    try:
        d = date(TODAY.year, mo, da)
    except ValueError:
        return None
    if (d - TODAY).days > 180:
        d = date(TODAY.year - 1, mo, da)
    return d

def age_label(d):
    if d is None:
        return None
    age = (TODAY - d).days
    if age < 0:
        return f"{-age}日後"
    if age == 0:
        return "今日"
    if age == 1:
        return "昨日"
    if age >= 7:
        return "古い情報"
    return f"{age}日前"

def date_badge(text, confirm_only=False, prefix=""):
    d = latest_date(text)
    if confirm_only:
        lab = f"投稿日不明・{d.month}/{d.day}確認" if d else "投稿日不明"
        return f'<span class="badge dashed">{esc(lab)}</span>'
    if d is None:
        return '<span class="badge dashed">投稿日不明</span>'
    age = (TODAY - d).days
    cls = "badge fresh" if age <= 1 else ("badge old" if age >= 7 else "badge")
    return f'<span class="{cls}">{esc(prefix)}{d.month}/{d.day}・{age_label(d)}</span>'

def is_confirm_only(c):
    dl = str(c.get("dateLabel") or "")
    return "確認" in dl and "投稿" not in dl

def jp_comp_name(s):
    if s.get("displayName"):
        return s["displayName"]
    name = s.get("comp") or ""
    for en in sorted(CHAMPS, key=len, reverse=True):
        name = name.replace(en, jp(en))
    return name

def is_mobile(s):
    return any(k in str(s.get("sourceLabel") or "") for k in MOBILE_SOURCES)

def site_link(s):
    url = s.get("sourceUrl") or ""
    label = s.get("sourceLabel") or "出典"
    specific = bool(re.search(r"/comps?/[^/?#]+", url)) or "comp=" in url
    if specific:
        return f'<a href="{esc(url)}" target="_blank" rel="noopener">{esc(label)}でこの構成を見る ↗</a>', ""
    return (f'<a href="{esc(url)}" target="_blank" rel="noopener">{esc(label)}の構成一覧で見る ↗</a>',
            "リンク先は構成一覧です。構成名で探してください。")

# ---------- stats unification ----------
pc = [s for s in stats if not is_mobile(s)]
mobile = [s for s in stats if is_mobile(s)]
groups = []
for s in pc:
    placed = False
    for g in groups:
        rep = g[0]
        if s.get("groupKey") and rep.get("groupKey") and s["groupKey"] == rep["groupKey"]:
            g.append(s); placed = True; break
        sb, rb = set(s.get("board") or []), set(rep.get("board") or [])
        if sb and rb and (sb <= rb or rb <= sb):
            g.append(s); placed = True; break
    if not placed:
        groups.append([s])

def primary(g):
    for s in g:
        if "MetaTFT" in str(s.get("sourceLabel")):
            return s
    return min(g, key=lambda s: s.get("avgPlace") or 99)

groups.sort(key=lambda g: primary(g).get("avgPlace") or 99)

def comp_row(g):
    p = primary(g)
    board = p.get("board") or []
    icons = "".join(champ_icon(n, 28, ring=True) for n in board[:3]) or \
        f'<span class="ci tile" style="width:32px;height:32px">{esc(jp_comp_name(p)[:1])}</span>'
    d = latest_date(p.get("scopeLabel"))
    old = d is not None and (TODAY - d).days >= 7
    sites = "".join(site_row(s) for s in sorted(g, key=lambda s: (0 if s is p else 1, s.get("avgPlace") or 99)))
    board_html = ""
    if board:
        board_html = '<div class="boardicons">' + "".join(champ_with_name(n, 34) for n in board) + "</div>"
    traits = f'<div class="traits">発動特性: {esc(p.get("traits"))}</div>' if p.get("traits") else ""
    match = f'<span class="matchpill">{len(g)}サイト一致</span>' if len(g) >= 2 else ""
    oldnote = '<div class="oldnote">古い情報なので今の環境とは限らない</div>' if old else ""
    top4 = f'<span class="top4">上位4位 {esc(p.get("top4Rate"))}%</span>' if p.get("top4Rate") is not None else ""
    return f'''<div class="comprow{" old" if old else ""}">
<button class="comphead" type="button"><span class="icons">{icons}</span><span class="compname">{esc(jp_comp_name(p))}</span>{top4}{date_badge(p.get("scopeLabel"))}<span class="avg">{(p.get("avgPlace") or 0):.2f}</span><span class="chev">▾</span></button>
<div class="compdetail"><div class="dim12">元の構成名: {esc(p.get("comp"))} {match}</div>{oldnote}{board_html}{traits}{sites}</div></div>'''

def site_row(s):
    link, note = site_link(s)
    nums = []
    if s.get("top4Rate") is not None: nums.append(f'上位4位 {s["top4Rate"]}%')
    if s.get("winRate") is not None: nums.append(f'勝率 {s["winRate"]}%')
    if s.get("pickRate") is not None: nums.append(f'使用 {s["pickRate"]}%')
    return f'''<div class="siterow"><div class="siteleft">{source_icon(s.get("sourceLabel"), 22)}<strong>{esc(s.get("sourceLabel"))}</strong><span>{esc(jp_comp_name(s))}</span>{date_badge(s.get("scopeLabel"))}
<div class="dim12">対象: {esc(s.get("scopeLabel"))}　{"　".join(nums)}</div><div>{link}</div>{f'<div class="dim12">{esc(note)}</div>' if note else ""}</div>
<div class="siteavg"><span class="avg">{(s.get("avgPlace") or 0):.2f}</span><span class="dim10">平均順位</span></div></div>'''

stats_html = "".join(comp_row(g) for g in groups)

mobile_html = ""
if mobile:
    mrows = ""
    for s in sorted(mobile, key=lambda s: s.get("avgPlace") or 99):
        icons = "".join(champ_icon(n, 28, ring=True) for n in (s.get("board") or [])[:2])
        mrows += f'''<div class="comprow"><button class="comphead" type="button"><span class="icons">{icons}</span><span class="compname">{esc(jp_comp_name(s))}</span>{date_badge(s.get("scopeLabel"))}<span class="avg">{(s.get("avgPlace") or 0):.2f}</span><span class="chev">▾</span></button>
<div class="compdetail">{site_row(s)}</div></div>'''
    mobile_html = f'''<h3 class="mobilehead">モバイル版の参考値（PC版とは比較しない）</h3>
<div class="mobilebox"><div class="mobilemeta">{source_icon("Data TFT", 28)}<strong>Data TFT</strong><span class="goldpill">モバイル版（Golden Spatula）の参考値</span></div>{mrows}</div>'''

# ---------- next patch ----------
def np_entry(e):
    name = e.get("name") or ""
    icon = champ_icon(name, 44, round_=True) if name in CHAMPS else \
        f'<span class="ci rnd tile" style="width:44px;height:44px">{esc(name[:1])}</span>'
    return f'<div class="npentry"><div class="npleft">{icon}<span class="npname">{esc(jp(name))}</span></div><div class="nptext">{esc(e.get("text"))}</div></div>'

GROUP_STYLE = {"強化": ("↗", "#15803d"), "弱体化": ("↘", "#b91c1c"), "調整": ("⇄", "#9a6206"),
               "追加": ("＋", "#15803d"), "削除": ("－", "#b91c1c"), "変更": ("・", "#7c5a3e")}
np_tabs, np_panels = "", ""
for i, cat in enumerate(np_.get("categories") or []):
    label = cat.get("label") or ""
    entries = cat.get("entries") or []
    np_tabs += f'<button class="nptab{" active" if i == 0 else ""}" data-np="{i}">{esc(label)} {len(entries)}</button>'
    inner = ""
    for g in cat.get("groups") or []:
        gl = g.get("label") or ""
        sym, color = GROUP_STYLE.get(gl, ("・", "#7c5a3e"))
        inner += f'<div class="npgroup" style="color:{color}">{sym} {esc(gl)} {len(g.get("entries") or [])}</div>'
        inner += "".join(np_entry(e) for e in g.get("entries") or [])
    if not inner:
        inner = "".join(np_entry(e) for e in entries)
    np_panels += f'<div class="nppanel" data-np="{i}"{" hidden" if i else ""}>{inner}</div>'

np_html = f'''<section class="cardbox npbox"><button class="nphead" type="button"><span><span class="nptitle">{esc(np_.get("version"))} パッチ情報</span>
<span class="dim12 block">次回パッチ予定: {esc(np_.get("scheduleJst"))}・予定内容 {esc(np_.get("contentsLabel"))}</span></span><span class="chev accent">▾</span></button>
<div class="npbody" hidden>
<p>次回パッチ予定時間（JST）: {esc(np_.get("scheduleJst"))}（{esc(np_.get("scheduleNote"))}） <a href="{esc(np_.get("scheduleUrl"))}" target="_blank" rel="noopener">公式スケジュール ↗</a></p>
<p>予定内容 {esc(np_.get("contentsLabel"))}（出典: {esc(np_.get("sourceLabel"))}） <a href="{esc(np_.get("sourceUrl"))}" target="_blank" rel="noopener">{esc(np_.get("sourceLabel"))}で見る ↗</a></p>
<p class="dim12">{esc(np_.get("contentsNote"))}</p>
<div class="nptabs">{np_tabs}</div>{np_panels}</div></section>''' if np_ else ""

# ---------- cards ----------
def body_html(text):
    lines = [ln.strip() for ln in str(text or "").split("\n") if ln.strip()]
    out = []
    for i, line in enumerate(lines):
        line = esc(line)
        line = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", line)
        line = re.sub(r"(https?://[^\s<]+)", r'<a href="\1" target="_blank" rel="noopener">\1</a>', line)
        if line.startswith("・"):
            out.append(f'<li>{line[1:]}</li>')
        elif line.startswith("※"):
            out.append(f'<p class="note">{line}</p>')
        elif i == 0:
            out.append(f'<p class="lead">{line}</p>')
        else:
            out.append(f"<p>{line}</p>")
    res, buf = [], []
    for x in out:
        if x.startswith("<li>"):
            buf.append(x)
        else:
            if buf: res.append("<ul>" + "".join(buf) + "</ul>"); buf = []
            res.append(x)
    if buf: res.append("<ul>" + "".join(buf) + "</ul>")
    return "".join(res)

def card_group(c):
    if CURRENT_PATCH and c.get("patchLabel") and CURRENT_PATCH not in str(c["patchLabel"]) and \
       str(c["patchLabel"]) not in (np_.get("version") or ""):
        return "oldpatch"
    if is_confirm_only(c):
        return "unknown"
    d = latest_date(c.get("dateLabel"))
    if d is None:
        return "unknown"
    return "old" if (TODAY - d).days >= 7 else "recent"

def card_html(c):
    cat = c.get("category") or "other"
    cname, ccolor = CAT.get(cat, (cat, "#7c5a3e"))
    grp = card_group(c)
    patch = str(c.get("patchLabel") or "")
    if patch == CURRENT_PATCH:
        ppill = f'<span class="ppill">{esc(patch)}</span>'
    elif patch == (np_.get("version") or ""):
        ppill = f'<span class="ppill next">次パッチ {esc(patch)}</span>'
    elif patch:
        ppill = f'<span class="ppill old">旧パッチ {esc(patch)}</span>'
    else:
        ppill = ""
    conf = f'<span class="goldpill">{esc(c.get("confidence"))}</span>' if c.get("confidence") else ""
    mob = '<span class="goldpill">モバイル版（Golden Spatula）の参考値</span>' if \
        any(k in str(c.get("sourceLabel") or "") for k in MOBILE_SOURCES) else ""
    champs = "".join(champ_with_name(n, 38) for n in (c.get("champions") or []))
    warn = ""
    if grp == "oldpatch":
        warn = f'<p class="warn">旧パッチ {esc(patch)} の情報。現行パッチ {esc(CURRENT_PATCH)} では通用しない部分があるかもしれない。</p>'
    elif grp == "old":
        warn = '<p class="warn">7日以上前の情報。今の環境とは限らない。</p>'
    elif grp == "unknown":
        warn = '<p class="warn">投稿日が分からず、確認日だけの情報。新着とは限らない。</p>'
    search = esc((str(c.get("title")) + " " + str(c.get("body")) + " " + str(c.get("sourceLabel")) +
                  " " + " ".join(c.get("champions") or []) + " " +
                  " ".join(jp(n) for n in (c.get("champions") or []))).lower())
    return f'''<article class="infocard{" dimcard" if grp != "recent" else ""}" data-cat="{esc(cat)}" data-patch="{esc(patch)}" data-group="{grp}" data-search="{search}">
<button class="cardhead" type="button">{source_icon(c.get("sourceKey"), 40, c.get("sourceLabel"))}
<span class="cardmain"><span class="metarow"><span style="color:{ccolor}">● {esc(cname)}</span>{date_badge(c.get("dateLabel"), is_confirm_only(c), "投稿 ")}{ppill}{conf}{mob}</span>
<span class="cardtitle">{esc(c.get("title"))}</span>
<span class="cardfoot"><span class="champrow">{champs}</span><span class="srcpill">出典 ↗</span></span></span><span class="chev">▾</span></button>
<div class="carddetail">{warn}{body_html(c.get("body"))}
<p class="dim12">投稿日: {esc(c.get("dateLabel"))}・パッチ {esc(patch)}<br>出典: {esc(c.get("sourceLabel"))}　<a href="{esc(c.get("sourceUrl"))}" target="_blank" rel="noopener">元の投稿を開く ↗</a></p></div></article>'''

def card_sort_key(c):
    d = latest_date(c.get("dateLabel"))
    return (d.toordinal() if d else 0, c.get("id") or 0)

cards_sorted = sorted(cards, key=card_sort_key, reverse=True)
GROUP_HEADS = {"recent": "", "unknown": "投稿日不明（確認日のみ）— 新着とは限らない",
               "old": "古い情報（7日以上前）— 今の環境とは限らない",
               "oldpatch": f"旧パッチの情報（現行 {CURRENT_PATCH}とは分けて表示）"}
cards_html = ""
for grp in ("recent", "unknown", "old", "oldpatch"):
    members = [c for c in cards_sorted if card_group(c) == grp]
    if not members:
        continue
    if GROUP_HEADS[grp]:
        cards_html += f'<h3 class="grouphead" data-group="{grp}">{esc(GROUP_HEADS[grp])}</h3>'
    cards_html += "".join(card_html(c) for c in members)

counts = {g: sum(1 for c in cards if card_group(c) == g) for g in GROUP_HEADS}
summary = (f'投稿日の新しい順。直近7日以内 {counts["recent"]}件／投稿日不明（確認日のみ）{counts["unknown"]}件／'
           f'7日以上前 {counts["old"]}件は下の「古い情報」に分けた／旧パッチ {counts["oldpatch"]}件。'
           '投稿日は各カードの左上に「投稿 ○/○・○日前」で表示し、確認日しか分からないものは新着扱いしない。')

cats_present = []
for c in cards:
    if c.get("category") not in cats_present:
        cats_present.append(c.get("category"))
pills = '<button class="pill active" data-cat="all">すべて</button>'
for k in cats_present:
    nm, col = CAT.get(k, (k, "#7c5a3e"))
    pills += f'<button class="pill" data-cat="{esc(k)}" style="--pc:{col}"><span style="color:{col}">●</span> {esc(nm)}</button>'

patches = sorted({str(c.get("patchLabel")) for c in cards if c.get("patchLabel")})
patch_select = ""
if len(patches) >= 2:
    opts = '<option value="all">パッチすべて</option>' + "".join(
        f'<option value="{esc(p)}">{esc(p)}</option>' for p in patches)
    patch_select = f'<select id="patchsel">{opts}</select>'

SOURCES = [("NAトッププロ", ["Frodan", "Dishsoap", "Robin", "Kiyoon", "Wasian"]),
           ("中継・公式", ["Clement", "TFT", "Riot"]),
           ("中国", ["Bilibili", "DataTFT"]),
           ("統計の裏取り", ["TFTCodex", "MetaTFT", "OP.GG"]),
           ("日本語解説", ["Scilla"])]
sources_html = "".join(
    f'<div class="srcgroup"><span class="srcgname">{esc(g)}</span><span class="srcitems">' +
    "".join(f'<span class="srcitem">{source_icon(n, 44)}<span class="dim10">{esc(n)}</span></span>' for n in items) +
    "</span></div>" for g, items in SOURCES)

page = f'''<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>ユリーカ用TFTまとめ（共有版）</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Zen+Kaku+Gothic+New:wght@400;500;700;900&display=swap" rel="stylesheet">
<style>
:root{{--bg:#fdf1e3;--surface:#fffaf2;--surface2:#fbe2c8;--text:#2e1a0c;--dim:#7c5a3e;--border:#eec9a3;--accent:#c2410c;--gold:#9a6206;--link:#b33e08;--cyan:#0e7490}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--text);font-family:"Zen Kaku Gothic New",sans-serif;line-height:1.65;font-variant-numeric:tabular-nums}}
.wrap{{max-width:768px;margin:0 auto;padding:16px 12px 64px}}
@media(min-width:640px){{.wrap{{padding:16px 16px 64px}}}}
h1{{font-size:24px;font-weight:900;margin:2px 0 6px}}h2{{font-size:18px;font-weight:900;margin:26px 0 10px}}
.label{{color:var(--accent);font-weight:700;font-size:13px}}.dim12{{font-size:12px;color:var(--dim)}}.dim10{{font-size:10px;color:var(--dim)}}
.block{{display:block}}a{{color:var(--link)}}.accent{{color:var(--accent)}}
.cardbox{{background:var(--surface);border:1px solid var(--border);border-radius:14px;padding:14px;margin:14px 0}}
.stathead{{display:flex;justify-content:space-between;background:var(--surface2);border-radius:10px;padding:6px 10px;font-size:11px;font-weight:700;color:var(--dim)}}
.comprow{{border-bottom:1px solid var(--border)}}.comprow.old{{opacity:.7}}
.comphead{{display:flex;align-items:center;gap:8px;width:100%;background:none;border:0;padding:9px 4px;cursor:pointer;font:inherit;color:inherit;text-align:left}}
.icons{{display:flex}}.ci{{border-radius:8px;object-fit:cover}}.ci.ring{{box-shadow:0 0 0 2px var(--surface);margin-left:-8px}}.ci.ring:first-child{{margin-left:0}}
.ci.rnd{{border-radius:50%}}.tile{{display:inline-flex;align-items:center;justify-content:center;background:var(--surface2);color:var(--accent);font-weight:900;border-radius:8px}}
.tile.rnd{{border-radius:50%}}
.compname{{flex:1;font-weight:700;font-size:13px}}@media(min-width:640px){{.compname{{font-size:15px}}}}
.top4{{display:none;font-size:12px;color:var(--dim)}}@media(min-width:640px){{.top4{{display:inline}}}}
.avg{{color:var(--gold);font-weight:900;font-size:17px}}.chev{{color:var(--dim)}}
.badge{{border-radius:999px;background:var(--surface2);color:var(--accent);font-weight:700;font-size:11px;padding:2px 8px;white-space:nowrap}}
.badge.fresh{{background:var(--accent);color:#fff}}.badge.old{{color:var(--dim)}}.badge.dashed{{color:var(--dim);outline:1px dashed var(--dim);outline-offset:-1px}}
.compdetail{{display:none;padding:4px 6px 14px}}.comprow.open .compdetail{{display:block}}.comprow.open .chev{{transform:rotate(180deg)}}
.matchpill{{background:#cffafe;color:#155e75;border-radius:999px;padding:1px 8px;font-size:11px;font-weight:700}}
.oldnote{{font-size:12px;color:var(--dim);margin:4px 0}}
.boardicons{{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0}}
.cwn{{display:inline-flex;flex-direction:column;align-items:center;gap:1px}}.cwn-n{{font-size:10px;color:var(--dim)}}
.traits{{color:var(--cyan);font-weight:700;font-size:12px;margin:6px 0}}
.siterow{{display:flex;justify-content:space-between;gap:10px;border-top:1px solid var(--border);padding:8px 0}}
.siteleft{{display:flex;flex-direction:column;gap:2px}}.siteavg{{display:flex;flex-direction:column;align-items:flex-end}}
.sicon{{border-radius:50%;object-fit:cover;flex:none}}
.stile{{display:inline-flex;align-items:center;justify-content:center;background:var(--surface2);color:var(--accent);font-weight:900;border-radius:50%;font-size:11px;flex:none}}
.mobilehead{{color:var(--gold);font-size:15px;margin:18px 0 8px}}
.mobilebox{{border:1.5px dashed var(--gold);border-radius:14px;padding:12px;background:var(--surface)}}
.mobilemeta{{display:flex;align-items:center;gap:8px;margin-bottom:6px}}
.goldpill{{background:#fef3c7;color:var(--gold);border-radius:999px;padding:1px 8px;font-size:11px;font-weight:700}}
.toggle{{background:none;border:0;color:var(--dim);font-size:11px;cursor:pointer;padding:8px 0}}
.nphead{{display:flex;justify-content:space-between;align-items:center;width:100%;background:none;border:0;cursor:pointer;font:inherit;color:inherit;text-align:left;padding:0}}
.nptitle{{font-size:18px;font-weight:900}}.npbody{{margin-top:10px}}
.nptabs{{display:flex;gap:8px;margin:10px 0}}.nptab{{border:1px solid var(--border);background:var(--surface2);border-radius:999px;padding:4px 12px;cursor:pointer;font:inherit}}
.nptab.active{{background:var(--accent);color:#fff;border-color:var(--accent);font-weight:700}}
.npgroup{{font-weight:900;margin:12px 0 4px}}.npentry{{display:flex;gap:12px;padding:6px 0;border-bottom:1px solid var(--border)}}
.npleft{{width:64px;display:flex;flex-direction:column;align-items:center;gap:2px;flex:none}}.npname{{font-size:11px;font-weight:700}}.nptext{{font-size:14px}}
.pills{{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:10px 0}}
.pill{{border:1px solid var(--border);background:var(--surface);border-radius:999px;padding:5px 12px;cursor:pointer;font:inherit;font-size:13px}}
.pill.active{{background:var(--text);color:var(--bg);font-weight:700}}
.pill.cat-active{{background:var(--surface2);outline:2px solid var(--pc)}}
select,input[type=search]{{border:1px solid var(--border);border-radius:999px;padding:7px 12px;background:var(--surface);font:inherit;font-size:14px}}
input[type=search]{{width:100%}}
.grouphead{{font-size:14px;font-weight:900;color:var(--dim);border-bottom:1px solid var(--border);padding-bottom:4px;margin:20px 0 10px}}
.infocard{{background:var(--surface);border:1px solid var(--border);border-radius:14px;margin:12px 0}}
.infocard.dimcard{{opacity:.75}}
.cardhead{{display:flex;gap:10px;width:100%;background:none;border:0;padding:12px;cursor:pointer;font:inherit;color:inherit;text-align:left;align-items:flex-start}}
.cardmain{{flex:1;display:flex;flex-direction:column;gap:5px;min-width:0}}
.metarow{{display:flex;flex-wrap:wrap;gap:6px;align-items:center;font-size:12px;font-weight:700}}
.ppill{{border:1px solid var(--border);border-radius:999px;padding:1px 8px;font-size:11px}}
.ppill.next{{background:var(--accent);color:#fff;border-color:var(--accent)}}.ppill.old{{color:var(--dim)}}
.cardtitle{{font-size:16px;font-weight:900;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}}
.cardfoot{{display:flex;justify-content:space-between;align-items:flex-end;gap:8px}}
.champrow{{display:flex;flex-wrap:wrap;gap:6px}}
.srcpill{{border:1.5px solid var(--cyan);color:var(--cyan);border-radius:999px;padding:2px 10px;font-size:12px;font-weight:700;white-space:nowrap}}
.carddetail{{display:none;padding:0 14px 14px}}.infocard.open .carddetail{{display:block}}.infocard.open .chev{{transform:rotate(180deg)}}
.carddetail .lead{{font-size:15px;font-weight:700}}.carddetail ul{{margin:6px 0;padding-left:18px}}
.carddetail li::marker{{color:var(--accent)}}.carddetail p{{margin:6px 0}}
.note{{background:var(--surface2);border-radius:8px;padding:8px 10px;font-size:12px;color:var(--dim)}}
.warn{{background:var(--surface2);border-radius:8px;padding:8px 10px;font-size:12px;color:var(--dim)}}
.srcgroup{{display:flex;gap:10px;padding:8px 0;border-bottom:1px solid var(--border);align-items:flex-start}}
.srcgname{{width:80px;flex:none;font-size:12px;font-weight:900;color:var(--cyan)}}
.srcitems{{display:flex;flex-wrap:wrap;gap:10px}}.srcitem{{display:inline-flex;flex-direction:column;align-items:center;gap:1px}}
.empty{{color:var(--dim);padding:16px 0}}
</style></head><body><div class="wrap">
<div class="label">ユリーカ用TFTまとめ</div>
<h1>{esc(patch_status)}</h1>
<div class="dim12">最終更新 {esc(meta.get("last_check"))}・6時間ごとに自動更新</div>

<h2>今の環境</h2>
<div class="cardbox"><div class="stathead"><span>構成（タップで詳細）</span><span>情報の日付　平均順位</span></div>
{stats_html}
<button class="toggle" id="statstoggle" type="button">統計の見方・サイト間の照合メモ ▾</button>
<div id="statsnote" hidden><p class="dim12">主軸はPC版の統計です。盤面が9割ほど一致する構成は同じ構成として統一しています。対象（ランク帯や期間）がサイトで違うので、平均順位は見比べ用です。7日以上前の情報は古い情報として薄く表示します。</p>
<p class="dim12"><span style="color:var(--cyan);font-weight:700">サイト間の照合メモ: </span>{esc(meta.get("stats_note"))}</p></div></div>
{mobile_html}

{np_html}

<h2>最新情報</h2>
<div class="pills">{pills}{patch_select}</div>
<input type="search" id="q" placeholder="構成名・チャンピオン名で探す">
<p class="dim12">{esc(summary)}</p>
<div id="cards">{cards_html}</div>
<div class="empty" id="empty" hidden>この絞り込みに合う情報はありません。</div>

<h2>見ている先</h2>
<div class="cardbox">{sources_html}
<p class="dim12">主軸は元の発信に近い情報です。Scillaさんは日本語解説として分けて載せ、TFT Academyは出典にしません。Data TFTはモバイル版の参考値で、PC版統計とは混ぜません。</p></div>
</div>
<script>
document.querySelectorAll('.comphead').forEach(h=>h.addEventListener('click',()=>h.closest('.comprow').classList.toggle('open')));
document.querySelectorAll('.cardhead').forEach(h=>h.addEventListener('click',()=>h.closest('.infocard').classList.toggle('open')));
const st=document.getElementById('statstoggle');if(st)st.addEventListener('click',()=>{{const n=document.getElementById('statsnote');n.hidden=!n.hidden;}});
const nphead=document.querySelector('.nphead');if(nphead)nphead.addEventListener('click',()=>{{const b=document.querySelector('.npbody');b.hidden=!b.hidden;}});
document.querySelectorAll('.nptab').forEach(t=>t.addEventListener('click',()=>{{document.querySelectorAll('.nptab').forEach(x=>x.classList.remove('active'));t.classList.add('active');document.querySelectorAll('.nppanel').forEach(p=>p.hidden=p.dataset.np!==t.dataset.np);}}));
let cat='all';
const cards=[...document.querySelectorAll('.infocard')];
function apply(){{const q=document.getElementById('q').value.trim().toLowerCase();const ps=document.getElementById('patchsel');const pv=ps?ps.value:'all';let n=0;
cards.forEach(c=>{{const ok=(cat==='all'||c.dataset.cat===cat)&&(pv==='all'||c.dataset.patch===pv)&&(!q||c.dataset.search.includes(q));c.style.display=ok?'':'none';if(ok)n++;}});
document.querySelectorAll('.grouphead').forEach(h=>{{const any=cards.some(c=>c.dataset.group===h.dataset.group&&c.style.display!=='none');h.style.display=any?'':'none';}});
document.getElementById('empty').hidden=n>0;}}
document.querySelectorAll('.pill').forEach(p=>p.addEventListener('click',()=>{{document.querySelectorAll('.pill').forEach(x=>x.classList.remove('active','cat-active'));cat=p.dataset.cat;p.classList.add(cat==='all'?'active':'cat-active');apply();}}));
document.getElementById('q').addEventListener('input',apply);
const ps=document.getElementById('patchsel');if(ps)ps.addEventListener('change',apply);
apply();
</script></body></html>'''

open(OUT, "w", encoding="utf-8").write(page)
print(f"wrote {OUT}: cards={len(cards)} groups={len(groups)} mobile={len(mobile)} bytes={len(page.encode('utf-8'))}")
