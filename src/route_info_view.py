"""
route_info_view.py

"서울에서 울릉도 가는 방법"을 묻는 질문에 대해, data/processed/access_routes.json의
항로 데이터를 카드형 UI로 렌더링하는 화면. 기존 코스 추천 파이프라인(graph.py,
itinerary.py)과는 완전히 독립된 경로로, app.py의 is_route_question() 분기에서만 호출됨.

디자인 시스템: 틸(#12A594) 포인트 + 다크 네이비 히어로, 상태 3색 배지(정상/확인필요/운휴),
탭 대신 3열 그리드 동시 비교 + 미니 비교 바, 이모지 대신 인라인 SVG 아이콘.
이 페이지만 틸/네이비 팔레트를 쓰고 있어서 기존 코스 추천 화면(DAY_COLORS 파란 계열)과는
톤이 다름 - 사이트 전체 색상 통일은 별도 작업으로 남겨둠.

버그/가독성 수정 이력:
1) st.markdown에 들여쓰기된 HTML을 그대로 넘기면 Markdown이 코드블록으로 오인해서
   원문 그대로 노출되던 문제 -> 모든 HTML을 _md() 헬퍼(줄 앞 공백 제거) 경유하도록 통일
2) 카드 3개의 높이가 내용량에 따라 제각각이던 문제 -> 헤더+본문을 하나의 연속된
   div(flex:1)로 합치고, 컬럼 전체에 align-items:stretch CSS를 적용해 가장 긴 카드
   기준으로 높이를 맞춤
3) 본문/시간표/요금 상세 텍스트가 작고 흐리게 표시되던 문제 -> 폰트 크기를 전반적으로
   키우고, caption 대신 직접 스타일링한 리스트로 교체
4) 파싱 안 되는 서술형 스케줄 텍스트가 문단 통째로 나오던 문제 -> 문장 단위 리스트로 통일

Input: 없음 (data/processed/access_routes.json을 모듈 로드 시 읽음)
Output: 없음 (render_route_info()가 Streamlit 화면에 직접 그림)
"""

import json
import os
import re

import streamlit as st

_ACCESS_ROUTES_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "data", "processed", "access_routes.json"
)
with open(_ACCESS_ROUTES_PATH, encoding="utf-8") as f:
    _ACCESS_ROUTES: list[dict] = json.load(f)

TEAL = "#12A594"
NAVY = "#0B1230"

STATUS_STYLE = {
    "정상": {"label": "정상 운항", "text": "#0f7a4a", "bg": "#e6f7ee", "icon": "check"},
    "확인필요": {"label": "확인 필요", "text": "#92650b", "bg": "#fff4de", "icon": "alert"},
    "운휴": {"label": "운휴 추정", "text": "#5b5f6b", "bg": "#eef0f3", "icon": "alert"},
}

TRANSPORT_ICON = {"포항": "train", "강릉": "bus", "묵호": "bus"}


def _md(html: str):
    """
    HTML 렌더링 공용 헬퍼. st.markdown에 들여쓰기된 HTML을 그대로 넘기면 Markdown이
    4칸 이상 들여쓰기된 줄을 코드블록으로 오인해서 원문 그대로 노출시켜 버리므로,
    각 줄 앞 공백을 제거한 뒤 렌더링한다. 이 파일의 모든 HTML은 이 함수로만 그린다.
    """
    st.markdown(re.sub(r"^[ \t]+", "", html, flags=re.MULTILINE), unsafe_allow_html=True)


