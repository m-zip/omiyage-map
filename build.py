#!/usr/bin/env python3
"""限定みやげ地図の静的サイトを生成する（日本語 / 韓国語）。

使い方:  python3 build.py
出力先:  docs/  （GitHub Pages の「/docs フォルダから公開」設定でそのまま公開できる）
         日本語は docs/ 直下、韓国語は docs/ko/ 以下に出力する。

データ:  data/spots.json（店・商品）、data/ko.json（韓国語訳）、data/chains.json（チェーン・日本語のみ）
設定:    config.json
写真:    photos/<商品id>.jpg を置くと自動で縮小して載せる（Pillow があれば）
"""
import json, shutil, html, datetime, re
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).parent
OUT = ROOT / "docs"
CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
DATA = json.loads((ROOT / "data" / "spots.json").read_text(encoding="utf-8"))
CHAINS = json.loads((ROOT / "data" / "chains.json").read_text(encoding="utf-8"))
KO = json.loads((ROOT / "data" / "ko.json").read_text(encoding="utf-8"))
FORM = CFG.get("form_url") or ""

BASE = CFG["base_path"].rstrip("/")
SITE = CFG["site_url"].rstrip("/") + BASE
LEAFLET_CSS = "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css"
LEAFLET_JS = "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js"
FONTS = {
    "ja": "https://fonts.googleapis.com/css2?family=Zen+Old+Mincho:wght@400;700&family=Noto+Sans+JP:wght@300;400;500&display=swap",
    "ko": "https://fonts.googleapis.com/css2?family=Nanum+Myeongjo:wght@400;700&family=Noto+Sans+KR:wght@300;400;500&family=Zen+Old+Mincho:wght@400&display=swap",
}

LANG = "ja"   # build_all() で切り替える

# ---------------------------------------------------------------- 文言
UI = {
 "ja": {
  "site": "限定みやげ地図", "logo_seal": "限", "home": "トップ",
  "nav_station": "駅・街から", "nav_scene": "用途から", "nav_chains": "地域限定チェーン", "nav_near": "近くのお店", "nav_list": "買い物リスト",
  "only": "この店・この駅だけ", "area": "地域限定", "meibutsu": "地元の名物",
  "help_only": "特定の店舗・駅・百貨店でしか買えない品", "help_area": "その地域（大阪府内・関西など）の店でしか買えない品",
  "help_meibutsu": "通販や他地域でも手に入ることがあるが、その土地らしい定番の品",
  "price_ask": "価格は店頭で", "ask_store": "店頭で確認", "keep": "日持ち", "online": "通販あり",
  "hours": "営業", "closed": "定休日", "holiday": "祝日", "youbi": "曜", "week": "日月火水木金土", "sep": "・",
  "fav_add": "買い物リストに入れる", "gmaps": "Googleマップ", "gmaps_open": "Googleマップで開く",
  "items_n": "{n}品", "spots_n": "{n}か所", "map": "地図",
  "foot_note": "価格・販売状況は各ページの「最終確認日」時点の情報です。限定品は販売終了や価格改定が多いので、出かける前に各店の公式情報を確認してください。",
  "pr_line": "当サイトはアフィリエイト広告を利用しています。「PR」と表示したリンクから購入・予約があると、運営者に報酬が支払われることがあります。詳しくは<a href=\"{about}#pr\">広告の方針</a>をご覧ください。",
  "about": "このサイトについて", "privacy": "プライバシーポリシー", "finder": "条件で探す",
  "form_text": "ここに載っていない限定みやげや、販売終了・価格の変更を知っていたら教えてください。確認してから掲載します。",
  "form_btn": "情報を送る", "form_err": "間違い・販売終了を報告する",
  "lang_switch": "한국어", "lang_switch_label": "韓国語のページへ",
 },
 "ko": {
  "site": "한정 기념품 지도", "logo_seal": "限", "home": "홈",
  "nav_station": "역·지역별", "nav_scene": "용도별", "nav_chains": "", "nav_near": "가까운 가게", "nav_list": "쇼핑 리스트",
  "only": "이 가게·이 역에서만", "area": "지역 한정", "meibutsu": "현지 명물",
  "help_only": "특정 매장·역·백화점에서만 살 수 있는 상품", "help_area": "그 지역(오사카부·간사이 등) 매장에서만 살 수 있는 상품",
  "help_meibutsu": "온라인이나 다른 지역에서도 살 수 있지만, 그 지역을 대표하는 상품",
  "price_ask": "가격은 매장에서 확인", "ask_store": "매장에서 확인", "keep": "유통기한", "online": "온라인 판매 있음",
  "hours": "영업", "closed": "정기휴일", "holiday": "공휴일", "youbi": "요일", "week": "일월화수목금토", "sep": "·",
  "fav_add": "쇼핑 리스트에 담기", "gmaps": "Google 지도", "gmaps_open": "Google 지도에서 열기",
  "items_n": "{n}개 상품", "spots_n": "{n}곳", "map": "지도",
  "foot_note": "가격·판매 상황은 각 페이지의 ‘최종 확인일’ 기준입니다. 한정 상품은 판매 종료나 가격 변경이 잦으니 방문 전에 각 매장의 공식 정보를 확인하세요.",
  "pr_line": "",
  "about": "이 사이트에 대해", "privacy": "개인정보 처리방침", "finder": "조건으로 찾기",
  "form_text": "", "form_btn": "", "form_err": "",
  "lang_switch": "日本語", "lang_switch_label": "일본어 페이지로",
 },
}


def T(k, **kw):
    s = UI[LANG][k]
    return s.format(**kw) if kw else s


def NAME():
    return T("site")


def tr(kind, obj, field):
    """韓国語ページでは data/ko.json の訳を使う（なければ日本語のまま）"""
    if LANG == "ko":
        v = KO.get(kind, {}).get(obj["id"], {}).get(field)
        if v is not None:
            return v
    return obj.get(field, "")


def tr_scene(sc, field):
    if LANG == "ko":
        v = KO["scenes"].get(sc["id"], {}).get(field)
        if v is not None:
            return v
    return sc[field]


def price_of(it):
    p = it.get("price") or ""
    if LANG != "ko" or not p:
        return p
    for a, b in [("約", "약 "), ("円", "엔"), ("個入", "개입"), ("個", "개"), ("枚", "장"), ("袋", "봉"), ("本", "개"), ("缶", "캔"),
                 ("台", "홀"), ("種", "종"), ("単品", "낱개 "), ("化粧箱", "선물 상자 "), ("おはぎ", "오하기 "), ("ゆかり", "유카리 "),
                 ("入", "입"), ("〜", "~"), ("（", "("), ("）", ")")]:
        p = p.replace(a, b)
    return re.sub(r"\s+", " ", p).strip()


def hours_text(s):
    t = (s.get("hours") or {}).get("text") or ""
    return KO["hours"].get(t, t) if LANG == "ko" else t


e = lambda s: html.escape(str(s or ""), quote=True)


def prefix():
    return "ko/" if LANG == "ko" else ""


def url(p=""):          # サイト内リンク（言語つき）
    return f"{BASE}/{prefix()}{p}"


def aurl(p=""):         # 言語に関係ないファイル（CSS・画像）
    return f"{BASE}/{p}"


def abs_url(p="", lang=None):
    pre = "ko/" if (lang or LANG) == "ko" else ""
    return f"{SITE}/{pre}{p}"


cities = {c["id"]: c for c in DATA["cities"]}
spots = {s["id"]: s for s in DATA["spots"]}
items = DATA["items"]
for it in items:
    it["_spot"] = spots[it["spot"]]
    it["_city"] = cities[it["_spot"]["city"]]
spot_items = {sid: [i for i in items if i["spot"] == sid] for sid in spots}
city_spots = {cid: [s for s in DATA["spots"] if s["city"] == cid] for cid in cities}
hubs = {h["id"]: h for h in DATA.get("hubs", [])}
hub_spots = {hid: [s for s in DATA["spots"] if s.get("hub") == hid] for hid in hubs}
pages = []  # sitemap 用 (lang, path)

