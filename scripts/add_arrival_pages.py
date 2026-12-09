# -*- coding: utf-8 -*-
"""도착지별 허브 페이지 — generate_express_pages.main() 끝에서 호출(매일 재생성).

기존 페이지는 "출발 터미널 → 도착지" 방향뿐이라 "강릉행 고속버스", "부산 가는 기차"처럼 도착지로 찾는 검색을 받지 못한다.
URL: /{고속버스|시외버스|기차}/도착/{도착지-해시}.html
"""
import shutil
from collections import defaultdict
from datetime import datetime
from urllib.parse import quote

import generate_express_pages as ge

DOCS = ge.DOCS_DIR
BASE = ge.BASE_URL
MIN_ROUTES = 2
CATS = [
    ("고속버스", "고속버스", "express_routes.json"),
    ("시외버스", "시외버스", "suburbs_routes.json"),
    ("기차", "기차", "train_routes.json"),
]


def parse_dt(v):
    s = str(v or "")
    if len(s) >= 12 and s[:12].isdigit():
        try:
            return datetime.strptime(s[:12], "%Y%m%d%H%M")
        except ValueError:
            return None
    return None


def duration_min(route):
    """첫 배차 기준 소요 분 (비정상 값은 None)"""
    for t in route["trips"]:
        a, b = parse_dt(t.get("depTime")), parse_dt(t.get("arrTime"))
        if a and b:
            m = int((b - a).total_seconds() // 60)
            if 0 < m < 24 * 60:
                return m
    return None


def dur_text(m):
    if not m:
        return "-"
    h, mm = divmod(m, 60)
    return f"{h}시간 {mm}분" if h and mm else (f"{h}시간" if h else f"{mm}분")


def row(cat_slug, r, up_root):
    st = ge.route_stats(r)
    fare = (ge.fmt_won(st["min_fare"]) if st["min_fare"] and st["min_fare"] == st["max_fare"]
            else f'{ge.fmt_won(st["min_fare"])}~' if st["min_fare"] else "-")
    dep_slug = ge.slugify(r["depTerminalNm"], r["depTerminalId"])
    arr_slug = ge.slugify(r["arrTerminalNm"], r["arrTerminalId"])
    dm = duration_min(r)
    return (f'<a href="../{quote(dep_slug)}/{quote(arr_slug)}.html" style="display:flex;justify-content:space-between;align-items:center;'
            f'padding:12px 14px;border:1px solid #E5E7EB;border-radius:10px;margin-bottom:8px;text-decoration:none;color:inherit;">'
            f'<span style="font-weight:600;">{r["depTerminalNm"]}</span>'
            f'<span style="font-size:.85rem;color:#6B7280;">일 {st["count"]}회 · {dur_text(dm)} · {fare}</span></a>')


def page(cat_label, cat_slug, arr_id, arr_nm, routes, has_dep_hub, others):
    book_label, book_url = ge.BOOKING_LINKS[cat_label]
    stop = ge.stop_word(cat_label)
    routes = sorted(routes, key=lambda r: r["depTerminalNm"])
    stats = [(r, ge.route_stats(r), duration_min(r)) for r in routes]
    fares = [(s["min_fare"], r["depTerminalNm"]) for r, s, _ in stats if s["min_fare"]]
    cheapest = min(fares) if fares else None
    busiest = max(stats, key=lambda x: x[1]["count"])
    durs = [d for _, _, d in stats if d]
    fast = min(((d, r["depTerminalNm"]) for r, _, d in stats if d), default=None)
    total_trips = sum(s["count"] for _, s, _ in stats)
    arr_slug = ge.slugify(arr_nm, arr_id)

    parts = [f"{arr_nm}{ge.ro_euro(arr_nm)} 가는 {cat_label} 노선은 {len(routes)}개 {stop}에서 이어지며 하루 {total_trips}회 운행합니다."]
    parts.append(f"가장 배차가 많은 출발 {stop}은 {busiest[0]['depTerminalNm']}(일 {busiest[1]['count']}회)입니다.")
    if cheapest:
        parts.append(f"편도 최저 요금은 {cheapest[1]}에서 출발할 때 {ge.fmt_won(cheapest[0])}입니다.")
    if fast:
        parts.append(f"소요시간이 가장 짧은 노선은 {fast[1]} 출발 약 {dur_text(fast[0])}입니다.")
    intro = " ".join(parts)

    title = f"{arr_nm}행 {cat_label} 노선·시간표·요금 — 출발지별 {YEAR} | {ge.SITE_NAME}"
    desc = f"{arr_nm}{ge.ro_euro(arr_nm)} 가는 {cat_label} {len(routes)}개 노선의 출발지별 시간표·요금·소요시간. {intro}"[:155]
    canonical = f"{BASE}/{quote(cat_slug)}/{quote('도착')}/{quote(arr_slug)}.html"
    rows = "".join(row(cat_slug, r, "../../") for r in routes)
    back = ""
    if has_dep_hub:
        back = (f'<div style="margin:20px 0;padding:14px;border:1px dashed #E5E7EB;border-radius:10px;text-align:center;">'
                f'<a href="../{quote(arr_slug)}/index.html" style="color:#0D9488;font-weight:600;text-decoration:none;">📍 {arr_nm} 출발 노선 보기 →</a></div>')
    more = ""
    if others:
        more = ('<h2 style="font-size:1.05rem;font-weight:700;margin:28px 0 10px;">다른 도착지</h2><div style="display:flex;flex-wrap:wrap;gap:8px;">'
                + "".join(f'<a href="{quote(s)}.html" style="padding:6px 12px;border:1px solid #E5E7EB;border-radius:999px;font-size:.85rem;text-decoration:none;color:#374151;">{n}</a>' for n, s in others)
                + "</div>")
    body = f"""<div class="container" style="padding:20px 16px 40px;max-width:760px;margin:0 auto;">
  <nav style="font-size:.82rem;color:#6B7280;margin-bottom:14px;">
    <a href="../../index.html" style="color:#6B7280;">홈</a> ›
    <a href="../index.html" style="color:#6B7280;">{cat_label}</a> › {arr_nm} 도착
  </nav>
  <h1 style="font-size:1.4rem;font-weight:800;margin-bottom:6px;">{ge.CAT_ICON.get(cat_label, "🚌")} {arr_nm}행 {cat_label} 노선</h1>
  <p style="color:#374151;line-height:1.75;margin:12px 0 20px;">{intro} 실제 배차·요금은 당일 상황에 따라 달라질 수 있어 정확한 예매는 공식 예매사이트에서 확인하세요.</p>

  <div style="margin:8px 0 28px;">{ge.MOBILE_AD}</div>

  <h2 style="font-size:1.05rem;font-weight:700;margin:8px 0 10px;">{arr_nm}{ge.ro_euro(arr_nm)} 가는 출발지별 노선</h2>
  <div>{rows}</div>
  {back}
  <div style="margin:24px 0;">
    <a href="{book_url}" style="display:block;text-align:center;padding:14px;border-radius:10px;background:#F3F4F6;color:#0D9488;font-weight:700;text-decoration:none;">🎫 {book_label} 바로가기 →</a>
  </div>
  {more}
</div>
"""
    head = ge.page_head(title, desc, f"{arr_nm}행 {cat_label}, {arr_nm} 가는 {cat_label}, {arr_nm} {cat_label} 시간표", canonical, "../../", "")
    return head + "<body>\n\n" + ge.HEADER_TMPL.format(root="../../") + "\n" + ge.wrap_side(body) + ge.footer_html("../../")


YEAR = ge.YEAR


def run():
    urls = []
    n = 0
    for cat_label, cat_slug, routes_file in CATS:
        routes = [r for r in ge.load(routes_file) if r.get("trips")]
        by_arr = defaultdict(list)
        names = {}
        dep_ids = set()
        for r in routes:
            by_arr[r["arrTerminalId"]].append(r)
            names[r["arrTerminalId"]] = r["arrTerminalNm"]
            dep_ids.add(r["depTerminalId"])
        out = DOCS / cat_slug / "도착"
        if out.exists():
            shutil.rmtree(out)
        hubs = {a: l for a, l in by_arr.items() if len(l) >= MIN_ROUTES}
        if not hubs:
            continue
        out.mkdir(parents=True, exist_ok=True)
        ranked = sorted(hubs, key=lambda a: (-len(hubs[a]), names[a]))
        for a in ranked:
            nm = names[a]
            others = [(names[b], ge.slugify(names[b], b)) for b in ranked if b != a][:16]
            (out / f"{ge.slugify(nm, a)}.html").write_text(
                page(cat_label, cat_slug, a, nm, hubs[a], a in dep_ids and (DOCS / cat_slug / ge.slugify(nm, a) / "index.html").exists(), others),
                encoding="utf-8")
            urls.append(f"  <url><loc>{BASE}/{quote(cat_slug)}/{quote('도착')}/{quote(ge.slugify(nm, a))}.html</loc><changefreq>daily</changefreq><priority>0.6</priority></url>")
            n += 1
            # 출발 터미널 허브에 도착 허브 링크
            dep_idx = DOCS / cat_slug / ge.slugify(nm, a) / "index.html"
            if dep_idx.exists():
                t = dep_idx.read_text(encoding="utf-8")
                marker = "<!-- arrival-link -->"
                if marker not in t:
                    link = (f'{marker}<div style="margin:0 0 20px;"><a href="../{quote("도착")}/{quote(ge.slugify(nm, a))}.html" '
                            f'style="color:#0D9488;font-weight:600;text-decoration:none;">📍 {nm}행 {cat_label} 노선 보기 ({len(hubs[a])}개 출발지) →</a></div>')
                    anchor = '<div style="margin:24px 0;">'
                    if anchor in t:
                        t = t.replace(anchor, link + anchor, 1)
                        dep_idx.write_text(t, encoding="utf-8")
        # 분류 메인에 도착지 목록
        idx = DOCS / cat_slug / "index.html"
        if idx.exists():
            t = idx.read_text(encoding="utf-8")
            ma, mb = "<!-- arrival-list:start -->", "<!-- arrival-list:end -->"
            import re
            t = re.sub(re.escape(ma) + r".*?" + re.escape(mb) + r"\n?", "", t, flags=re.S)
            chips = "".join(
                f'<a href="{quote("도착")}/{quote(ge.slugify(names[a], a))}.html" style="padding:6px 12px;border:1px solid #E5E7EB;border-radius:999px;font-size:.85rem;text-decoration:none;color:#374151;">{names[a]}행</a>'
                for a in ranked[:80])
            block = (f'{ma}<h2 style="font-size:1.05rem;font-weight:700;margin:24px 0 10px;">도착지별 {cat_label} 노선</h2>'
                     f'<div style="display:flex;flex-wrap:wrap;gap:8px;">{chips}</div>{mb}\n')
            anchor = '<div style="margin:24px 0;">'
            if anchor in t:
                t = t.replace(anchor, block + anchor, 1)
                idx.write_text(t, encoding="utf-8")
        print(f"  {cat_label} 도착지 허브 {len(hubs)}개")
    if urls:
        ge.merge_sitemap(urls)
    print(f"  ✅ 도착지별 허브 페이지 {n}개")
    return n