def _icon(name: str, color: str = "currentColor", size: int = 16) -> str:
    """이모지 대신 쓸 인라인 아웃라인 SVG 아이콘 (외부 라이브러리 의존 없음)"""
    paths = {
        "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
        "wallet": '<rect x="3" y="6" width="18" height="13" rx="2"/><path d="M3 10h18"/><circle cx="17" cy="14" r="1" fill="currentColor"/>',
        "id": '<rect x="3" y="5" width="18" height="14" rx="2"/><circle cx="9" cy="11" r="2"/><path d="M6 16c0-1.7 1.3-3 3-3s3 1.3 3 3"/><path d="M14 9h4M14 13h4"/>',
        "ship": '<path d="M3 18l1.5-6h15L21 18"/><path d="M12 3v7"/><path d="M8 6l4-3 4 3"/><path d="M5 18c1 1.5 2.5 2 4 2s3-.5 4-2c1 1.5 2.5 2 4 2s3-.5 4-2"/>',
        "train": '<rect x="5" y="4" width="14" height="13" rx="3"/><path d="M5 13h14"/><circle cx="8.5" cy="15.5" r=".6" fill="currentColor"/><circle cx="15.5" cy="15.5" r=".6" fill="currentColor"/><path d="M8 21l-2 2M16 21l2 2"/>',
        "bus": '<rect x="4" y="5" width="16" height="12" rx="2"/><path d="M4 12h16"/><circle cx="8" cy="19.5" r="1.2"/><circle cx="16" cy="19.5" r="1.2"/>',
        "alert": '<path d="M12 3l9.5 17H2.5z"/><path d="M12 9.5v4.5"/><circle cx="12" cy="16.7" r=".6" fill="currentColor"/>',
        "check": '<circle cx="12" cy="12" r="9"/><path d="M8 12.5l2.5 2.5 5-6"/>',
        "bag": '<rect x="5" y="8" width="14" height="12" rx="2"/><path d="M9 8V6a3 3 0 016 0v2"/>',
        "door": '<rect x="6" y="3" width="9" height="18" rx="1"/><path d="M15 12h4l-2-2m2 2l-2 2"/>',
        "anchor": '<circle cx="12" cy="5" r="2"/><path d="M12 7v13"/><path d="M6 12H2a10 10 0 0010 10 10 10 0 0010-10h-4"/>',
    }
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
        f'stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" '
        f'style="vertical-align:-3px; flex-shrink:0;">{paths.get(name, "")}</svg>'
    )


def _status_key(route: dict) -> str:
    """operation_status 문구를 정상/확인필요/운휴 3단계로 분류"""
    status = route.get("operation_status", "")
    if status.startswith("정상"):
        return "정상"
    if "운휴" in status:
        return "운휴"
    return "확인필요"


def _field(route: dict, key: str) -> str:
    """값이 '확인필요'거나 비어있으면 화면에 표시 안 하기 위한 헬퍼"""
    value = route.get(key, "")
    if not value or "확인필요" in str(value):
        return ""
    return value


def _to_bullets(text: str) -> list[str]:
    """긴 문단을 문장(마침표) 단위로 쪼개서 리스트로 반환"""
    if not text:
        return []
    parts = re.split(r"(?<=\.)\s+(?=[가-힣A-Z])", text)
    return [p.strip() for p in parts if p.strip()]


def _bullet_html(items: list[str]) -> str:
    """문장 리스트를 읽기 편한 <ul> 리스트 HTML로 변환 (caption 대신 직접 스타일링)"""
    if not items:
        return ""
    lis = "".join(f'<li style="margin-bottom:5px;">{b}</li>' for b in items)
    return f'<ul style="font-size:13px; color:#444; line-height:1.75; margin:4px 0 0 0; padding-left:18px;">{lis}</ul>'


def _extract_price_headline(fare_text: str) -> tuple[str, str]:
    """요금 텍스트에서 맨 처음 나오는 '00,000원' 패턴을 헤드라인으로 뽑아냄"""
    if not fare_text:
        return "", ""
    match = re.search(r"[\d][\d,]*원\s*~?", fare_text)
    return (match.group(0).strip(), fare_text) if match else ("", fare_text)


def _extract_price_value(fare_text: str) -> int | None:
    """헤드라인 요금 문자열에서 쉼표를 뗀 순수 정수값 (비교용)"""
    headline, _ = _extract_price_headline(fare_text)
    if not headline:
        return None
    digits = re.sub(r"[^\d]", "", headline)
    return int(digits) if digits else None


def _parse_schedule_legs(schedule_text: str) -> list[dict] | None:
    """
    "A 00:00 출항 → B 00:00 도착(가는편) / B 00:00 출항 → A 00:00 도착(오는편)" 형태만
    구조화해서 파싱. 형식이 안 맞으면 None 반환(호출부가 문장 리스트로 폴백)
    """
    parts = schedule_text.split(" / ")
    legs = []
    for part in parts:
        direction = "가는편" if "가는편" in part else ("오는편" if "오는편" in part else None)
        if not direction or "→" not in part:
            return None
        clean = part.replace(f"({direction})", "").strip()
        left, right = clean.split("→", 1)
        left_match = re.match(r"(.+?)\s*(\d{1,2}:\d{2})\s*출항", left.strip())
        right_match = re.match(r"(.+?)\s*(\d{1,2}:\d{2})\s*도착", right.strip())
        if not left_match or not right_match:
            return None
        legs.append({
            "direction": direction,
            "from_place": left_match.group(1).strip(),
            "from_time": left_match.group(2),
            "to_place": right_match.group(1).strip(),
            "to_time": right_match.group(2),
        })
    return legs or None