# 用途（シーン）別ページの定義（文言は日本語。韓国語は data/ko.json の scenes）
TRAIN_HUBS = {"tokyo-station", "shin-osaka", "haneda", "umeda"}
SCENES = [
    {"id": "office", "seo": {"ja": "職場に配れる、", "ko": "직장에 나눠 줄 수 있는, "}, "emoji": "🏢", "name": "職場に配る", "title": "職場に配れる限定お土産（個包装・日持ち2週間以上）",
     "lead": "個包装で、日持ちが2週間以上あるお土産です。",
     "tips": ["人数より少し多めの個数を選ぶと安心です。", "常温で保存できるものなら、配るまで机の中に置いておけます。"],
     "f": lambda it: it["wrapped"] is True and (it["keep_days"] or 0) >= 14, "sort": lambda it: it["price_yen"] or 99999},
    {"id": "business", "seo": {"ja": "取引先・目上の人に渡せる、", "ko": "거래처·윗사람에게 건넬 수 있는, "}, "emoji": "🤝", "name": "取引先・目上の人へ", "title": "取引先・目上の人に渡せる限定の手土産",
     "lead": "箱入りの、専門店や老舗のお菓子です。",
     "tips": ["渡すまで日があくときは、日持ちを確かめておきましょう。", "お店で紙袋を1枚多めにもらっておくと、渡すときに使えます。", "相手の人数が多いときは、個包装で数の多いものが配りやすいです。"],
     "f": lambda it: it.get("formal"), "sort": lambda it: -(it["price_yen"] or 0)},
    {"id": "before-train", "seo": {"ja": "新幹線・飛行機に乗る前に、", "ko": "신칸센·비행기 타기 전에, "}, "emoji": "🚄", "name": "新幹線・飛行機の前に", "title": "新幹線・飛行機に乗る前に買える限定お土産",
     "lead": "東京駅・新大阪駅・羽田空港・大阪駅（梅田）で、乗る直前に買える限定みやげです。",
     "tips": ["東京駅のグランスタ東京は改札内なので、新幹線に乗る前でも外に出ずに買えます。", "人気の品は午前中に売り切れることがあります。帰りに買うつもりなら、行きに売り場を確かめておくと安心です。"],
     "f": lambda it: it["_spot"].get("hub") in TRAIN_HUBS and not (it["keep_days"] is not None and it["keep_days"] <= 1), "sort": lambda it: it["_spot"].get("hub")},
    {"id": "long-keep", "seo": {"ja": "日持ち1か月以上、", "ko": "유통기한 1개월 이상, "}, "emoji": "📦", "name": "日持ちが長い", "title": "日持ちが1か月以上ある限定お土産",
     "lead": "日持ちが30日以上あるお土産です。",
     "tips": ["日持ちは製造日から数えることが多く、買った日から数えると少し短くなります。"],
     "f": lambda it: (it["keep_days"] or 0) >= 30, "sort": lambda it: -(it["keep_days"] or 0)},
    {"id": "petit", "seo": {"ja": "1,000円以下、", "ko": "1,000엔 이하, "}, "emoji": "🪙", "name": "1,000円以下", "title": "1,000円以下で買える限定お土産・プチギフト",
     "lead": "1,000円以下で買える限定みやげです。",
     "tips": ["価格が「1個」のものは、好きな数だけ買えます。"],
     "f": lambda it: it["price_yen"] is not None and it["price_yen"] <= 1000, "sort": lambda it: it["price_yen"]},
    {"id": "eat-today", "seo": {"ja": "できたて・その日に食べる、", "ko": "갓 만든 것·당일 먹기, "}, "emoji": "🔥", "name": "できたて・その日に食べる", "title": "できたて・その日のうちに食べたい限定グルメ",
     "lead": "日持ちが3日以内の、できたてや生菓子です。",
     "tips": ["保冷剤や保冷バッグを用意していくと、持ち帰りやすくなります。"],
     "f": lambda it: it["keep_days"] is not None and it["keep_days"] <= 3, "sort": lambda it: it["keep_days"]},
]
for sc in SCENES:
    sc["items"] = sorted([it for it in items if sc["f"](it)], key=sc["sort"])

KO_PAGES = set()   # 韓国語版があるページ（hreflang 用）


def gmaps(q):
    return "https://www.google.com/maps/search/?api=1&query=" + quote(q)


# 水引をイメージした区切り線
MIZUHIKI = ""


def crumbs(trail):
    lis = "".join(
        f'<li><a href="{e(u)}">{e(t)}</a></li>' if u else f'<li aria-current="page">{e(t)}</li>'
        for t, u in trail)
    ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": t, **({"item": SITE + u[len(BASE):]} if u else {})}
        for i, (t, u) in enumerate(trail)]}
    return (f'<nav class="crumbs" aria-label="breadcrumb"><ol>{lis}</ol></nav>'
            f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>')


def page(path, title, desc, body, *, cls="", leaflet=False, full_title=False, noindex=False, image=None, bilingual=True):
    """path は 'tokyo/' のような、言語フォルダからの相対パス"""
    t = title if full_title else f"{title}｜{NAME()}"
    canon = abs_url(path)
    if bilingual:
        KO_PAGES.add(path)
    alt = ""
    if bilingual:
        alt = (f'<link rel="alternate" hreflang="ja" href="{e(abs_url(path, "ja"))}">'
               f'<link rel="alternate" hreflang="ko" href="{e(abs_url(path, "ko"))}">'
               f'<link rel="alternate" hreflang="x-default" href="{e(abs_url(path, "ja"))}">')
    head_extra = f'<link rel="stylesheet" href="{LEAFLET_CSS}">' if leaflet else ""
    foot_js = (f'<script src="{LEAFLET_JS}"></script>' if leaflet else "") + f'<script src="{aurl("assets/map.js")}" defer></script>'
    pr_line = f'<p>{T("pr_line", about=url("about/"))}</p>' if (CFG.get("affiliate_enabled") and LANG == "ja") else ""
    other = "ko" if LANG == "ja" else "ja"
    switch = ""
    if bilingual:
        switch_href = f"{BASE}/{'ko/' if other == 'ko' else ''}{path}"
        switch = f'<a class="lang" href="{e(switch_href)}" hreflang="{other}" lang="{other}" aria-label="{e(T("lang_switch_label"))}">{e(T("lang_switch"))}</a>'
    nav = [f'<a href="{url(c["id"] + "/")}">{e(tr("cities", c, "name"))}</a>' for c in DATA["cities"]]
    nav += [f'<a href="{url("station/")}">{e(T("nav_station"))}</a>', f'<a href="{url("scene/")}">{e(T("nav_scene"))}</a>']
    if LANG == "ja":
        nav.append(f'<a href="{url("chains/")}">{e(T("nav_chains"))}</a>')
    nav.append(f'<a href="{url()}#near">{e(T("nav_near"))}</a>')
    nav.append(f'<a href="{url("list/")}" class="nav-list">♡ {e(T("nav_list"))}<span class="fav-count" hidden></span></a>')
    logo_sub = '<span class="logo-ja" lang="ja">限定みやげ地図</span>' if LANG == "ko" else ""
    if LANG == "ko":
        body = body.replace(" ・ ", " · ")
    doc = f"""<!doctype html>
<html lang="{LANG}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(t)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(canon)}">
{alt}
<meta property="og:type" content="website">
<meta property="og:site_name" content="{e(NAME())}">
<meta property="og:title" content="{e(t)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{e(canon)}">
<meta property="og:locale" content="{'ko_KR' if LANG == 'ko' else 'ja_JP'}">
{f'<meta property="og:image" content="{e(SITE + image[len(BASE):])}">' if image else ""}
<meta name="twitter:card" content="{'summary_large_image' if image else 'summary'}">
{'<meta name="robots" content="noindex">' if noindex else ""}
<meta name="theme-color" content="#f4efe4" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#191816" media="(prefers-color-scheme: dark)">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{FONTS[LANG]}">
{head_extra}
<link rel="stylesheet" href="{aurl('assets/style.css')}">
</head>
<body class="{cls}">
<div class="wrap">
<header class="site-head">
  <a class="logo" href="{url()}"><span class="logo-text">{e(NAME())}</span>{logo_sub}</a>
  <div class="head-right">
    <nav class="site-nav" aria-label="menu">{"".join(nav)}</nav>
    {switch}
  </div>
</header>
<main>
{body}
</main>
<footer class="site-foot">
  {MIZUHIKI}
  {pr_line}
  {form_box() if LANG == "ja" else ""}
  <p>{T("foot_note")}</p>
  <nav aria-label="footer">
    <a href="{url()}#finder">{e(T("finder"))}</a>
    <a href="{url('about/')}">{e(T("about"))}</a>
    <a href="{url('privacy/')}">{e(T("privacy"))}</a>
    {switch}
  </nav>
  <p>© {datetime.date.today().year} {e(NAME())}</p>
</footer>
</div>
{foot_js}
</body>
</html>
"""
    out = OUT / prefix() / (path if path.endswith(".html") else path + "index.html")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc, encoding="utf-8")
    if not noindex and not path.endswith(".html"):
        pages.append((LANG, path))


