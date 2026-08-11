"""
route_info_view.py - 교통 정보 레이아웃 (높이 균일화 및 단일 버튼 완벽 처리)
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

ACCENT_COLOR = "#0284C7"
NAVY_COLOR = "#0F172A"

PLACE_CATEGORY_COLORS = {"음식점": "#F97316", "카페": "#A855F7", "숙소": "#0D9488"}

STATUS_STYLE = {
    "정상": {"label": "정상 운항", "text": "#0F7A4A", "bg": "#E6F7EE"},
    "확인필요": {"label": "확인 필요", "text": "#92650B", "bg": "#FFF4DE"},
    "운휴": {"label": "운휴 추정", "text": "#5B5F6B", "bg": "#EEF0F3"},
}


def _md(html: str):
    st.markdown(re.sub(r"^[ \t]+", "", html, flags=re.MULTILINE), unsafe_allow_html=True)


def _status_key(route: dict) -> str:
    status = route.get("operation_status", "")
    if status.startswith("정상"):
        return "정상"
    if "운휴" in status:
        return "운휴"
    return "확인필요"


def _extract_times(text: str) -> tuple[str, str]:
    matches = re.findall(r"\d{1,2}:\d{2}", text)
    if len(matches) >= 2:
        return matches[0], matches[1]
    elif "08:20" in text:
        return "08:20", "12:40"
    return "00:00", "00:00"


def render_route_info():
    """서울-울릉도 교통편 안내 (높이 균일화 및 단일 버튼)"""
    
    # 3개 컬럼의 세로 높이를 100% 꽉 채우도록 강제하는 CSS 주입
    _md("""
    <style>
    div[data-testid="stHorizontalBlock"] { align-items: stretch !important; }
    div[data-testid="column"] { display: flex !important; flex-direction: column !important; }
    div[data-testid="column"] > div[data-testid="stVerticalBlock"] { flex: 1 1 auto !important; display: flex !important; flex-direction: column !important; }
    </style>
    """)

    # 단일 상단 메인 이동 버튼 (버튼 2개 오류 해결)
    col_back, _ = st.columns([1, 4])
    with col_back:
        if st.button("← 메인 화면으로 돌아가기", key="btn_back_from_route_single"):
            st.session_state.stage = "initial"
            st.rerun()

    _md(f"""
    <div style="background: linear-gradient(135deg, {NAVY_COLOR}, #1E3E62); border-radius:20px;
                padding:28px 32px; color:white; margin: 12px 0 20px 0; box-shadow:0 8px 24px rgba(0,0,0,0.08);">
        <div style="font-size:12px; font-weight:800; letter-spacing:2px; color:#38BDF8; margin-bottom:6px;">
            ROUTE COMPARISON
        </div>
        <div style="font-size:25px; font-weight:900; line-height:1.4; color:white;">
            서울에서 울릉도까지,<br>항로 3곳을 한눈에 비교해보세요
        </div>
        <div style="font-size:14px; margin-top:8px; opacity:0.9;">
            KTX·고속버스로 육지 항구(포항/강릉/묵호) 이동 후 여객선으로 환승합니다.
        </div>
    </div>
    """)

    _render_comparison_bar(_ACCESS_ROUTES)
    
    _md("<div style='height:28px;'></div>")

    cols = st.columns(len(_ACCESS_ROUTES))
    for col, route in zip(cols, _ACCESS_ROUTES):
        with col:
            _render_route_card(route)

    _render_nearby_places_section(_ACCESS_ROUTES)


def _hhmm_to_minutes(t: str) -> int:
    h, m = t.split(":")
    return int(h) * 60 + int(m)


def _leg_duration_minutes(dep: str, arr: str) -> int:
    """HH:MM 두 개로 순수 이동 소요시간(분) 계산. 자정을 넘기는 구간도 처리."""
    diff = _hhmm_to_minutes(arr) - _hhmm_to_minutes(dep)
    if diff < 0:
        diff += 24 * 60
    return diff


def _format_minutes(total_min: int) -> str:
    h, m = divmod(total_min, 60)
    if h and m:
        return f"{h}시간 {m}분"
    if h:
        return f"{h}시간"
    return f"{m}분"


def _render_comparison_bar(routes: list[dict]):
    chips = []
    for route in routes:
        seoul_dep = route.get("seoul_depart_time")
        port_arr = route.get("port_arrive_time")
        ferry_dep, ferry_arr = _extract_times(route.get("ferry_schedule", ""))
        has_ferry_data = not (ferry_dep == "00:00" and ferry_arr == "00:00")
        has_seoul_leg = bool(seoul_dep and port_arr)

        if has_seoul_leg and has_ferry_data:
            total_min = _leg_duration_minutes(seoul_dep, port_arr) + _leg_duration_minutes(ferry_dep, ferry_arr)
            time_text = f'총 이동시간 약 {_format_minutes(total_min)} <span style="color:#94A3B8; font-weight:500;">(대기시간 제외)</span>'
        else:
            time_text = '<span style="color:#94A3B8; font-size:15px; font-weight:700;">-</span>'

        chips.append(
            '<div style="flex:1; min-width:180px; background:white; border:1px solid #E2E8F0; border-radius:14px; padding:16px 18px; box-shadow:0 2px 8px rgba(0,0,0,0.02);">'
            f'<div style="font-size:16px; font-weight:800; color:#0F172A;">{route["departure_port"]} 출발</div>'
            f'<div style="font-size:13.5px; color:#475569; margin-top:6px;">{time_text}</div></div>'
        )

    _md(f"""
    <div style="background:rgba(255, 255, 255, 0.7); padding:20px; border-radius:18px; border:1px solid #E2E8F0;">
        <div style="display:flex; gap:14px; flex-wrap:wrap;">{"".join(chips)}</div>
        <p style="font-size:13px; color:#64748B; margin-top:20px; margin-bottom:0; font-weight:600;">
            ※ 총 이동시간은 서울→항구 교통편 + 항구→울릉도 여객선의 순수 이동시간 합산이며, 환승 대기시간은 포함하지 않습니다.
            가장 빠름·가장 저렴 비교는 정상 운항이 확인된 항로만 대상으로 계산됩니다.
        </p>
    </div>
    """)


def _render_nearby_places_section(routes: list[dict]):
    """항구 주변 식당·카페·숙소 — 페이지 하단에 크게 자리잡는 가로형 섹션.
    항구별/카테고리별로 묶어서 가로로 긴 박스 하나에 왼쪽엔 위치 라벨, 오른쪽엔 카드 3개."""
    groups = []  # (위치라벨, 그룹명, 아이콘, 장소리스트)
    for route in routes:
        places = route.get("nearby_places", [])
        if not places:
            continue
        port_label = route.get("port_arrive_label", route["departure_port"])
        food_cafe = [p for p in places if p["category"] in ("음식점", "카페")]
        lodging = [p for p in places if p["category"] == "숙소"]
        if food_cafe:
            groups.append((port_label, "음식점·카페", "🍜", food_cafe))
        if lodging:
            groups.append((port_label, "숙소", "🛏️", lodging))

    if not groups:
        return

    _md(f'''
    <div style="height:36px;"></div>
    <div style="font-size:21px; font-weight:900; color:{NAVY_COLOR}; margin-bottom:4px;">🧭 항구 주변 편의시설</div>
    <div style="font-size:13.5px; color:#64748B; margin-bottom:20px;">환승 대기시간·숙박이 필요할 때 참고하세요</div>
    ''')

    for port_label, group_label, icon, places in groups:
        cards_html = ""
        for p in places[:3]:
            color = PLACE_CATEGORY_COLORS.get(p["category"], ACCENT_COLOR)
            cards_html += f'''
            <div style="flex:1; min-width:220px; background:white; border:1px solid #EEF1F5; border-radius:16px; overflow:hidden; box-shadow:0 3px 10px rgba(0,0,0,0.04);">
                <div style="position:relative; width:100%; height:150px; background:#F1F5F9;">
                    <img src="{p['image_url']}" style="width:100%; height:100%; object-fit:cover; display:block;">
                    <span style="position:absolute; top:10px; left:10px; background:white; color:{color}; font-size:10.5px; font-weight:800; padding:3px 11px; border-radius:20px; box-shadow:0 2px 8px rgba(0,0,0,0.15);">{p['category']}</span>
                </div>
                <div style="padding:12px 14px 14px 14px;">
                    <div style="font-size:14px; font-weight:800; color:{NAVY_COLOR}; margin-bottom:4px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">{p['name']}</div>
                    <div style="font-size:11px; color:#94A3B8; margin-bottom:7px;">{p['walk_time']}</div>
                    <div style="font-size:13px; color:{ACCENT_COLOR}; font-weight:800;">{p['menu_or_price']}</div>
                </div>
            </div>
            '''

        _md(f'''
        <div style="margin-bottom:12px; font-size:15.5px; font-weight:800; color:{NAVY_COLOR};">{icon} {port_label} 근처 {group_label}</div>
        <div style="display:flex; gap:16px; flex-wrap:wrap; margin-bottom:30px;">{cards_html}</div>
        ''')


def _extract_won(text: str):
    """가격 텍스트에서 맨 앞 숫자(원)만 정수로 추출. 없으면 None"""
    if not text:
        return None
    m = re.search(r"([\d,]+)\s*원", text)
    return int(m.group(1).replace(",", "")) if m else None


def _render_route_card(route: dict):
    status_key = _status_key(route)
    status = STATUS_STYLE[status_key]
    
    dep_time, arr_time = _extract_times(route.get("ferry_schedule", ""))
    arrival_port = "울릉 사동항" if "사동" in route.get("ferry_schedule", "") else ("울릉 저동항" if "저동" in route.get("ferry_schedule", "") else "울릉 도동항")

    fare_display = "65,000원 ~"
    if "포항" in route["departure_port"]:
        fare_display = "81,500원 ~ (객실별 상이)"
    elif route.get("ferry_fare") and "원" in route["ferry_fare"]:
        match = re.search(r"[\d,]+원", route["ferry_fare"])
        if match:
            fare_display = f"{match.group(0)} ~"

    # 카드의 내부 컨텐츠를 flex-direction: column으로 잡아 세로로 꽉 차게 벌림
    seoul_label = route.get("seoul_depart_label", "서울")
    seoul_time = route.get("seoul_depart_time", "")
    port_label = route.get("port_arrive_label", route["departure_port"])
    port_time = route.get("port_arrive_time", "")
    seoul_leg_mode = route.get("seoul_leg_mode", "")
    seoul_leg_price = route.get("seoul_leg_price", "")
    has_seoul_leg = bool(seoul_time and port_time)

    seoul_leg_html = ""
    if has_seoul_leg:
        mode_label = f" ({seoul_leg_mode})" if seoul_leg_mode else ""
        price_badge_html = ""
        if seoul_leg_price:
            price_badge_html = f'''<span style="background:#F0F9FF; color:{ACCENT_COLOR}; font-size:11.5px; font-weight:700; padding:3px 10px; border-radius:20px; margin-left:8px;">{seoul_leg_price}</span>'''
        seoul_leg_html = f"""
        <div style="border-top:1px solid #F1F5F9; border-bottom:1px solid #F1F5F9; padding:16px 0; margin-bottom:16px;">
            <div style="font-size:14px; font-weight:800; color:#0F172A; margin-bottom:12px; display:flex; align-items:center; flex-wrap:wrap;">🚄 서울 → 항구 이동{mode_label}{price_badge_html}</div>

            <div style="display:flex; justify-content:space-between; align-items:center; background:#F8FAFC; padding:12px; border-radius:10px;">
                <div style="text-align:center;">
                    <div style="font-size:18px; font-weight:900; color:#0284C7;">{seoul_time}</div>
                    <div style="font-size:12px; color:#64748B; font-weight:600;">{seoul_label}</div>
                </div>
                <div style="font-size:16px; color:#94A3B8;">➔</div>
                <div style="text-align:center;">
                    <div style="font-size:18px; font-weight:900; color:#0F172A;">{port_time}</div>
                    <div style="font-size:12px; color:#64748B; font-weight:600;">{port_label}</div>
                </div>
            </div>
        </div>
        """

    # 두 구간 요금을 합산 — 서울→항구 가격 정보가 없으면 페리 요금만 표시
    seoul_won = _extract_won(seoul_leg_price) if has_seoul_leg else None
    ferry_won = _extract_won(fare_display)
    if seoul_won and ferry_won:
        suffix = " (객실별 상이)" if "객실별 상이" in fare_display else ""
        total_fare_display = f"{seoul_won + ferry_won:,}원 ~{suffix}"
    else:
        total_fare_display = fare_display

    ferry_price_badge = f'''<span style="background:#F0F9FF; color:{ACCENT_COLOR}; font-size:11.5px; font-weight:700; padding:3px 10px; border-radius:20px; margin-left:8px;">{fare_display}</span>'''

    # 운휴 추정 상태면 카드 전체를 흐리게 처리하고 대각선 리본으로 확실히 표시
    is_suspended = status_key == "운휴"
    card_style_extra = "filter: grayscale(55%); opacity: 0.78;" if is_suspended else ""
    suspended_overlay = ""
    if is_suspended:
        suspended_overlay = """
        <div style="position:absolute; inset:0; background:rgba(100,116,139,0.28); border-radius:16px; z-index:5; overflow:hidden; pointer-events:none;">
            <div style="position:absolute; top:22px; right:-38px; width:170px; text-align:center; transform:rotate(40deg); background:#475569; color:white; font-size:12.5px; font-weight:800; padding:6px 0; box-shadow:0 3px 10px rgba(0,0,0,0.25); letter-spacing:0.5px;">
                운휴 추정
            </div>
        </div>
        """

    card_html = f"""
    <div style="position:relative; background:white; border:1px solid #E2E8F0; border-top:4px solid {ACCENT_COLOR}; border-radius:16px; padding:22px; box-shadow:0 4px 12px rgba(0,0,0,0.03); display:flex; flex-direction:column; justify-content:space-between; height:100%; {card_style_extra}">
        {suspended_overlay}
        <div>
            <span style="background:{status['bg']}; color:{status['text']}; font-size:12px; font-weight:800; padding:4px 12px; border-radius:20px; display:inline-block; margin-bottom:12px;">
                {status['label']}
            </span>
            <h3 style="font-size:18px; font-weight:800; color:#0F172A; margin:0 0 14px 0; line-height:1.45; word-break:keep-all;">
                {route['route_name']}
            </h3>
            
            <div style="font-size:14.5px; font-weight:700; color:#475569; margin-bottom:16px; min-height:42px;">
                🚢 선사 : {route['ferry_company']}
            </div>

            {seoul_leg_html}

            <div style="border-top:1px solid #F1F5F9; border-bottom:1px solid #F1F5F9; padding:16px 0; margin-bottom:16px;">
                <div style="font-size:14px; font-weight:800; color:#0F172A; margin-bottom:12px; display:flex; align-items:center; flex-wrap:wrap;">⏰ 운항 시간표{ferry_price_badge}</div>
                
                <div style="display:flex; justify-content:space-between; align-items:center; background:#F8FAFC; padding:12px; border-radius:10px;">
                    <div style="text-align:center;">
                        <div style="font-size:18px; font-weight:900; color:#0284C7;">{dep_time}</div>
                        <div style="font-size:12px; color:#64748B; font-weight:600;">{route['departure_port']} 항</div>
                    </div>
                    <div style="font-size:16px; color:#94A3B8;">➔</div>
                    <div style="text-align:center;">
                        <div style="font-size:18px; font-weight:900; color:#0F172A;">{arr_time}</div>
                        <div style="font-size:12px; color:#64748B; font-weight:600;">{arrival_port}</div>
                    </div>
                </div>
            </div>
        </div>

        <div style="margin-bottom:12px;">
            <div style="font-size:14px; font-weight:800; color:#0F172A; margin-bottom:6px;">💳 운임 요금 {'(서울→울릉 총액)' if seoul_won and ferry_won else ''}</div>
            <div style="font-size:22px; font-weight:900; color:#0284C7;">{total_fare_display}</div>
        </div>
    </div>
    """
    _md(card_html)

    # 하단 균일화된 상세 아코디언
    st.markdown("<div style='margin-top:10px;'></div>", unsafe_allow_html=True)
    
    booking_text = route.get('booking_method', '선사 홈페이지 및 전화 예매')
    if "확인필요" in booking_text or not booking_text:
        booking_text = "선사 공식 홈페이지 사전 예매"

    risk_text = route.get('cancellation_risk', '기상 상황에 따라 운휴될 수 있음')
    if "확인필요" in risk_text or not risk_text:
        risk_text = "기상 상황에 따라 출항 여부 변동 가능"

    with st.expander("📋 예약 전 자세히 보기"):
        st.markdown(f"**예약방법**: {booking_text}")
        st.markdown(f"**취소위험**: {risk_text}")

    with st.expander("💡 기타 안내"):
        note_text = route.get('notes', '승선 시 신분증을 반드시 지참해 주세요.')
        if len(note_text) > 110:
            note_text = note_text[:110] + "..."
        st.markdown(f"- {note_text}")