def _duration_minutes(route: dict) -> int | None:
    """소요시간(분) - 스케줄 파싱 가능하면 시각차, 아니면 '약 N시간M분 소요' 정규식 추출"""
    legs = _parse_schedule_legs(route.get("ferry_schedule", ""))
    if legs:
        leg = legs[0]
        fh, fm = map(int, leg["from_time"].split(":"))
        th, tm = map(int, leg["to_time"].split(":"))
        total = (th * 60 + tm) - (fh * 60 + fm)
        if total <= 0:
            total += 24 * 60
        return total

    m = re.search(r"약\s*(\d+)\s*시간\s*(\d+)?\s*분?\s*소요", route.get("ferry_schedule", ""))
    if m:
        h = int(m.group(1))
        mm = int(m.group(2)) if m.group(2) else 0
        return h * 60 + mm
    return None


def _extract_ship_facts(route: dict) -> list[tuple[str, str]]:
    """notes/ferry_schedule 텍스트에서 톤수·정원·선체길이를 찾아 (라벨, 값) 리스트로 반환"""
    text = (route.get("notes", "") or "") + " " + (route.get("ferry_schedule", "") or "")
    facts = []
    m = re.search(r"([\d,]+톤급)", text)
    if m:
        facts.append(("총톤수", m.group(1)))
    m = re.search(r"(?:승객정원|여객정원)\s*([\d,]+명)", text)
    if m:
        facts.append(("정원", m.group(1)))
    m = re.search(r"선체길이\s*([\d.]+m)", text)
    if m:
        facts.append(("선체길이", m.group(1)))
    return facts


def _pill(label: str, icon: str = "", color: str = "#444", bg: str = "#f1f2f4") -> str:
    icon_html = _icon(icon, color, 13) + " " if icon else ""
    return (
        f'<span style="display:inline-flex; align-items:center; gap:4px; background:{bg}; '
        f'color:{color}; font-size:12px; font-weight:700; padding:4px 10px; '
        f'border-radius:20px; margin:0 6px 6px 0;">{icon_html}{label}</span>'
    )


def render_route_info():
    """서울-울릉도 교통편 안내 화면을 그린다 (탭 없이 3열 그리드 비교)"""

    _md("""
    <style>
    div[data-testid="stHorizontalBlock"] { align-items: stretch; }
    div[data-testid="column"] { display:flex; }
    div[data-testid="column"] > div { width:100%; display:flex; flex-direction:column; }
    </style>
    """)

    _md(f"""
    <div style="background:linear-gradient(135deg,{NAVY},#16224f); border-radius:18px;
                padding:30px 32px; color:white; margin-bottom:18px;">
        <div style="font-size:11px; font-weight:800; letter-spacing:2px; color:{TEAL}; margin-bottom:8px;">
            ROUTE COMPARISON
        </div>
        <div style="font-size:23px; font-weight:800; line-height:1.4;">
            서울에서 울릉도까지,<br>항로 3곳을 한눈에 비교하세요
        </div>
        <div style="font-size:13.5px; margin-top:10px; opacity:0.78; line-height:1.6;">
            KTX·고속버스로 육지 항구까지 이동한 뒤, 여객선으로 환승합니다.
        </div>
    </div>
    """)

    legend_html = "".join(
        f'<div style="display:flex; align-items:center; gap:5px; font-size:12.5px; color:#666;">'
        f'{_icon(s["icon"], s["text"], 14)}<span>{s["label"]}</span></div>'
        for s in STATUS_STYLE.values()
    )
    _md(f'<div style="display:flex; gap:18px; padding:10px 4px 16px 4px;">{legend_html}</div>')

    _render_comparison_bar()

    _md("<div style='height:10px;'></div>")

    cols = st.columns(len(_ACCESS_ROUTES))
    for col, route in zip(cols, _ACCESS_ROUTES):
        with col:
            _render_route_card(route)