def form_box(label=None):
    if not FORM or LANG != "ja":
        return ""
    return (f'<div class="formbox"><p>{T("form_text")}</p>'
            f'<a class="btn" href="{e(FORM)}" target="_blank" rel="noopener">{e(label or T("form_btn"))} ↗</a></div>')


# ---------------------------------------------------------------- ページのタイトルと説明文
def only_items(its):
    """「通販なし・その店限定」と言える品だけ（地域限定・地元の名物・通販リンクのある品は数えない）"""
    return [it for it in its if it["type"] == "only" and not it.get("online")]


def seo_names(its, n=3):
    return (", " if LANG == "ko" else "、").join(tr("items", it, "name") for it in its[:n])


def seo(place, its, spot=False):
    """「◯◯でしか買えないお土産N選｜通販なし・その店限定の地図」の形の (タイトル, 説明文)。N は件数から自動で決まる"""
    ko = LANG == "ko"
    only = only_items(its)
    n, total = len(only), len(its)
    if ko:
        tail = "매장·가격" if spot else "지도"
        info = "살 수 있는 매장 지도, 가격, 유통기한 포함."
        if n >= 2:
            rest = f" 지역 한정·현지 명물 {total - n}개도 함께 소개합니다." if total > n else ""
            return (f"{place}에서만 살 수 있는 선물 {n}선｜온라인 판매 없음·매장 한정 {tail}",
                    f"{place}에서만 살 수 있고 온라인에서는 팔지 않는 선물 {n}선. {seo_names(only)} 등. {info}{rest}")
        if n == total == 1:
            return (f"{place}에서만 살 수 있는 선물 ‘{seo_names(only)}’｜온라인 판매 없음·매장 한정 {tail}",
                    f"{place}에서만 살 수 있고 온라인에서는 팔지 않는 선물 ‘{seo_names(only)}’. {info}")
        what = f"{total}선" if total > 1 else f"‘{seo_names(its)}’"
        return (f"{place}에서 살 수 있는 선물 {what}｜지역 한정·현지 명물 {tail}",
                f"{place}에서 살 수 있는 지역 한정·현지 명물 선물 {what}. {seo_names(its) + ' 등. ' if total > 1 else ''}{info}")
    tail = "売り場と価格" if spot else "地図"
    info = "買える店の地図・価格・日持ちつき。"
    if n >= 2:
        rest = f"地域限定や地元の名物{total - n}品も載せています。" if total > n else ""
        return (f"{place}でしか買えないお土産{n}選｜通販なし・その店限定の{tail}",
                f"{place}でしか買えない、通販なしのお土産{n}選。{seo_names(only)}など。{info}{rest}")
    if n == total == 1:
        return (f"{place}でしか買えないお土産「{seo_names(only)}」｜通販なし・その店限定の{tail}",
                f"{place}でしか買えない、通販なしのお土産「{seo_names(only)}」。{info}")
    what = f"{total}選" if total > 1 else f"「{seo_names(its)}」"
    return (f"{place}で買えるお土産{what}｜地域限定・地元の名物の{tail}",
            f"{place}で買える、地域限定や地元の名物のお土産{what}。{seo_names(its) + 'など。' if total > 1 else ''}{info}")


def map_block(map_id, spot_list, numbered=True, small=False):
    pts = []
    for n, s in enumerate(spot_list, 1):
        pts.append({"n": n if numbered else "", "name": tr("spots", s, "name"), "lat": s["lat"], "lng": s["lng"],
                    "city": s["city"], "url": url(f"spot/{s['id']}/"), "count": len(spot_items[s["id"]])})
    cls = "map small" if small else "map"
    return (f'<div class="{cls}" data-map="{map_id}" role="region" aria-label="{T("map")}"></div>'
            f'<script type="application/json" id="{map_id}">{json.dumps({"points": pts}, ensure_ascii=False)}</script>')


def process_photos():
    """photos/<商品id>.jpg（.jpeg .png .webp も可）があれば縮小して docs/img/ に出力する"""
    src_dir = ROOT / "photos"
    if not src_dir.exists():
        return 0
    try:
        from PIL import Image, ImageOps
    except ImportError:
        Image = None
    (OUT / "img").mkdir(exist_ok=True)
    n = 0
    for it in items:
        src = next((src_dir / f"{it['id']}{ext}" for ext in (".jpg", ".jpeg", ".png", ".webp", ".JPG", ".JPEG", ".PNG")
                    if (src_dir / f"{it['id']}{ext}").exists()), None)
        if not src:
            continue
        big, small = OUT / "img" / f"{it['id']}.jpg", OUT / "img" / f"{it['id']}-s.jpg"
        if Image:
            im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
            for path, size in ((big, 1200), (small, 480)):
                c = im.copy(); c.thumbnail((size, size)); c.save(path, "JPEG", quality=82, optimize=True, progressive=True)
        else:
            shutil.copy(src, big); shutil.copy(src, small)
        it["_img"], it["_thumb"] = aurl(f"img/{it['id']}.jpg"), aurl(f"img/{it['id']}-s.jpg")
        n += 1
    return n


def hours_html(s):
    h = s.get("hours") or {}
    closed = h.get("closed") or []
    W = T("week")
    days = T("sep").join(W[d] + T("youbi") for d in closed)
    if h.get("holiday_closed"):
        days = (days + T("sep") if days else "") + T("holiday")
    parts = [f'<span>{T("hours")}：{e(hours_text(s) or T("ask_store"))}</span>']
    if days:
        parts.append(f'<span>{T("closed")}：{e(days)}</span>')
    badge = (f'<span class="closed-badge" data-closed="{json.dumps(closed)}" hidden></span>' if closed else "")
    return f'<p class="hours">{"".join(parts)}{badge}</p>'


def fav_btn(iid, big=False):
    cls = "fav big" if big else "fav"
    label = f"♡ {T('fav_add')}" if big else "♡"
    return f'<button type="button" class="{cls}" data-fav="{e(iid)}" aria-pressed="false" aria-label="{e(T("fav_add"))}">{e(label)}</button>'


def tag(t):
    return f'<span class="tag {t}">{T(t)}</span>'


def jp_name(obj_name):
    """韓国語ページで、店頭で見せられるよう日本語表記を添える"""
    return f'<span class="jp" lang="ja">{e(obj_name)}</span>' if LANG == "ko" else ""


def tile(it, big=False):
    """写真があれば写真、なければ商品名（日本語）を縦書きにした札"""
    if it.get("_thumb"):
        src = it["_img"] if big else it["_thumb"]
        return f'<span class="tile photo-tile"><img src="{e(src)}" alt="{e(tr("items", it, "name"))}" loading="lazy" width="480" height="360"></span>'
    tone = sum(map(ord, it["id"])) % 6
    return f'<span class="tile ph tone-{tone}" aria-hidden="true"><span class="ph-label" lang="ja">{e(it["shop"])}</span></span>'


