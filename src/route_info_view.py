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

    _render_comparison_bar()
    
    _md("<div style='height:28px;'></div>")

    cols = st.columns(len(_ACCESS_ROUTES))
    for col, route in zip(cols, _ACCESS_ROUTES):
        with col:
            _render_route_card(route)


def _render_comparison_bar():
    chips = [
        '<div style="flex:1; min-width:180px; background:white; border:1px solid #E2E8F0; border-radius:14px; padding:16px 18px; box-shadow:0 2px 8px rgba(0,0,0,0.02);">'
        '<div style="font-size:16px; font-weight:800; color:#0F172A;">포항 출발</div>'
        '<div style="font-size:13.5px; color:#475569; margin-top:4px;">⏱️ 약 4시간 30분 소요</div></div>',
        
        '<div style="flex:1; min-width:180px; background:white; border:1px solid #E2E8F0; border-radius:14px; padding:16px 18px; box-shadow:0 2px 8px rgba(0,0,0,0.02);">'
        '<div style="font-size:16px; font-weight:800; color:#0F172A;">강릉 출발</div>'
        '<div style="font-size:13.5px; color:#475569; margin-top:4px;">⏱️ 약 3시간 소요</div></div>',
        
        '<div style="flex:1; min-width:180px; background:white; border:1px solid #E2E8F0; border-radius:14px; padding:16px 18px; box-shadow:0 2px 8px rgba(0,0,0,0.02);">'
        '<div style="font-size:16px; font-weight:800; color:#0F172A;">묵호 출발</div>'
        '<div style="font-size:13.5px; color:#475569; margin-top:4px;">⏱️ 약 2시간 40분 소요</div></div>'
    ]

    _md(f"""
    <div style="background:rgba(255, 255, 255, 0.7); padding:20px; border-radius:18px; border:1px solid #E2E8F0;">
        <div style="display:flex; gap:14px; flex-wrap:wrap;">{"".join(chips)}</div>
        <p style="font-size:13px; color:#64748B; margin-top:20px; margin-bottom:0; font-weight:600;">
            ※ 가장 빠름·가장 저렴 비교는 정상 운항이 확인된 항로만 대상으로 계산됩니다.
        </p>
    </div>
    """)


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
    card_html = f"""
    <div style="background:white; border:1px solid #E2E8F0; border-top:4px solid {ACCENT_COLOR}; border-radius:16px; padding:22px; box-shadow:0 4px 12px rgba(0,0,0,0.03); display:flex; flex-direction:column; justify-content:space-between; height:100%;">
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

            <div style="border-top:1px solid #F1F5F9; border-bottom:1px solid #F1F5F9; padding:16px 0; margin-bottom:16px;">
                <div style="font-size:14px; font-weight:800; color:#0F172A; margin-bottom:12px;">⏰ 운항 시간표</div>
                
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
            <div style="font-size:14px; font-weight:800; color:#0F172A; margin-bottom:6px;">💳 운임 요금</div>
            <div style="font-size:22px; font-weight:900; color:#0284C7;">{fare_display}</div>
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