def _render_comparison_bar():
    """정상 운항 중인 항로들 중 최단시간/최저가에 자동으로 배지를 붙인 요약 바"""
    normal_routes = [r for r in _ACCESS_ROUTES if _status_key(r) == "정상"]

    durations = {r["id"]: _duration_minutes(r) for r in normal_routes}
    fares = {r["id"]: _extract_price_value(r.get("ferry_fare", "")) for r in normal_routes}

    valid_durations = {k: v for k, v in durations.items() if v is not None}
    valid_fares = {k: v for k, v in fares.items() if v is not None}
    fastest_id = min(valid_durations, key=valid_durations.get) if valid_durations else None
    cheapest_id = min(valid_fares, key=valid_fares.get) if valid_fares else None

    chips = []
    for route in _ACCESS_ROUTES:
        dur = durations.get(route["id"])
        dur_text = f"{dur // 60}시간{f' {dur % 60}분' if dur % 60 else ''}" if dur else "확인필요"
        headline, _ = _extract_price_headline(route.get("ferry_fare", ""))
        tags = ""
        if route["id"] == fastest_id:
            tags += _pill("가장 빠름", "clock", "#0f7a4a", "#e6f7ee")
        if route["id"] == cheapest_id:
            tags += _pill("가장 저렴", "wallet", TEAL, f"{TEAL}1a")
        chips.append(
            f'<div style="flex:1; min-width:150px; background:white; border:1px solid #eee; '
            f'border-radius:12px; padding:13px 15px;">'
            f'<div style="font-size:13.5px; font-weight:800; color:#111; margin-bottom:7px;">'
            f'{route["departure_port"]} 출발</div>'
            f'<div style="font-size:12.5px; color:#666; display:flex; gap:12px; margin-bottom:7px;">'
            f'<span>{_icon("clock", "#999", 14)} {dur_text}</span>'
            f'<span>{_icon("wallet", "#999", 14)} {headline or "확인필요"}</span>'
            f'</div><div>{tags}</div></div>'
        )

    _md(
        '<div style="display:flex; gap:10px; flex-wrap:wrap; background:#F3F5F8; '
        f'padding:10px; border-radius:14px;">{"".join(chips)}</div>'
    )
    if valid_fares and len(_ACCESS_ROUTES) != len(normal_routes):
        st.caption("※ 가장 빠름·가장 저렴 비교는 정상 운항이 확인된 항로만 대상으로 계산됩니다.")


def _journey_steps_html(route: dict, accent: str, transport_icon: str) -> str:
    """서울 → 항구 → 울릉도 3스텝 넘버링 타임라인 HTML"""
    steps = [("1", "서울", "출발"), ("2", route["departure_port"], "환승"), ("3", "울릉도", "도착")]
    step_icons = [transport_icon, "ship", "anchor"]

    items = []
    for i, (num, place, tag) in enumerate(steps):
        items.append(
            '<div style="display:flex; flex-direction:column; align-items:center; flex:1;">'
            f'<div style="width:36px; height:36px; border-radius:50%; background:{accent}1a; color:{accent}; '
            'display:flex; align-items:center; justify-content:center; font-weight:800; '
            f'font-size:13.5px; border:1.5px solid {accent}55;">{num}</div>'
            f'<div style="font-size:12.5px; font-weight:800; color:#111; margin-top:6px;">{place}</div>'
            f'<div style="font-size:11px; color:#999;">{tag}</div></div>'
        )
        if i < len(steps) - 1:
            items.append(
                '<div style="flex:0.6; display:flex; align-items:center; justify-content:center; '
                f'color:#ccc; margin-top:-22px;">{_icon(step_icons[i], "#ccc", 15)}</div>'
            )
    return f'<div style="display:flex; align-items:flex-start; padding:8px 4px 4px 4px;">{"".join(items)}</div>'


def _schedule_html(route: dict, accent: str) -> str:
    """운항 시간표 - 파싱 가능하면 타임라인, 아니면 문장 리스트로 폴백"""
    legs = _parse_schedule_legs(route.get("ferry_schedule", ""))
    header = (
        '<div style="display:flex; align-items:center; gap:6px; margin:16px 0 6px 0;">'
        f'{_icon("clock", accent, 15)}'
        '<span style="font-size:13px; font-weight:800; color:#333;">운항 시간표</span></div>'
    )
    if legs:
        rows = ""
        for leg in legs:
            rows += (
                '<div style="display:flex; align-items:center; gap:10px; padding:10px 0; '
                'border-bottom:1px solid #f3f3f3;">'
                f'<span style="background:{accent}1a; color:{accent}; font-size:11px; font-weight:800; '
                f'padding:3px 10px; border-radius:16px; white-space:nowrap;">{leg["direction"]}</span>'
                '<div style="flex:1; display:flex; align-items:center; gap:8px;">'
                '<div style="text-align:center; min-width:58px;">'
                f'<div style="font-size:19px; font-weight:800; color:#111;">{leg["from_time"]}</div>'
                f'<div style="font-size:11.5px; color:#999;">{leg["from_place"]}</div></div>'
                '<div style="flex:1; height:1px; background:repeating-linear-gradient(to right,'
                '#ddd 0, #ddd 4px, transparent 4px, transparent 9px);"></div>'
                '<div style="text-align:center; min-width:58px;">'
                f'<div style="font-size:19px; font-weight:800; color:#111;">{leg["to_time"]}</div>'
                f'<div style="font-size:11.5px; color:#999;">{leg["to_place"]}</div></div>'
                '</div></div>'
            )
        return header + rows
    else:
        bullets = _to_bullets(route.get("ferry_schedule", "확인필요"))
        return header + _bullet_html(bullets)