def item_card(it):
    thumb = tile(it)
    online = f'<span class="tag plain">{T("online")}</span>' if (it.get("online") and LANG == "ja") else ""
    keep = tr("items", it, "keep")
    keep = f'<span class="tag plain">{T("keep")} {e(keep)}</span>' if keep else ""
    return (f'<div class="card-wrap"><a class="card c-{it["_city"]["id"]}" href="{url("item/" + it["id"] + "/")}">{thumb}'
            f'<span class="meta">{e(tr("spots", it["_spot"], "name"))}（{e(tr("cities", it["_city"], "short"))}）</span>'
            f'<span class="name">{e(tr("items", it, "name"))}</span>{jp_name(it["name"]) if it.get("_thumb") else ""}'
            f'<span class="price">{e(price_of(it) or T("price_ask"))}</span>'
            f'<span class="row">{tag(it["type"])}{keep}{online}</span></a>{fav_btn(it["id"])}</div>')


def item_li(it):
    keep = tr("items", it, "keep")
    sub = " ・ ".join(x for x in [it["shop"], f'{T("keep")} {keep}' if keep else ""] if x)
    return (f'<li><a href="{url("item/" + it["id"] + "/")}">{e(tr("items", it, "name"))}</a>'
            f'<span class="price">{e(price_of(it) or T("price_ask"))}</span>{fav_btn(it["id"])}'
            f'<span class="sub">{tag(it["type"])} {e(sub)}</span></li>')


def spot_block(s, n):
    its = spot_items[s["id"]]
    access = tr("spots", s, "access")
    return f"""<article class="spot c-{s['city']}" id="{s['id']}">
  <div class="spot-head"><span class="num">{n}</span><div>
    <h3><a href="{url('spot/' + s['id'] + '/')}">{e(tr("spots", s, "name"))}</a>{jp_name(s["name"])}</h3>
    <p class="where">{e(tr("spots", s, "sub"))} ・ <span lang="ja">{e(s['area'])}</span> ・ <a href="{gmaps(s['q'])}" target="_blank" rel="noopener">{T("gmaps")} ↗</a></p>
    {f'<p class="where">{e(access)}</p>' if access else ""}
    {hours_html(s)}
  </div></div>
  <ul class="items">{''.join(item_li(i) for i in its)}</ul>
</article>"""


def scene_chips(current=None):
    return '<div class="chips">' + "".join(
        f'<a class="chip-link{" on" if sc["id"] == current else ""}" href="{url("scene/" + sc["id"] + "/")}"><span class="emo" aria-hidden="true">{sc["emoji"]}</span>{e(tr_scene(sc, "name"))}<span class="n">{len(sc["items"])}</span></a>'
        for sc in SCENES) + "</div>"


def hub_chips(city=None):
    out = ""
    for c in DATA["cities"]:
        if city and c["id"] != city:
            continue
        hs = [h for h in DATA.get("hubs", []) if h["city"] == c["id"]]
        out += (f'<div class="hub-group c-{c["id"]}"><h3>{e(tr("cities", c, "name"))}</h3><div class="chips">'
                + "".join(f'<a class="chip-link" href="{url("station/" + h["id"] + "/")}">{e(tr("hubs", h, "name"))}<span>{sum(len(spot_items[s["id"]]) for s in hub_spots[h["id"]])}</span></a>' for h in hs)
                + "</div></div>")
    return out


# ---------------------------------------------------------------- トップ
def build_index():
    ko = LANG == "ko"
    all_spots = DATA["spots"]
    city_cards = "".join(
        f'<a class="city-card c-{c["id"]}" href="{url(c["id"] + "/")}"><span class="city-name">{e(tr("cities", c, "name"))}</span>'
        f'<span class="count">{T("spots_n", n=len(city_spots[c["id"]]))} ・ {T("items_n", n=sum(len(spot_items[s["id"]]) for s in city_spots[c["id"]]))}</span>'
        f'<span class="city-intro">{e(tr("cities", c, "intro"))}</span></a>' for c in DATA["cities"])
    finder_items = [{
        "name": tr("items", it, "name"), "url": url(f"item/{it['id']}/"), "city": it["_city"]["id"], "cityName": tr("cities", it["_city"], "short"),
        "spot": tr("spots", it["_spot"], "name"), "type": it["type"], "price": price_of(it), "price_yen": it["price_yen"],
        "keep": tr("items", it, "keep"), "keep_days": it["keep_days"], "wrapped": it["wrapped"]} for it in items]
    city_opts = "".join(f'<option value="{c["id"]}">{e(tr("cities", c, "name"))}</option>' for c in DATA["cities"])
    picks = [it for pid in DATA.get("featured", []) for it in items if it["id"] == pid]
    near_spots = [{"name": tr("spots", s, "name"), "sub": tr("spots", s, "sub"), "city": s["city"], "lat": s["lat"], "lng": s["lng"],
                   "url": url(f"spot/{s['id']}/"), "items": [tr("items", i, "name") for i in spot_items[s["id"]]]} for s in all_spots]
    if ko:
        hero = f"""<p class="eyebrow">TOKYO · OSAKA</p>
  <h1>그 가게에서만<br>살 수 있는 것을.</h1>
  <p class="lead">역 개찰구 안, 백화점의 단 한 매장, 노포의 본점. ‘여기서만 살 수 있는’ 선물을 살 수 있는 곳별로 정리했습니다. 상품마다 일본어 표기를 함께 적어 두었으니, 매장에서 그대로 보여 주세요.</p>"""
        budget = '<option value="0">지정 안 함</option><option value="1000">1,000엔 이하</option><option value="2000">2,000엔 이하</option><option value="3000">3,000엔 이하</option>'
        keep_o = '<option value="0">지정 안 함</option><option value="3">3일 이상</option><option value="7">7일 이상</option><option value="30">30일 이상</option>'
        L = dict(scene="용도별로 찾기", hub="역·공항·지역별로 찾기", near="가까운 가게 찾기",
                 near_text="지금 있는 곳에서 가까운 순으로 한정 선물을 살 수 있는 가게를 보여 줍니다. 위치 정보는 이 페이지 안에서만 쓰며 어디에도 보내거나 저장하지 않습니다.",
                 near_btn="현재 위치로 찾기", area="지역", type="한정 종류", all="전체", budget="예산(1상자·1개 기준)", keep="유통기한", wrapped="개별 포장만",
                 hit="해당", kinds="‘한정’의 종류", picks="지금 살 수 있는 한정 선물", cities="도시별로 보기")
    else:
        hero = f"""<p class="eyebrow">TOKYO ・ OSAKA</p>
  <h1>東京と大阪の、<br>そこでしか買えないお土産</h1>
  <p class="lead">駅の改札内や百貨店、老舗の本店でしか売っていないお土産を、買える場所ごとに地図にしました。</p>"""
        budget = '<option value="0">指定なし</option><option value="1000">1,000円以下</option><option value="2000">2,000円以下</option><option value="3000">3,000円以下</option>'
        keep_o = '<option value="0">指定なし</option><option value="3">3日以上</option><option value="7">7日以上</option><option value="30">30日以上</option>'
        L = dict(scene="用途から探す", hub="駅・空港・街から探す", near="近くのお店を探す",
                 near_text="今いる場所から近い順に、限定みやげが買えるお店を出します。位置情報はこのページの中だけで使い、どこにも送信・保存しません。",
                 near_btn="現在地から探す", area="エリア", type="限定の種類", all="すべて", budget="予算（1箱・1個あたり）", keep="日持ち", wrapped="個包装のみ",
                 hit="該当", kinds="「限定」の種類について", picks="いま買える限定品", cities="街ごとに見る")
    body = f"""
<div class="hero-wrap">
  <section class="section hero">{hero}</section>
  <section class="section hero-map">{map_block("map-all", all_spots, numbered=False)}</section>
</div>
<nav class="section scene-row" aria-label="{L["scene"]}">{scene_chips()}</nav>
<section class="section"><h2>{L["picks"]}</h2><div class="cards picks">{"".join(item_card(it) for it in picks)}</div></section>
<section class="section"><h2>{L["cities"]}</h2><div class="cities">{city_cards}</div></section>
<section class="section"><h2>{L["hub"]}</h2>{hub_chips()}</section>
<section class="section" id="near">
  <h2>{L["near"]}</h2>
  <div class="near-box">
    <p>{L["near_text"]}</p>
    <button type="button" class="btn btn-solid" id="near-btn">{L["near_btn"]}</button>
  </div>
  <p class="result-count" id="near-msg" aria-live="polite"></p>
  <ol class="near-list" id="near-list"></ol>
  <script type="application/json" id="near-data">{json.dumps(near_spots, ensure_ascii=False)}</script>
</section>
<section class="section" id="finder-section">
  <h2 id="finder">{T("finder")}</h2>
  <form class="finder" id="finder-form" onsubmit="return false">
    <div class="finder-row">
      <label class="field">{L["area"]}<select id="f-city"><option value="all">{L["all"]}</option>{city_opts}</select></label>
      <label class="field">{L["type"]}<select id="f-type"><option value="all">{L["all"]}</option>{''.join(f'<option value="{k}">{T(k)}</option>' for k in ("only", "area", "meibutsu"))}</select></label>
      <label class="field">{L["budget"]}<select id="f-budget">{budget}</select></label>
      <label class="field">{L["keep"]}<select id="f-keep">{keep_o}</select></label>
      <label class="check"><input type="checkbox" id="f-wrapped"> {L["wrapped"]}</label>
    </div>
    <p class="result-count" aria-live="polite">{L["hit"]} <span id="finder-count"></span></p>
  </form>
  <div class="cards" id="finder-results"></div>
  <script type="application/json" id="items-data">{json.dumps(finder_items, ensure_ascii=False)}</script>
</section>
<section class="section prose">
  <h2>{L["kinds"]}</h2>
  <dl class="kinds">{"".join(f'<dt>{tag(k)}</dt><dd>{e(T("help_" + k))}</dd>' for k in ("only", "area", "meibutsu"))}</dl>
</section>"""
    title, desc = seo("도쿄·오사카" if ko else "東京・大阪", items)
    page("", title, desc, body, leaflet=True, full_title=True)


# ---------------------------------------------------------------- エリア
def build_city(c):
    ko = LANG == "ko"
    ss = city_spots[c["id"]]
    n_items = sum(len(spot_items[s["id"]]) for s in ss)
    stay = CFG.get("stay_links", {}).get(c["id"]) or []
    stay_html = ""
    if CFG.get("affiliate_enabled") and stay and not ko:
        stay_html = (f'<aside class="aff"><h2>{e(c["short"])}に泊まるなら <span class="tag pr">PR</span></h2><ul>'
                     + "".join(f'<li><a href="{e(l["url"])}" rel="sponsored noopener" target="_blank">{e(l["label"])}</a></li>' for l in stay)
                     + "</ul></aside>")
    name = tr("cities", c, "name")
    h1 = f'<span class="acc">{e(name)}</span>에서만 살 수 있는 선물' if ko else f'<span class="acc">{e(name)}</span>でしか買えないお土産'
    body = f"""{crumbs([(T("home"), url()), (name, None)])}
<section class="section">
  <p class="eyebrow">{T("spots_n", n=len(ss))} ・ {T("items_n", n=n_items)}</p>
  <h1>{h1}</h1>
  <p class="lead">{e(tr("cities", c, "intro"))}</p>
</section>
<div class="split">
  <section class="section">{map_block("map-" + c["id"], ss)}</section>
  <section class="spots">{''.join(spot_block(s, i) for i, s in enumerate(ss, 1))}</section>
</div>
{stay_html}"""
    title, desc = seo(tr("cities", c, "short"), [it for s in ss for it in spot_items[s["id"]]])
    page(f'{c["id"]}/', title, desc, body, cls=f'c-{c["id"]}', leaflet=True, full_title=True)


# ---------------------------------------------------------------- 店
def build_spot(s):
    ko = LANG == "ko"
    c = cities[s["city"]]
    its = spot_items[s["id"]]
    sname = tr("spots", s, "name")
    note = tr("spots", s, "note")
    note = f'<p class="note">{e(note)}</p>' if note else ""
    access = tr("spots", s, "access")
    others = [x for x in city_spots[s["city"]] if x["id"] != s["id"]]
    hub_btn = ""
    if s.get("hub") in hubs:
        hn = tr("hubs", hubs[s["hub"]], "name")
        hub_btn = f'<a class="btn" href="{url("station/" + s["hub"] + "/")}">{e(hn)}{" 주변의 다른 가게" if ko else "のほかのお店"}</a>'
    body = f"""{crumbs([(T("home"), url()), (tr("cities", c, "name"), url(c["id"] + "/")), (sname, None)])}
<section class="section">
  <p class="eyebrow">{e(tr("cities", c, "short"))} ・ {e(tr("spots", s, "sub"))}</p>
  <h1>{e(sname)}{"에서 살 수 있는 한정 선물" if ko else "で買える限定みやげ"}</h1>
  {f'<p class="jp-big" lang="ja">{e(s["name"])}</p>' if ko else ""}
  <p class="lead"><span lang="ja">{e(s["area"])}</span>{(" ・ " + e(access)) if access else ""}</p>
  {hours_html(s)}
  {note}
  <p class="btn-row"><a class="btn" href="{gmaps(s['q'])}" target="_blank" rel="noopener">{T("gmaps_open")} ↗</a>{hub_btn}</p>
</section>
<div class="split">
  <section class="section"><h2>{T("items_n", n=len(its))}</h2><div class="spot"><ul class="items">{''.join(item_li(i) for i in its)}</ul></div></section>
  <section class="section">{map_block("map-spot", [s], numbered=False, small=True)}
    <h2>{e(tr("cities", c, "short"))}{"의 다른 장소" if ko else "のほかの場所"}</h2>
    <ul class="items spot">{''.join(f'<li><a href="{url("spot/" + o["id"] + "/")}">{e(tr("spots", o, "name"))}</a><span class="price">{T("items_n", n=len(spot_items[o["id"]]))}</span></li>' for o in others)}</ul>
  </section>
</div>"""
    title, desc = seo(sname, its, spot=True)
    page(f'spot/{s["id"]}/', title, desc, body, cls=f'c-{s["city"]}', leaflet=True, full_title=True)