def _fare_html(route: dict, accent: str) -> str:
    """요금 - 헤드라인 큰 숫자 + 나머지는 읽기 편한 리스트로"""
    headline, full_fare = _extract_price_headline(route.get("ferry_fare", ""))
    fare_bullets = _to_bullets(full_fare)
    if fare_bullets and headline and headline in fare_bullets[0]:
        fare_bullets = fare_bullets[1:]
    header = (
        '<div style="display:flex; align-items:center; gap:6px; margin:16px 0 4px 0;">'
        f'{_icon("wallet", accent, 15)}'
        '<span style="font-size:13px; font-weight:800; color:#333;">요금</span></div>'
        f'<div style="font-size:26px; font-weight:800; color:#111; margin-bottom:2px;">'
        f'{headline or "확인 필요"}</div>'
    )
    return header + _bullet_html(fare_bullets)


def _render_route_card(route: dict):
    """항로 하나에 대한 상세 카드 - 헤더~요금까지 하나의 연속된 박스(flex:1)로 렌더링해 높이를 통일"""
    status_key = _status_key(route)
    status = STATUS_STYLE[status_key]
    accent = status["text"]

    warning_html = ""
    if status_key != "정상":
        warning_html = (
            f'<div style="background:{status["bg"]}; border-radius:8px; padding:10px 12px; '
            f'font-size:12.5px; color:{status["text"]}; margin-bottom:14px; display:flex; gap:6px;">'
            f'{_icon("alert", status["text"], 15)}'
            '<span>예약 전 반드시 선사에 운항 여부를 확인해 주세요.</span></div>'
        )

    ship_facts = _extract_ship_facts(route)
    fact_pills = "".join(_pill(f"{label} {value}", bg="#f1f2f4", color="#555") for label, value in ship_facts)

    transport_icon = TRANSPORT_ICON.get(route["departure_port"], "bus")

    card_html = f"""
    <div style="background:white; border:1px solid #eee; border-top:4px solid {accent};
                border-radius:14px; padding:20px 22px 22px 22px; box-shadow:0 1px 6px rgba(0,0,0,0.04);
                flex:1; display:flex; flex-direction:column;">
        <span style="display:inline-flex; align-items:center; gap:5px; background:{status['bg']};
                     color:{status['text']}; font-size:12px; font-weight:800; padding:4px 11px;
                     border-radius:20px; margin-bottom:10px; width:fit-content;">
            {_icon(status['icon'], status['text'], 13)} {status['label']}
        </span>
        <div style="font-size:17.5px; font-weight:800; color:#111; line-height:1.35; margin-bottom:14px;">
            {route['route_name']}
        </div>
        {warning_html}
        <div style="display:flex; align-items:center; gap:8px; margin-bottom:6px;">
            {_icon('ship', accent, 18)}
            <span style="font-size:14px; font-weight:800; color:#111;">{route['ferry_company']}</span>
        </div>
        <div style="margin-bottom:6px;">{fact_pills}</div>
        {_journey_steps_html(route, accent, transport_icon)}
        {_schedule_html(route, accent)}
        {_fare_html(route, accent)}
    </div>
    """
    _md(card_html)

    checklist = [
        ("예약/발권", "door", _field(route, "booking_method")),
        ("신분증 필수", "id", "승선 시 신분증 지참 필수" if route.get("id_required") else ""),
        ("취소/환불", "alert", _field(route, "cancellation_risk")),
        ("승선 안내", "door", _field(route, "boarding_note")),
        ("수하물", "bag", _field(route, "luggage_note")),
    ]
    checklist = [(label, icon, text) for label, icon, text in checklist if text]

    if checklist:
        pill_html = "".join(_pill(label, icon, accent, f"{accent}12") for label, icon, text in checklist)
        _md(f'<div style="margin-top:14px;">{pill_html}</div>')

        with st.expander("예약 전 자세히 보기"):
            for label, icon, text in checklist:
                st.markdown(f"**{label}**")
                for b in _to_bullets(text):
                    st.markdown(f"- {b}")

    if _field(route, "notes"):
        with st.expander("기타 안내"):
            for b in _to_bullets(route["notes"]):
                st.markdown(f"- {b}")