# ---------------------------------------------------------------- 商品
def build_item(it):
    ko = LANG == "ko"
    s, c = it["_spot"], it["_city"]
    iname, sname = tr("items", it, "name"), tr("spots", s, "name")
    srcs = [DATA["sources"][k] for k in it["src"].split(",") if k in DATA["sources"]]
    where = tr("items", it, "where")
    access = tr("spots", s, "access")
    keep = tr("items", it, "keep")
    hub_link = (f'<a href="{url("station/" + s["hub"] + "/")}">{e(tr("hubs", hubs[s["hub"]], "name"))}</a>' if s.get("hub") in hubs else "")
    lab = (dict(shop="판매처", brand="브랜드", price="가격", keep="유통기한", wrap="개별 포장", kind="한정 종류", near="가까운 역·지역", hours="영업", checked="최종 확인일",
                jp="일본어 표기", yes="있음", no="없음", unk="미확인",
                stale="반년 이상 지난 정보입니다. 판매가 끝났거나 가격이 바뀌었을 수 있습니다.")
           if ko else
           dict(shop="販売店", brand="ブランド", price="価格", keep="日持ち", wrap="個包装", kind="限定の種類", near="最寄り", hours="営業", checked="最終確認日",
                jp="", yes="あり", no="なし", unk="未確認",
                stale="半年以上前の情報です。販売が終わっていたり、価格が変わっていたりする可能性があります。"))
    rows = []
    if ko:
        rows.append((lab["jp"], f'<span lang="ja" class="jp-inline">{e(it["name"])}</span>'))
    rows += [(lab["shop"], f'<a href="{url("spot/" + s["id"] + "/")}">{e(sname)}</a>' + (f'（{e(where)}）' if where else "")),
             (lab["brand"], e(it["shop"])),
             (lab["price"], f'<span class="price">{e(price_of(it) or T("ask_store"))}</span>'),
             (lab["keep"], e(keep or T("ask_store"))),
             (lab["wrap"], {True: lab["yes"], False: lab["no"]}.get(it["wrapped"], lab["unk"])),
             (lab["kind"], f'{tag(it["type"])} {e(T("help_" + it["type"]))}'),
             (lab["near"], hub_link + (f'（{e(access)}）' if access else "")),
             (lab["hours"], hours_html(s)),
             (lab["checked"], e(it["checked"]) + f' <span class="stale" data-checked="{e(it["checked"])}" hidden>{lab["stale"]}</span>')]
    facts = "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in rows)
    online = it.get("online") or []
    aff = ""
    if CFG.get("affiliate_enabled") and online and not ko:
        aff = ('<aside class="aff"><h2>通販で買えるもの <span class="tag pr">PR</span></h2><ul>'
               + "".join(f'<li><a href="{e(l["url"])}" rel="sponsored noopener" target="_blank">{e(l["label"])}</a></li>' for l in online)
               + "</ul></aside>")
    same = [x for x in spot_items[s["id"]] if x["id"] != it["id"]]
    same_h = f'{e(sname)}{"의 다른 한정 선물" if ko else "のほかの限定みやげ"}'
    same_html = (f'<section class="section"><h2>{same_h}</h2><div class="spot"><ul class="items">{"".join(item_li(x) for x in same)}</ul></div></section>'
                 if same else "")
    src_html = "".join(f'<li><a href="{e(x["url"])}" target="_blank" rel="noopener" lang="ja">{e(x["title"])}</a></li>' for x in srcs)
    src_h = "정보 출처(일본어)" if ko else "情報の出典"
    src_note = ("이 정보는 공개된 소개 기사를 바탕으로 정리했습니다. 판매 상황은 바뀔 수 있으니 구매 전에 매장의 공식 정보를 확인하세요."
                if ko else "公開されている紹介記事や公式情報をもとに書いています。")
    photo_cap = f'{"촬영" if ko else "撮影"}：{e(CFG["owner"])}'
    body = f"""{crumbs([(T("home"), url()), (tr("cities", c, "name"), url(c["id"] + "/")), (sname, url("spot/" + s["id"] + "/")), (iname, None)])}
<section class="section item-head">
  <p class="eyebrow">{e(sname)}</p>
  <h1>{e(iname)}</h1>
  {f'<p class="jp-big" lang="ja">{e(it["name"])}</p>' if ko else ""}
  <p class="lead">{e(tr("items", it, "desc"))}</p>
  {f'<figure class="photo"><img src="{e(it["_img"])}" alt="{e(iname)}" width="1200" height="900"><figcaption>{photo_cap}</figcaption></figure>' if it.get("_img") else f'<div class="item-tile">{tile(it)}</div>'}
  <p>{fav_btn(it["id"], big=True)}</p>
</section>
<div class="split">
  <section class="section"><dl class="facts">{facts}</dl>{aff}</section>
  <section class="section">{map_block("map-item", [s], numbered=False, small=True)}
    <p><a class="btn" href="{gmaps(s['q'])}" target="_blank" rel="noopener">{T("gmaps_open")} ↗</a></p></section>
</div>
{same_html}
<section class="section prose"><h2>{src_h}</h2><ul>{src_html}</ul>
<p class="note">{src_note}</p>
{form_box(T("form_err"))}</section>"""
    city = tr("cities", c, "short")
    is_only = bool(only_items([it]))
    text = tr("items", it, "desc")
    if ko:
        kind = {"only": "매장 한정 선물", "area": "지역 한정 선물", "meibutsu": "명물 선물"}[it["type"]]
        title = (f'{iname}｜{sname}에서만 살 수 있는 선물·온라인 판매 없음' if is_only else f'{iname}｜{city} {kind}({sname})')
        head = (f'{sname}에서만 살 수 있고 온라인에서는 팔지 않는 선물 ‘{iname}’({it["name"]}).' if is_only
                else f'{sname}에서 살 수 있는 {city} {kind} ‘{iname}’({it["name"]}).')
        desc = f'{head} {text[:60]}{"…" if len(text) > 60 else ""} {f"가격: {price_of(it)}, " if it["price"] else ""}유통기한: {keep or "매장에서 확인"}'
    else:
        kind = {"only": "店舗限定のお土産", "area": "地域限定のお土産", "meibutsu": "名物のお土産"}[it["type"]]
        title = (f'{iname}｜{sname}でしか買えないお土産・通販なし' if is_only else f'{iname}｜{city}の{kind}（{sname}）')
        head = (f'{sname}でしか買えない、通販なしのお土産「{iname}」。' if is_only else f'{sname}で買える{city}の{kind}「{iname}」。')
        desc = f'{head}{text[:70]}{"…" if len(text) > 70 else ""} {f"価格：{price_of(it)}、" if it["price"] else ""}日持ち：{keep or "店頭で確認"}'
    page(f'item/{it["id"]}/', title, desc, body, cls=f'c-{c["id"]}', leaflet=True, full_title=True, image=it.get("_img"))


# ---------------------------------------------------------------- 用途（シーン）別
def build_scenes():
    ko = LANG == "ko"
    top = "용도별로 찾기" if ko else "用途から探す"
    for sc in SCENES:
        its = sc["items"]
        online = [it for it in its if it.get("online")]
        aff = ""
        if CFG.get("affiliate_enabled") and online and not ko:
            aff = ('<aside class="aff"><h2>この中で通販でも買えるもの <span class="tag pr">PR</span></h2><ul>'
                   + "".join(f'<li>{e(it["name"])}：<a href="{e(it["online"][0]["url"])}" rel="sponsored noopener" target="_blank">{e(it["online"][0]["label"])}</a></li>' for it in online)
                   + "</ul></aside>")
        tips = "".join(f"<li>{e(t)}</li>" for t in tr_scene(sc, "tips"))
        body = f"""{crumbs([(T("home"), url()), (top, url("scene/")), (tr_scene(sc, "name"), None)])}
<section class="section">
  <p class="eyebrow">{top} ・ {T("items_n", n=len(its))}</p>
  <h1>{e(tr_scene(sc, "title"))}</h1>
  <p class="lead">{e(tr_scene(sc, "lead"))}</p>
</section>
<section class="section"><div class="cards">{''.join(item_card(it) for it in its)}</div></section>
<section class="section prose"><h2>{"고를 때의 포인트" if ko else "選ぶときのポイント"}</h2><ul>{tips}</ul></section>
{aff}
<section class="section"><h2>{"다른 용도로 찾기" if ko else "ほかの用途から探す"}</h2>{scene_chips(sc["id"])}</section>"""
        title, desc = seo("도쿄·오사카" if ko else "東京・大阪", its)
        page(f'scene/{sc["id"]}/', sc["seo"][LANG] + title, sc["seo"][LANG] + desc, body, full_title=True)
    more = "개 모두 보기" if ko else "品をすべて見る"
    body = f"""{crumbs([(T("home"), url()), (top, None)])}
<section class="section">
  <h1>{top}</h1>
  <p class="lead">{"건넬 상대나 상황에 맞춰 한정 선물을 고를 수 있습니다." if ko else "渡す相手や場面に合わせて、限定みやげを選べます。"}</p>
  {scene_chips()}
</section>
{''.join(f'<section class="section"><h2><a href="{url("scene/" + sc["id"] + "/")}">{e(tr_scene(sc, "title"))}</a></h2><p class="lead">{e(tr_scene(sc, "lead"))}</p><div class="cards">{"".join(item_card(it) for it in sc["items"][:3])}</div><p><a class="btn" href="{url("scene/" + sc["id"] + "/")}">{len(sc["items"])}{more}</a></p></section>' for sc in SCENES)}"""
    title, desc = seo("도쿄·오사카" if ko else "東京・大阪", items)
    pre = "용도별로 고르는, " if ko else "用途から選ぶ、"
    page("scene/", pre + title, pre + desc, body, full_title=True)


# ---------------------------------------------------------------- 駅・街
def build_hubs():
    ko = LANG == "ko"
    top = "역·공항·지역별로 찾기" if ko else "駅・街から探す"
    for h in DATA.get("hubs", []):
        ss = hub_spots[h["id"]]
        c = cities[h["city"]]
        n = sum(len(spot_items[s["id"]]) for s in ss)
        all_its = [it for s in ss for it in spot_items[s["id"]]]
        hn = tr("hubs", h, "name")
        h1 = f'<span class="acc">{e(hn)}</span>에서 살 수 있는 한정 선물' if ko else f'<span class="acc">{e(hn)}</span>で買える限定お土産'
        body = f"""{crumbs([(T("home"), url()), (top, url("station/")), (hn, None)])}
<section class="section">
  <p class="eyebrow">{e(tr("cities", c, "short"))} ・ {T("spots_n", n=len(ss))} ・ {T("items_n", n=n)}</p>
  <h1>{h1}</h1>
  <p class="lead">{e(tr("hubs", h, "intro"))}</p>
</section>
<div class="split">
  <section class="section">{map_block("map-hub", ss)}</section>
  <section class="spots">{''.join(spot_block(s, i) for i, s in enumerate(ss, 1))}</section>
</div>
<section class="section"><h2>{e(tr("cities", c, "short"))}{"의 다른 역·지역" if ko else "のほかの駅・街"}</h2>{hub_chips(c["id"])}</section>"""
        title, desc = seo(hn, all_its)
        page(f'station/{h["id"]}/', title, desc, body, cls=f'c-{c["id"]}', leaflet=True, full_title=True)
    body = f"""{crumbs([(T("home"), url()), (top, None)])}
<section class="section">
  <h1>{top}</h1>
  <p class="lead">{"가려는 역이나 지역에서 살 수 있는 한정 선물을 찾을 수 있습니다." if ko else "行く予定の駅や街から、そこで買える限定みやげを探せます。"}</p>
  {hub_chips()}
</section>"""
    title, desc = seo("도쿄·오사카" if ko else "東京・大阪", items)
    pre = "역·지역별로 찾는, " if ko else "駅・街から探す、"
    page("station/", pre + title, pre + desc, body, full_title=True)


# ---------------------------------------------------------------- 買い物リスト
def build_list():
    ko = LANG == "ko"
    data = [{"id": it["id"], "name": tr("items", it, "name"), "jp": it["name"], "url": url(f"item/{it['id']}/"), "price": price_of(it),
             "keep": tr("items", it, "keep"), "thumb": it.get("_thumb"), "city": it["_city"]["id"], "spot": tr("spots", it["_spot"], "name"),
             "spotJp": it["_spot"]["name"], "spotId": it["_spot"]["id"], "spotUrl": url(f"spot/{it['_spot']['id']}/"),
             "hours": hours_text(it["_spot"]), "closed": (it["_spot"].get("hours") or {}).get("closed", []), "gmaps": gmaps(it["_spot"]["q"])} for it in items]
    title = "쇼핑 리스트" if ko else "買い物リスト"
    lead = ("♡를 누른 선물이 살 수 있는 가게별로 나열됩니다. 리스트는 이 기기의 브라우저 안에만 저장되며 다른 사람에게는 보이지 않습니다. 일본어 표기가 함께 나오니 매장에서 그대로 보여 주세요."
            if ko else "♡を押したお土産が、買えるお店ごとに並びます。リストはこの端末のブラウザの中だけに保存され、ほかの人には見えません。")
    empty = "리스트가 아직 비어 있습니다. 마음에 드는 선물의 ♡를 누르면 여기에 추가됩니다." if ko else "リストはまだ空です。気になるお土産の♡を押すと、ここに追加されます。"
    body = f"""{crumbs([(T("home"), url()), (title, None)])}
<section class="section">
  <h1>{title}</h1>
  <p class="lead">{lead}</p>
</section>
<section class="section" id="fav-list"><p class="result-count">{empty}</p></section>
<p><button type="button" class="btn" id="fav-clear" hidden>{"리스트 비우기" if ko else "リストを空にする"}</button></p>
<script type="application/json" id="fav-data">{json.dumps(data, ensure_ascii=False)}</script>"""
    page("list/", title, lead[:80], body, noindex=True)


# ---------------------------------------------------------------- 地域限定チェーン（日本語のみ）
def build_chains():
    def card(ch):
        srcs = [CHAINS["sources"][k] for k in ch["src"].split(",") if k in CHAINS["sources"]]
        link = ""
        if ch.get("spot") and ch["spot"] in spots:
            link = f' ・ <a href="{url("spot/" + ch["spot"] + "/")}">{e(spots[ch["spot"]]["name"])}のページ</a>'
        return f"""<article class="chain" id="{ch['id']}">
  <div class="chain-head"><h3>{e(ch['name'])}</h3><span class="tag plain">{e(ch['genre'])}</span><span class="tag area">{e(ch['takeout'])}</span></div>
  <p>{e(ch['desc'])}</p>
  <dl class="facts compact"><dt>名物</dt><dd>{e(ch['signature'])}</dd><dt>店があるところ</dt><dd>{e(ch['area'])}</dd></dl>
  <p class="where"><a href="{gmaps(ch['name'])}" target="_blank" rel="noopener">近くの店をGoogleマップで探す ↗</a>{link}</p>
  <p class="src">出典：{"、".join(f'<a href="{e(x["url"])}" target="_blank" rel="noopener">{e(x["title"])}</a>' for x in srcs)}（最終確認 {e(ch['checked'])}）</p>
</article>"""
    secs = ""
    for r in CHAINS["regions"]:
        cs = [c for c in CHAINS["chains"] if c["region"] == r["id"]]
        secs += f"""<section class="section c-{'osaka' if r['id'] == 'kansai' else 'tokyo'}" id="{r['id']}">
  <h2><span class="acc">{e(r['name'])}</span>（{len(cs)}）</h2>
  <p class="lead">{e(r['lead'])}</p>
  <div class="chains">{''.join(card(c) for c in cs)}</div>
</section>"""
    jump = " ・ ".join(f'<a href="#{r["id"]}">{e(r["name"])}</a>' for r in CHAINS["regions"])
    body = f"""{crumbs([(T("home"), url()), ("地域限定チェーン", None)])}
<section class="section">
  <p class="eyebrow">関西・関東</p>
  <h1>その地方にしかないチェーン店</h1>
  <p class="lead">店がたくさんあるので地図には載せず、一覧にまとめています。店の場所は、各チェーンの「Googleマップで探す」から確認してください。</p>
  <p>{jump}</p>
</section>
{secs}
{form_box("チェーンの情報を送る")}"""
    n = len(CHAINS["chains"])
    page("chains/", f"関西・関東にしかないチェーン店{n}選｜その地方限定の名物と店のあるエリア",
         f"関西にしかないチェーン（551蓬莱・北極星など）と、関東にしかないチェーン（崎陽軒・日高屋など）{n}選。名物と店のあるエリアつき。",
         body, bilingual=False, full_title=True)


# ---------------------------------------------------------------- 固定ページ
def build_static():
    if LANG == "ko":
        about = f"""{crumbs([(T("home"), url()), (T("about"), None)])}
<section class="section prose">
  <h1>{T("about")}</h1>
  <p>한정 기념품 지도(限定みやげ地図)는 그 가게·그 역·그 지역에서만 살 수 있는 일본 선물을 살 수 있는 곳별로 지도에 정리한 사이트입니다. 현재 도쿄 23구와 오사카를 소개하고 있습니다.</p>
  <h2>게재 정보 확인 방법</h2>
  <p>상품의 가격·유통기한·판매처는 공개된 소개 기사와 공식 정보를 바탕으로 정리하고, 각 상품 페이지에 출처와 최종 확인일을 적어 두었습니다. 한정 상품은 판매 종료나 가격 변경이 잦으니 방문 전에 매장의 공식 정보를 확인하세요. 상품명은 매장에서 보여 줄 수 있도록 일본어 표기를 함께 적었습니다.</p>
  <h2>운영자</h2>
  <p>운영：{e(CFG["owner"])}<br>문의：{e(CFG["contact"])}（일본어 또는 한국어）</p>
</section>"""
        page("about/", T("about"), "한정 기념품 지도의 운영 방침과 게재 정보 확인 방법.", about)
        privacy = f"""{crumbs([(T("home"), url()), (T("privacy"), None)])}
<section class="section prose">
  <h1>{T("privacy")}</h1>
  <h2>접속 분석</h2>
  <p>이 사이트는 사이트 개선을 위해 접속 분석 도구를 사용할 수 있습니다. 분석 도구는 쿠키를 이용해 익명의 이용 데이터를 수집하며, 개인을 특정하는 정보는 포함하지 않습니다.</p>
  <h2>위치 정보</h2>
  <p>‘가까운 가게 찾기’ 기능을 쓰면 브라우저가 이용자의 허가를 받아 현재 위치를 가져옵니다. 현재 위치는 가게까지의 거리 계산과 지도 표시에만 이용자의 브라우저 안에서 쓰이며, 이 사이트의 서버나 제3자에게 보내거나 저장하지 않습니다.</p>
  <h2>지도</h2>
  <p>지도 표시에는 OpenStreetMap 타일을 사용합니다. 지도를 표시할 때 이용자의 브라우저에서 OpenStreetMap 서버로 접속이 이루어집니다.</p>
  <h2>면책 사항</h2>
  <p>게재 정보의 정확성에 주의하고 있지만 내용을 보증하지는 않습니다. 이 사이트의 정보를 이용해 생긴 손해에 대해 운영자는 책임지지 않습니다.</p>
  <p>일본어판 <a href="{BASE}/privacy/" lang="ja">プライバシーポリシー</a>가 정본입니다.</p>
</section>"""
        page("privacy/", T("privacy"), "한정 기념품 지도의 개인정보 처리방침과 면책 사항.", privacy)
        return
    about = f"""{crumbs([(T("home"), url()), (T("about"), None)])}
<section class="section prose">
  <h1>このサイトについて</h1>
  <p>{e(NAME())}は、その店・その駅・その地域でしか買えないお土産を、買える場所ごとに地図でまとめたサイトです。現在は東京23区と大阪を掲載しています。韓国語版もあります。</p>
  <h2>掲載情報の確認方法</h2>
  <p>商品の価格・日持ち・販売場所は、公開されている紹介記事や公式情報をもとにまとめ、各商品ページに出典と最終確認日を載せています。限定品は販売終了や価格改定が多いため、お出かけ前に店舗の公式情報をご確認ください。誤りに気づいたら、下記までお知らせください。</p>
  <h2 id="pr">広告の方針</h2>
  <p>当サイトはアフィリエイトプログラム（成果報酬型広告）を利用することがあります。広告リンクには「PR」と表示し、リンク先で購入・予約があった場合に運営者が報酬を受け取ることがあります。掲載する商品や順番は、報酬の有無ではなく「その場所でしか買えないか」を基準に決めています。</p>
  <h2>運営者</h2>
  <p>運営：{e(CFG["owner"])}<br>お問い合わせ：{e(CFG["contact"])}</p>
</section>"""
    page("about/", "このサイトについて", f"{NAME()}の運営方針・掲載情報の確認方法・広告の方針について。", about)
    privacy = f"""{crumbs([(T("home"), url()), (T("privacy"), None)])}
<section class="section prose">
  <h1>プライバシーポリシー</h1>
  <h2>アクセス解析について</h2>
  <p>当サイトでは、サイトの改善のためにアクセス解析ツールを利用することがあります。解析ツールはCookieを使って匿名の利用データを収集しますが、個人を特定する情報は含みません。</p>
  <h2>広告について</h2>
  <p>当サイトは第三者のアフィリエイトプログラムを利用することがあります。広告配信事業者は、利用者の興味に応じた広告を表示するためにCookieを使用することがあります。</p>
  <h2>位置情報について</h2>
  <p>「近くのお店を探す」機能を使うと、ブラウザが利用者の許可を得て現在地を取得します。現在地はお店までの距離の計算と地図への表示にだけ、利用者のブラウザの中で使います。当サイトのサーバーや第三者に送信・保存することはありません。</p>
  <h2>地図について</h2>
  <p>地図の表示にはOpenStreetMapのタイルを利用しています。地図を表示する際、利用者のブラウザからOpenStreetMapのサーバーへ接続が行われます。</p>
  <h2>免責事項</h2>
  <p>掲載情報の正確性には注意していますが、内容を保証するものではありません。当サイトの情報を利用したことで生じた損害について、運営者は責任を負いかねます。</p>
  <h2>お問い合わせ</h2>
  <p>{e(CFG["contact"])}</p>
</section>"""
    page("privacy/", "プライバシーポリシー", f"{NAME()}のプライバシーポリシーと免責事項。", privacy)
    nf = f"""<section class="section"><h1>ページが見つかりません</h1>
<p class="lead">お探しのページは移動したか、販売終了にともない削除された可能性があります。</p>
<p lang="ko">페이지를 찾을 수 없습니다. <a href="{BASE}/ko/">한국어 홈으로</a></p>
<p><a class="btn" href="{url()}">トップへ戻る</a></p></section>"""
    page("404.html", "ページが見つかりません", "ページが見つかりません。", nf, bilingual=False)


def build_meta():
    today = datetime.date.today().isoformat()
    rows = []
    for lang, p in pages:
        alts = ""
        if p in KO_PAGES:
            alts = (f'<xhtml:link rel="alternate" hreflang="ja" href="{e(abs_url(p, "ja"))}"/>'
                    f'<xhtml:link rel="alternate" hreflang="ko" href="{e(abs_url(p, "ko"))}"/>')
        rows.append(f"<url><loc>{e(abs_url(p, lang))}</loc>{alts}<lastmod>{today}</lastmod></url>")
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        f'xmlns:xhtml="http://www.w3.org/1999/xhtml">{"".join(rows)}</urlset>\n', encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {abs_url('sitemap.xml', 'ja')}\n", encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    if CFG.get("custom_domain"):
        (OUT / "CNAME").write_text(CFG["custom_domain"] + "\n", encoding="utf-8")


def build_all():
    global LANG
    for lang in ("ja", "ko"):
        LANG = lang
        build_index()
        for c in DATA["cities"]:
            build_city(c)
        for s in DATA["spots"]:
            build_spot(s)
        for it in items:
            build_item(it)
        build_scenes()
        build_hubs()
        build_list()
        build_static()
        if lang == "ja":
            build_chains()
    LANG = "ja"


def main():
    # Google Search Console の確認用ファイル（docs/google*.html）は消さずに残す
    keep = {f.name: f.read_bytes() for f in OUT.glob("google*.html")} if OUT.exists() else {}
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    for name, data in keep.items():
        (OUT / name).write_bytes(data)
    shutil.copytree(ROOT / "assets", OUT / "assets")
    n_photo = process_photos()
    build_all()
    build_meta()
    n_ja = sum(1 for l, _ in pages if l == "ja")
    n_ko = sum(1 for l, _ in pages if l == "ko")
    print(f"生成完了: 日本語 {n_ja}ページ・韓国語 {n_ko}ページ（写真 {n_photo}枚） → {OUT}")


if __name__ == "__main__":
    main()
