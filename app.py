"""
app.py - 울릉트립 AI 여행비서 (디자인 퀄리티 고도화 및 레이아웃 최적화)
"""

import json
import math
import os
import re
import sys
import html
import textwrap
from datetime import datetime, timedelta
import streamlit as st
import streamlit.components.v1 as components
from dotenv import load_dotenv

sys.path.append(os.path.join(os.path.dirname(__file__), "src"))

from graph import build_graph
from geo import haversine_km
from route_info_view import render_route_info 
from parse_route_intent import is_route_question
from route import resolve_routing_points, get_car_route
from weather import fetch_ulleungdo_forecast
from weather_banner import render_weather_banner
from parking import render_parking_tab, get_selected_parking_marker

load_dotenv(override=True)
KAKAO_JS_KEY = os.getenv("KAKAO_JS_KEY")

st.set_page_config(
    page_title="울릉트립 AI 비서",
    page_icon="🏝️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ---------- 테마 컬러 ----------
NAVY_HEADER = "#0f172a"
DAY_COLORS = ["#0284c7", "#0d9488", "#f97316", "#a855f7", "#ef4444"]
BADGE_COLORS = {"여행지": "#0284c7", "음식점": "#f97316"}

# ---------- 전역 커스텀 CSS ----------
st.markdown("""
<style>
@import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard/dist/web/static/pretendard.css');

html, body {
    font-family: 'Pretendard', -apple-system, BlinkMacSystemFont, system-ui, Roboto, sans-serif !important;
}

/* 실제 앱 컨테이너에 옅은 그라데이션 배경 적용 (최신 Streamlit DOM 기준) */
[data-testid="stAppViewContainer"] {
    background: linear-gradient(160deg, #E0F7FA 0%, #ECFEFF 22%, #F4FBFA 45%, #FFFFFF 70%) !important;
    background-attachment: fixed !important;
}
[data-testid="stHeader"] {
    background: transparent !important;
}
[data-testid="stMain"], .main .block-container {
    background: transparent !important;
}

/* 양쪽 여백 축소 및 넓게 쓰기 */
.block-container {
    max-width: 95% !important;
    padding-top: 1.5rem !important;
    padding-bottom: 2rem !important;
}

header[data-testid="stHeader"] { visibility: hidden; }
footer { visibility: hidden; }

div[data-testid="stButton"] > button {
    background-color: #ffffff !important;
    border: 1px solid #e2e8f0 !important;
    border-radius: 12px !important;
    color: #475569 !important;
    font-weight: 600 !important;
    font-size: 14.5px !important;
    padding: 12px 16px !important;
    box-shadow: 0 1px 2px rgba(0,0,0,0.02) !important;
    transition: all 0.2s ease !important;
}
div[data-testid="stButton"] > button:hover {
    background-color: #f8fafc !important;
    border-color: #cbd5e1 !important;
    color: #0f172a !important;
}

/* 탭 UI 스타일링 (회색 톤, 빨간색 제거, 항목 간 구분선) */
button[data-baseweb="tab"] {
    font-size: 15.5px !important;
    font-weight: 700 !important;
    color: #94a3b8 !important;
    padding: 12px 26px !important;
    margin-right: 20px !important;
    position: relative !important;
}
button[data-baseweb="tab"]:not(:last-of-type)::after {
    content: "" !important;
    position: absolute !important;
    right: 0 !important;
    top: 28% !important;
    height: 44% !important;
    width: 1px !important;
    background: #cbd5e1 !important;
}
button[data-baseweb="tab"][aria-selected="true"] {
    color: #0f172a !important;
    background: transparent !important;
}
/* baseweb 하이라이트/보더 바 색상 강제 지정 (config.toml primaryColor 백업용 이중 안전장치) */
div[data-baseweb="tab-highlight"], [data-baseweb="tab-highlight"] {
    background-color: #0f172a !important;
}
div[data-baseweb="tab-border"], [data-baseweb="tab-border"] {
    background-color: #e2e8f0 !important;
}
[data-testid="stTabs"] [role="tablist"] { gap: 24px !important; }


/* 입력창(채팅/텍스트) 폰트 및 라운드 통일 */
textarea, input[type="text"],
div[data-testid="stChatInput"] textarea,
div[data-testid="stTextInput"] input {
    font-family: 'Pretendard', -apple-system, BlinkMacSystemFont, system-ui, Roboto, sans-serif !important;
    font-size: 14.5px !important;
}
div[data-testid="stChatInput"] {
    border-radius: 16px !important;
}

/* FAQ 추천 카드 (초기 화면) - 버튼처럼 보이지 않는 소프트 타일 + 원형 아이콘 배지 */
div[class*="st-key-faq_"] button {
    text-align: left !important;
    justify-content: flex-start !important;
    padding: 16px 20px !important;
    font-size: 14.5px !important;
    font-weight: 700 !important;
    color: #0f172a !important;
    border: none !important;
    border-radius: 18px !important;
    background: rgba(255,255,255,0.85) !important;
    box-shadow: 0 4px 16px rgba(15,23,42,0.06) !important;
    backdrop-filter: blur(6px);
    display: flex !important;
    align-items: center !important;
}
div[class*="st-key-faq_course"] button::before,
div[class*="st-key-faq_route"] button::before {
    display: inline-flex; align-items: center; justify-content: center;
    width: 34px; height: 34px; min-width: 34px; border-radius: 50%;
    font-size: 16px; margin-right: 12px;
}
div[class*="st-key-faq_course"] button::before { content: "🗺️"; background: #e0f2fe; }
div[class*="st-key-faq_route"] button::before { content: "🚢"; background: #fef3c7; }
div[class*="st-key-faq_"] button:hover {
    background: #ffffff !important;
    box-shadow: 0 8px 22px rgba(2,132,199,0.14) !important;
    transform: translateY(-2px);
    color: #0284c7 !important;
}

/* 주요 CTA 버튼 (일정 수정 적용하기) - 그라데이션 채움 */
div[class*="st-key-apply_edit_btn"] button {
    background: linear-gradient(135deg, #0d9488, #0284c7) !important;
    color: white !important;
    border: none !important;
    font-weight: 700 !important;
    box-shadow: 0 4px 10px rgba(2,132,199,0.25) !important;
}
div[class*="st-key-apply_edit_btn"] button:hover {
    filter: brightness(1.08);
    color: white !important;
}


/* 일정 수정 패널 카드화 */
div[class*="st-key-edit_panel"] {
    background: #f8fafc !important;
    border: 1px solid #e2e8f0 !important;
    border-radius: 16px !important;
    padding: 20px !important;
}

/* 마크다운 가이드 스타일 */
div[data-testid="stMarkdownContainer"] h2.guide-title {
    color: #0f172a !important;
    font-size: 24px !important;
    font-weight: 800 !important;
    margin-top: 32px !important;
    margin-bottom: 16px !important;
    border-bottom: 1px solid #e2e8f0;
    padding-bottom: 10px;
}
div[data-testid="stMarkdownContainer"] ul {
    background: white;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 20px 20px 20px 40px !important;
    margin-bottom: 24px !important;
    box-shadow: 0 4px 6px rgba(0,0,0,0.02);
}
div[data-testid="stMarkdownContainer"] li {
    font-size: 15px !important;
    line-height: 1.8 !important;
    color: #334155 !important;
    margin-bottom: 8px !important;
}
div[data-testid="stMarkdownContainer"] li strong {
    color: #0f172a !important;
    font-weight: 700 !important;
}

/* 카드 전체 영역 클릭 활성화 (투명 버튼 덮어씌우기) */
div[class*="st-key-row_"] { position: relative !important; }
div[class*="st-key-row_"] div[data-testid="stElementContainer"]:has(div[data-testid="stButton"]) {
    position: absolute !important; inset: 0 !important; z-index: 10 !important;
}
div[class*="st-key-row_"] div[data-testid="stButton"] { width: 100% !important; height: 100% !important; }
div[class*="st-key-row_"] div[data-testid="stButton"] button {
    width: 100% !important; height: 100% !important; opacity: 0 !important; cursor: pointer !important; background: transparent !important; border: none !important; box-shadow: none !important;
}
</style>
""", unsafe_allow_html=True)

# ---------- GNB 헤더 (높이 축소 및 컴팩트화) ----------
st.markdown(f"""
<div style="display:flex; justify-content:space-between; align-items:center; background:{NAVY_HEADER}; padding:12px 24px; border-radius:12px; margin-bottom:20px; color:white; box-shadow:0 2px 10px rgba(0,0,0,0.08);">
    <div style="display:flex; align-items:center; gap:12px;">
        <span style="font-size:20px; font-weight:900; letter-spacing:-0.5px; background:linear-gradient(135deg, #38bdf8, #2dd4bf); -webkit-background-clip:text; -webkit-text-fill-color:transparent;">울릉트립</span>
        <span style="background:rgba(255,255,255,0.12); font-size:11px; padding:2px 8px; border-radius:12px; font-weight:600; color:#38bdf8;">AI Travel Assistant</span>
    </div>
    <div style="display:flex; gap:20px; font-size:14px; font-weight:600; color:#cbd5e1;">
        <span style="color:white;">AI 코스 추천</span>
        <span>교통/배편 정보</span>
        <span>볼거리·먹거리</span>
    </div>
</div>
""", unsafe_allow_html=True)


# ---------- 세션 상태 초기화 ----------
if "graph_app" not in st.session_state:
    st.session_state.graph_app = build_graph()
if "stage" not in st.session_state:
    st.session_state.stage = "initial"
if "latest_itinerary" not in st.session_state:
    st.session_state.latest_itinerary = []
if "latest_answer" not in st.session_state:
    st.session_state.latest_answer = ""
if "selected_item" not in st.session_state:
    st.session_state.selected_item = None


def run_query(query: str):
    if is_route_question(query):
        st.session_state.stage = "route_info"
        return

    try:
        result = st.session_state.graph_app.invoke({"query": query})
    except Exception:
        import traceback
        traceback.print_exc()
        st.toast("AI 응답이 일시적으로 원활하지 않습니다. 잠시 후 다시 시도해주세요.", icon="⚠️")
        return

    st.session_state.latest_itinerary = result["itinerary"]
    st.session_state.latest_answer = result["answer"]
    st.session_state.stage = "planned"
    st.session_state.selected_item = None


def badge_label(item: dict) -> str:
    return "음식점" if item["type"] == "restaurants" else "여행지"


def display_category(item: dict) -> str:
    meta = item["metadata"]
    if item["type"] == "restaurants":
        return meta.get("food_category") or "음식점"
    return meta.get("category", "관광지")


DETAIL_FIELDS = {
    "tourist_spots": [("admission_fee", "입장료"), ("operating_hours", "운영시간"), ("notes", "비고")],
    "restaurants": [("price_range", "가격대"), ("operating_hours", "운영시간"), ("signature_menu", "대표메뉴")],
}


def clean_field_value(value: str) -> str:
    if not value:
        return ""
    cleaned = re.sub(r"확인\s*필요", "", value)
    return re.sub(r"\s{2,}", " ", cleaned).strip(" ·-/")


def detail_fields(item: dict) -> list:
    meta = item["metadata"]
    labels = DETAIL_FIELDS["restaurants"] if item["type"] == "restaurants" else DETAIL_FIELDS["tourist_spots"]
    result = []
    for key, label in labels:
        val = clean_field_value(meta.get(key, ""))
        if val:
            result.append((label, val))
    return result


def has_coords(item: dict) -> bool:
    meta = item["metadata"]
    return bool(meta.get("latitude")) and bool(meta.get("longitude"))


def extract_thumbnail_url(meta: dict) -> str:
    """media(문자열 또는 배열) / image_url 필드에서 표시 가능한 첫 이미지 URL을 안전하게 추출"""
    raw = meta.get("media") or meta.get("image_url")
    if not raw:
        return ""
    if isinstance(raw, (list, tuple)):
        raw = raw[0] if raw else ""
    url = str(raw).strip()
    return url if url.startswith("http") else ""


def render_stat_cards(nights: int, days: int, total_km: float, total_spots: int, meal_count: int):
    """결과 화면 배너 하단 3분할 통계 카드"""
    stats = [
        ("🗓️", "여행 기간", f"{nights}박 {days}일"),
        ("🚗", "총 이동 거리", f"약 {total_km:.0f}km"),
        ("📍", "방문지 · 식사", f"{total_spots}곳 · {meal_count}회"),
    ]
    cards_html = "".join(f'''
        <div style="flex:1; background:white; border:1px solid #e2e8f0; border-radius:16px; padding:18px 20px; box-shadow:0 2px 8px rgba(0,0,0,0.03);">
            <div style="font-size:12.5px; color:#64748b; font-weight:700; margin-bottom:6px;">{icon} {label}</div>
            <div style="font-size:19px; color:#0f172a; font-weight:800;">{value}</div>
        </div>''' for icon, label, value in stats)
    _md_html(f'<div style="display:flex; gap:14px; margin-bottom:24px; flex-wrap:wrap;">{cards_html}</div>')


def _md_html(html_str: str):
    st.markdown(re.sub(r"\n\s*", "", html_str), unsafe_allow_html=True)


def render_ai_guide(answer_md: str):
    """AI 코스 가이드 탭: 마크다운 텍스트를 Day별 카드 UI로 변환해 렌더링"""
    if not answer_md or not answer_md.strip():
        st.info("코스 가이드를 생성하지 못했습니다.")
        return

    blocks = re.split(r"\n(?=##\s*Day\s*\d+)", answer_md.strip())

    intro = ""
    day_blocks = blocks
    if blocks and not re.match(r"^##\s*Day", blocks[0].strip()):
        intro = blocks[0].strip()
        day_blocks = blocks[1:]

    if intro:
        _md_html(f'''
        <div style="background:white; border-left:4px solid #0284c7; border-radius:10px; padding:18px 22px; margin-bottom:22px; box-shadow:0 2px 8px rgba(0,0,0,0.03); font-size:14.5px; line-height:1.85; color:#334155;">
            {html.escape(intro)}
        </div>''')

    for idx, block in enumerate(day_blocks):
        block = block.strip()
        m = re.match(r"##\s*Day\s*(\d+)\s*[:：]?\s*(.*)", block)
        day_num = m.group(1) if m else str(idx + 1)
        first_line_title = m.group(2).strip() if m else ""
        body = block[m.end():] if m else block
        color = DAY_COLORS[(int(day_num) - 1) % len(DAY_COLORS)]

        bullet_items = re.findall(r"^[-*]\s*\*\*(.+?)\*\*[:：]?\s*(.+)$", body, flags=re.MULTILINE)

        rows_html = ""
        for label, content in bullet_items:
            label_clean = label.strip().rstrip(":：").strip()
            is_meal = ("점심" in label_clean) or ("저녁" in label_clean) or ("식사" in label_clean)
            badge_color = "#f97316" if is_meal else "#0284c7"
            badge_bg = "#fff7ed" if is_meal else "#f0f9ff"
            rows_html += f'''
            <div style="display:flex; gap:16px; align-items:flex-start; padding:14px 0; border-bottom:1px solid #f1f5f9;">
                <span style="flex-shrink:0; min-width:52px; text-align:center; background:{badge_bg}; color:{badge_color}; font-size:12px; font-weight:800; padding:6px 10px; border-radius:8px; margin-top:1px;">{html.escape(label_clean)}</span>
                <span style="font-size:15px; line-height:1.85; color:#1e293b;">{html.escape(content.strip())}</span>
            </div>'''

        if not rows_html:
            rows_html = f'<div style="font-size:15px; line-height:1.85; color:#1e293b; padding:8px 0;">{html.escape(body.strip())}</div>'

        _md_html(f'''
        <div style="background:white; border:1px solid #e2e8f0; border-radius:16px; padding:22px 24px; margin-bottom:16px; box-shadow:0 2px 8px rgba(0,0,0,0.03);">
            <div style="display:flex; align-items:center; gap:10px; margin-bottom:12px;">
                <span style="background:{color}; color:white; font-size:12.5px; font-weight:800; padding:5px 12px; border-radius:20px;">DAY {day_num}</span>
                <span style="font-size:17px; font-weight:800; color:#0f172a;">{html.escape(first_line_title)}</span>
            </div>
            {rows_html}
        </div>''')


def _item_latlng(item: dict) -> tuple:
    meta = item["metadata"]
    return float(meta["latitude"]), float(meta["longitude"])


def _insert_at_nearest_position(route: list, meal_item: dict) -> list:
    """meal_item을 route 안에서 우회 거리가 가장 적게 늘어나는 위치에 끼워넣는다 (cheapest insertion)"""
    if not route or not has_coords(meal_item):
        return route + [meal_item]

    m_lat, m_lng = _item_latlng(meal_item)
    best_idx, best_cost = len(route), float("inf")

    for i in range(len(route) + 1):
        if i == 0:
            if not has_coords(route[0]):
                continue
            n_lat, n_lng = _item_latlng(route[0])
            cost = haversine_km(m_lat, m_lng, n_lat, n_lng)
        elif i == len(route):
            if not has_coords(route[-1]):
                continue
            p_lat, p_lng = _item_latlng(route[-1])
            cost = haversine_km(p_lat, p_lng, m_lat, m_lng)
        else:
            prev_item, next_item = route[i - 1], route[i]
            if not (has_coords(prev_item) and has_coords(next_item)):
                continue
            p_lat, p_lng = _item_latlng(prev_item)
            n_lat, n_lng = _item_latlng(next_item)
            d_direct = haversine_km(p_lat, p_lng, n_lat, n_lng)
            d_via = haversine_km(p_lat, p_lng, m_lat, m_lng) + haversine_km(m_lat, m_lng, n_lat, n_lng)
            cost = d_via - d_direct

        if cost < best_cost:
            best_cost, best_idx = cost, i

    route.insert(best_idx, meal_item)
    return route


# NOTE: 예전에는 여기서 recluster_by_geography()로 app.py 단에서 지리적 재군집화를
# 했었지만, itinerary.py가 각도 스윕 클러스터링 + 수정된 2-Opt로 이미 올바르게
# 처리하므로 제거함. app.py에서 다시 순서를 덮어쓰면 itinerary.py의 2-Opt 결과가
# 무시되고 더 단순한(그리디) 순서로 되돌아가 버리는 문제가 있었음.


def build_day_route(day: dict) -> list:
    """관광지 순서는 유지하되, 점심/저녁 식당은 동선상 우회 거리가 최소가 되는 위치에 삽입"""
    route = list(day["spots"])
    if day.get("lunch"):
        route = _insert_at_nearest_position(route, day["lunch"])
    if day.get("dinner"):
        route = _insert_at_nearest_position(route, day["dinner"])
    return route


@st.cache_data(ttl=1800, show_spinner=False)
def _cached_forecast():
    """기상청 API는 30분 캐시 — 매 rerun마다 호출하지 않도록"""
    return fetch_ulleungdo_forecast()


def apply_weather_adjustment(itinerary: list, forecast: dict) -> list:
    """
    비 예보(is_rainy=True)인 날은 실내 관광지(indoor_only/indoor_outdoor)를 앞으로,
    실외 전용(outdoor_only)은 뒤로 안정 정렬(stable sort)한다.
    안정 정렬이라 itinerary.py가 짠 동선 순서는 그룹 내에서 최대한 유지됨.
    여행 시작일은 '오늘'로 가정(데모용 단순화 — 실제로는 사용자가 지정한 출발일 기준이어야 함).
    """
    if not forecast:
        for day in itinerary:
            day["weather_info"] = None
        return itinerary

    today = datetime.now().date()
    for day in itinerary:
        day_date = today + timedelta(days=day["day"] - 1)
        info = forecast.get(day_date.strftime("%Y%m%d"))
        day["weather_info"] = info
        if info and info["is_rainy"]:
            def _indoor_priority(item):
                io = item["metadata"].get("indoor_outdoor", "")
                return 0 if io in ("indoor_only", "indoor_outdoor") else 1
            day["spots"] = sorted(day["spots"], key=_indoor_priority)
    return itinerary


# ==========================================================
# 1단계: 히어로 자연어 검색 화면 (컴팩트한 원본 레이아웃 복원)
# ==========================================================
if st.session_state.stage == "initial":
    st.markdown(f"""
    <div style="text-align:center; padding: 44px 20px 32px 20px; margin-bottom: 24px;">
        <span style="background:#e0f2fe; color:#0284c7; font-size:12px; font-weight:800; padding:6px 14px; border-radius:20px;">🏝️ AI Ulleungtrip Assistant</span>
        <h1 style="font-size:33px; font-weight:900; color:#0f172a; margin: 18px 0 10px 0; letter-spacing:-1px; line-height:1.35;">
            울릉도 여행의 모든 것,<br><span style="background:linear-gradient(135deg,#0d9488,#0284c7); -webkit-background-clip:text; -webkit-text-fill-color:transparent;">무엇이든 편하게 물어보세요</span>
        </h1>
        <p style="color:#64748b; font-size:14.5px; margin-bottom:18px;">여행 코스 추천부터 서울에서 울릉도 가는 배편·교통 정보까지 AI가 한번에 답변해 드립니다.</p>
        <div style="display:flex; justify-content:center; gap:10px; flex-wrap:wrap;">
            <span style="background:white; border:1px solid #e2e8f0; color:#334155; font-size:12.5px; font-weight:700; padding:7px 14px; border-radius:20px; box-shadow:0 1px 3px rgba(0,0,0,0.03);">💬 자연어로 질문</span>
            <span style="background:white; border:1px solid #e2e8f0; color:#334155; font-size:12.5px; font-weight:700; padding:7px 14px; border-radius:20px; box-shadow:0 1px 3px rgba(0,0,0,0.03);">⚡ AI 즉시 답변</span>
            <span style="background:white; border:1px solid #e2e8f0; color:#334155; font-size:12.5px; font-weight:700; padding:7px 14px; border-radius:20px; box-shadow:0 1px 3px rgba(0,0,0,0.03);">🗺️ 지도 동선 자동 표시</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    _, col_input, _ = st.columns([1, 2.5, 1])
    with col_input:
        query = st.chat_input("예: 2박 3일 전망 좋은 코스 짜줘 / 서울에서 울릉도 가는 방법 알려줘")
        
        st.markdown("<div style='margin-top:16px; text-align:center;'>", unsafe_allow_html=True)
        st.caption("💡 **자주 묻는 질문**")
        c1, c2 = st.columns(2)
        with c1:
            if st.button("2박 3일 알찬 코스 추천해줘", key="faq_course", use_container_width=True):
                query = "2박 3일 알찬 코스 추천해줘"
        with c2:
            if st.button("서울에서 울릉도 가는 방법 알려줘", key="faq_route", use_container_width=True):
                query = "서울에서 울릉도 가는 방법 알려줘"

        if query:
            with st.spinner("AI 분석 중..."):
                run_query(query)
            st.rerun()

# ==========================================================
# 2단계 A: 교통편 안내 전용 페이지
# ==========================================================
elif st.session_state.stage == "route_info":
    render_route_info()

# ==========================================================
# 2단계 B: AI 코스 추천 대시보드 화면
# ==========================================================
else:
    itinerary = st.session_state.latest_itinerary
    weather_forecast = _cached_forecast()
    itinerary = apply_weather_adjustment(itinerary, weather_forecast)
    day_routes = [build_day_route(day) for day in itinerary]

    all_markers, day_paths, walk_paths = [], {}, []
    estimated_days = set()
    total_km = 0.0
    JITTER_DEG = 0.0004

    for day_idx, route in enumerate(day_routes):
        color = DAY_COLORS[day_idx % len(DAY_COLORS)]
        prev, order, seen_coords = None, 1, {}
        day_km, day_points, day_names, item_coords_list = 0.0, [], [], []

        for item in route:
            if not has_coords(item):
                continue
            meta = item["metadata"]
            lat, lng = float(meta["latitude"]), float(meta["longitude"])
            r_lat, r_lng = meta.get("routing_latitude"), meta.get("routing_longitude")
            has_routing = bool(r_lat and r_lng and str(r_lat).strip() != "" and str(r_lng).strip() != "")
            route_lat = float(r_lat) if has_routing else lat
            route_lng = float(r_lng) if has_routing else lng

            day_points.append((route_lng, route_lat))
            day_names.append(meta.get("name", "이름없음"))
            item_coords_list.append((lat, lng, route_lat, route_lng, meta.get("name", "")))

            coord_key = (round(lat, 5), round(lng, 5))
            dup_index = seen_coords.get(coord_key, 0)
            seen_coords[coord_key] = dup_index + 1
            marker_lat = lat + JITTER_DEG * math.cos(dup_index * 2.4) if dup_index > 0 else lat
            marker_lng = lng + JITTER_DEG * math.sin(dup_index * 2.4) if dup_index > 0 else lng

            all_markers.append({
                "order": order, "day": day_idx + 1, "color": color,
                "lat": marker_lat, "lng": marker_lng, "real_lat": lat, "real_lng": lng
            })
            if prev is not None:
                day_km += haversine_km(prev["lat"], prev["lng"], lat, lng)
            prev = {"lat": lat, "lng": lng}
            order += 1

        path, dist_m, _dur_s = get_car_route(tuple(day_points), day_names)
        if path:
            day_paths[day_idx + 1] = path
            total_km += dist_m / 1000.0
        else:
            total_km += day_km
            # 카카오모빌리티 라우팅 실패/쿼터 초과 시: 직선 연결로라도 동선을 시각화 (점선으로 구분)
            if len(day_points) > 1:
                day_paths[day_idx + 1] = [(lat, lng) for lng, lat in day_points]
                estimated_days.add(day_idx + 1)

    total_spots = sum(len(day["spots"]) for day in itinerary)
    meal_count = sum((1 if day.get("lunch") else 0) + (1 if day.get("dinner") else 0) for day in itinerary)

    # 0. 메인 화면으로 돌아가기 버튼 (route_info_view.py와 동일한 패턴)
    col_back, _ = st.columns([1, 4])
    with col_back:
        if st.button("← 메인 화면으로 돌아가기", key="btn_back_from_planned"):
            st.session_state.stage = "initial"
            st.session_state.selected_item = None
            st.rerun()

    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)

    # 1. Teal-Blue 그라데이션 배너
    st.markdown(f"""
    <div style="background: linear-gradient(135deg, #0D9488 0%, #0284C7 100%); border-radius: 18px; padding: 32px 36px; box-shadow: 0 4px 14px rgba(2, 132, 199, 0.18);">
        <div style="display: flex; flex-direction: column; align-items: flex-start; gap: 14px;">
            <span style="background: rgba(255,255,255,0.22); color: white; padding: 6px 14px; border-radius: 20px; font-size: 12.5px; font-weight: 700; letter-spacing: 0.3px;">{len(itinerary)-1}박 {len(itinerary)}일 · AI 추천 코스</span>
            <div style="color: white; font-size: 28px; font-weight: 800; letter-spacing: -0.5px; line-height: 1.3; text-shadow: 0 2px 10px rgba(0,0,0,0.12);">당신을 위한 울릉 여행코스</div>
            <div style="color: rgba(255,255,255,0.88); font-size: 13.5px; font-weight: 500;">거리·동선을 고려해 AI가 자동으로 구성한 일정이에요</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<div style='height:20px;'></div>", unsafe_allow_html=True)
    render_stat_cards(len(itinerary) - 1, len(itinerary), total_km, total_spots, meal_count)

    render_weather_banner(itinerary)

    show_detail = st.session_state.selected_item is not None
    if show_detail:
        col_left, col_detail, col_map = st.columns([1, 1.1, 2.1], gap="medium")
    else:
        col_left, col_map = st.columns([1, 2.2], gap="medium")
        col_detail = None

    # ----- 왼쪽 패널: 일정 목록 -----
    with col_left:
        with st.container(height=820, border=False):
            
            # 동급 탭 4개 배치 ("주변 주차장" 포함)
            tab_summary, tab_detail, tab_edit, tab_parking = st.tabs(["여행 요약", "AI 코스 가이드", "맞춤 일정 수정하기", "🅿️ 주변 주차장"])

            with tab_summary:
                for day in itinerary:
                    st.markdown(f"<div style='font-size:17px; font-weight:800; margin:16px 0 8px 2px; color:#0f172a;'>Day {day['day']}</div>", unsafe_allow_html=True)

                    for stop_no, item in enumerate(build_day_route(day), start=1):
                        meta = item["metadata"]
                        name = meta.get("name", "")
                        category = display_category(item)
                        badge = badge_label(item)
                        badge_color = BADGE_COLORS.get(badge, "#0284c7")
                        icon = "🍽️" if badge == "음식점" else "📍"
                        thumb_url = extract_thumbnail_url(meta)
                        if thumb_url:
                            avatar_html = f'<img src="{thumb_url}" style="width:100%; height:100%; object-fit:cover;">'
                        else:
                            avatar_html = f'<span>{icon}</span>'
                        is_selected = st.session_state.selected_item is item
                        row_bg = "#f0f9ff" if is_selected else "white"
                        row_border = "#0284c7" if is_selected else "#e2e8f0"

                        with st.container(key=f"row_{day['day']}_{stop_no}", border=False):
                            st.markdown(f"""
                            <div style="display:flex; align-items:center; gap:12px; padding:14px; border:1px solid {row_border}; border-radius:14px; margin-bottom:10px; background:{row_bg}; box-shadow:0 2px 6px rgba(0,0,0,0.02); transition: transform 0.2s;">
                                <div style="font-size:15px; font-weight:800; width:20px; color:#0284c7; text-align:center;">{stop_no}</div>
                                <div style="background:#e0f2fe; border-radius:50%; width:42px; height:42px; min-width:42px; overflow:hidden; display:flex; align-items:center; justify-content:center; font-size:18px;">
                                    {avatar_html}
                                </div>
                                <div style="flex:1;">
                                    <span style="background:{badge_color}; color:white; font-size:10.5px; padding:3px 8px; border-radius:4px; font-weight:700;">{badge}</span>
                                    <div style="font-size:15px; font-weight:700; margin-top:4px; color:#0f172a;">{name}</div>
                                    <div style="font-size:12.5px; color:#64748b; margin-top:2px;">{category}</div>
                                </div>
                            </div>
                            """, unsafe_allow_html=True)
                            
                            # 3. 투명 버튼: 카드 위 어디를 눌러도 작동!
                            if st.button(" ", key=f"sel_{day['day']}_{stop_no}", use_container_width=True):
                                st.session_state.selected_item = item
                                st.rerun()

            with tab_detail:
                render_ai_guide(st.session_state.latest_answer)

            with tab_edit:
                with st.container(key="edit_panel", border=False):
                    st.markdown("<div style='font-size: 15px; font-weight: 700; color: #475569; margin-bottom: 12px;'>원하시는 여행 스타일이나 변경 사항을 자유롭게 적어주세요.</div>", unsafe_allow_html=True)
                    new_query = st.text_input("수정할 내용 입력", placeholder="예: 실내 관광지 위주로 변경해줘", label_visibility="collapsed")
                    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)
                    if st.button("🚀 일정 수정 적용하기", key="apply_edit_btn", use_container_width=True):
                        if new_query:
                            with st.spinner("코스 수정 중..."):
                                run_query(new_query)
                            st.rerun()

            with tab_parking:
                render_parking_tab()

    # ----- 가운데 패널: 상세 카드 (렌더링 깨짐 원천 차단 및 예쁜 닫기 버튼) -----
    if col_detail is not None:
        with col_detail:
            with st.container(height=820, border=False):
                selected = st.session_state.selected_item
                meta = selected.get("metadata", {})

                image_url = extract_thumbnail_url(meta)
                name = html.escape(str(meta.get("name", "")))
                category = html.escape(str(display_category(selected)))
                badge = badge_label(selected)
                badge_color = BADGE_COLORS.get(badge, "#0284c7")
                address = clean_field_value(meta.get("address", ""))
                fields = detail_fields(selected)

                if image_url:
                    img_html = f'<img src="{image_url}" style="width:100%; height:100%; object-fit:cover; display:block;">'
                else:
                    img_html = '<div style="display:flex; align-items:center; justify-content:center; height:100%; color:#94a3b8; font-size:13px; background:#f1f5f9;">대표 이미지 준비 중</div>'

                row_items = []
                if address:
                    safe_address = html.escape(address)
                    row_items.append(f'''
                    <div style="display:flex; padding: 12px 0; border-bottom: 1px solid #f1f5f9;">
                        <div style="width: 72px; min-width: 72px; font-weight: 600; color: #64748b; font-size: 13.5px;">주소</div>
                        <div style="color: #1e293b; font-size: 13.5px; line-height: 1.5;">{safe_address}</div>
                    </div>
                    ''')

                for label, value in fields:
                    safe_label = html.escape(str(label))
                    safe_value = html.escape(str(value)).replace("~", "&sim;").replace("·", "&middot;")
                    row_items.append(f'''
                    <div style="display:flex; padding: 12px 0; border-bottom: 1px solid #f1f5f9;">
                        <div style="width: 72px; min-width: 72px; font-weight: 600; color: #64748b; font-size: 13.5px;">{safe_label}</div>
                        <div style="color: #1e293b; font-size: 13.5px; line-height: 1.5;">{safe_value}</div>
                    </div>
                    ''')

                rows_html = "".join(row_items)

                # textwrap.dedent 적용으로 HTML 내 마크다운 파싱 붕괴 원천 차단
                raw_html = f"""
                <div style="background: white; border: 1px solid #e2e8f0; border-radius: 16px; overflow: hidden; box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.05);">
                    <div style="position: relative; width: 100%; height: 240px; background: #f8fafc;">
                        {img_html}
                        <span style="position: absolute; top: 14px; left: 14px; background: {badge_color}; color: white; font-size: 11.5px; font-weight: 700; padding: 4px 10px; border-radius: 20px;">
                            {badge}
                        </span>
                    </div>
                    <div style="padding: 24px;">
                        <div style="display: flex; justify-content: space-between; align-items: baseline; gap: 8px; margin-bottom: 12px;">
                            <h3 style="margin: 0; font-size: 22px; font-weight: 800; color: #0f172a; letter-spacing: -0.5px;">{name}</h3>
                            <span style="font-size: 12.5px; color: #0284c7; font-weight: 700; background: #f0f9ff; padding: 4px 8px; border-radius: 6px; white-space:nowrap;">{category}</span>
                        </div>
                        <div style="height: 1px; background: #e2e8f0; margin-bottom: 12px;"></div>
                        <div style="display: flex; flex-direction: column;">
                            {rows_html}
                        </div>
                    </div>
                </div>
                """
                clean_html = re.sub(r'\n\s*', '', raw_html)
                st.markdown(clean_html, unsafe_allow_html=True)

                st.markdown("<div style='margin-top: 14px;'></div>", unsafe_allow_html=True)
                
                # 닫기 버튼을 고품질 UI로 렌더링
                if st.button("✕ 상세 정보 닫기", key="close_detail_panel", use_container_width=True):
                    st.session_state.selected_item = None
                    st.rerun()

    # ----- 오른쪽 패널: 카카오맵 SDK -----
    with col_map:
        markers_json = json.dumps(all_markers, ensure_ascii=False)
        day_paths_json = json.dumps({k: [[lat, lng] for lat, lng in v] for k, v in day_paths.items()}, ensure_ascii=False)
        estimated_days_json = json.dumps(list(estimated_days))

        selected = st.session_state.selected_item
        selected_json = "null"
        if selected is not None and has_coords(selected):
            selected_json = json.dumps({"lat": selected["metadata"]["latitude"], "lng": selected["metadata"]["longitude"]})

        selected_parking_marker = get_selected_parking_marker()
        selected_parking_json = json.dumps(selected_parking_marker, ensure_ascii=False) if selected_parking_marker else "null"

        legend_items = "".join(
            f'''<div style="display:flex; align-items:center; gap:6px;">
                    <span style="width:10px; height:10px; border-radius:50%; background:{DAY_COLORS[i % len(DAY_COLORS)]}; display:inline-block;"></span>
                    <span style="font-size:12.5px; color:#333; font-weight:600;">{i+1}일차</span>
                </div>'''
            for i in range(len(itinerary))
        )
        estimated_note = ""
        if estimated_days:
            estimated_note = '''<div style="position:absolute; bottom:14px; left:14px; z-index:10; background:white; border-radius:10px; padding:7px 14px; box-shadow:0 4px 12px rgba(0,0,0,0.1); font-size:12px; color:#64748b; font-weight:600;">┈┈ 점선: 실제 도로 대신 추정 직선 경로</div>'''

        kakao_map_html = f"""
        <div style="position:relative;">
            <div id="map" style="width:100%; height:800px; border-radius:16px; border:1px solid #e2e8f0; box-shadow:0 4px 12px rgba(0,0,0,0.05);"></div>
            <div style="position:absolute; top:14px; right:14px; z-index:10; background:white; border-radius:12px; padding:8px 16px; box-shadow:0 4px 12px rgba(0,0,0,0.1); display:flex; gap:16px;">
                {legend_items}
            </div>
            {estimated_note}
        </div>
        <script type="text/javascript" src="https://dapi.kakao.com/v2/maps/sdk.js?appkey={KAKAO_JS_KEY}&autoload=false"></script>
        <script>
        kakao.maps.load(function() {{
            var container = document.getElementById('map');
            var options = {{ center: new kakao.maps.LatLng(37.4845, 130.9057), level: 8 }};
            var map = new kakao.maps.Map(container, options);

            var markerData = {markers_json};
            var dayPaths = {day_paths_json};
            var estimatedDays = {estimated_days_json};
            var bounds = new kakao.maps.LatLngBounds();

            for (var i = 0; i < markerData.length; i++) {{
                var m = markerData[i];
                var position = new kakao.maps.LatLng(m.lat, m.lng);
                bounds.extend(position);

                var badgeHtml = '<div style="background:' + m.color + ';color:white;border-radius:50%;width:30px;height:30px;line-height:30px;text-align:center;font-size:13px;font-weight:800;border:2.5px solid white;box-shadow:0 2px 6px rgba(0,0,0,0.3);">' + m.order + '</div>';

                new kakao.maps.CustomOverlay({{ position: position, content: badgeHtml, yAnchor: 0.5, xAnchor: 0.5, zIndex: 2 }}).setMap(map);
            }}

            for (var day in dayPaths) {{
                var kakaoPath = dayPaths[day].map(function(p) {{ return new kakao.maps.LatLng(p[0], p[1]); }});
                var isEstimated = estimatedDays.indexOf(parseInt(day)) !== -1;
                if (kakaoPath.length > 1) {{
                    new kakao.maps.Polyline({{
                        path: kakaoPath,
                        strokeWeight: isEstimated ? 3 : 4,
                        strokeColor: markerData.find(m => m.day == day)?.color || '#0284c7',
                        strokeOpacity: isEstimated ? 0.55 : 0.85,
                        strokeStyle: isEstimated ? 'shortdash' : 'solid'
                    }}).setMap(map);
                }}
            }}

            var selectedParking = {selected_parking_json};
            if (selectedParking) {{
                var pPos = new kakao.maps.LatLng(selectedParking.lat, selectedParking.lng);
                var pBadgeHtml = '<div style="display:flex; flex-direction:column; align-items:center;">' +
                    '<div style="background:#1E3A8A; color:white; border-radius:50%; width:34px; height:34px; line-height:34px; text-align:center; font-size:16px; font-weight:900; border:3px solid white; box-shadow:0 3px 8px rgba(0,0,0,0.35);">P</div>' +
                    '<div style="background:white; color:#1E3A8A; font-size:11px; font-weight:800; padding:2px 8px; border-radius:8px; margin-top:4px; box-shadow:0 2px 6px rgba(0,0,0,0.15); white-space:nowrap;">' + selectedParking.name + '</div>' +
                    '</div>';
                new kakao.maps.CustomOverlay({{ position: pPos, content: pBadgeHtml, yAnchor: 1, xAnchor: 0.5, zIndex: 3 }}).setMap(map);
            }}

            var selected = {selected_json};
            if (selectedParking) {{
                map.setCenter(new kakao.maps.LatLng(selectedParking.lat, selectedParking.lng));
                map.setLevel(4);
            }} else if (selected) {{
                map.setCenter(new kakao.maps.LatLng(selected.lat, selected.lng));
                map.setLevel(4);
            }} else if (markerData.length > 0) {{
                map.setBounds(bounds, 60, 60, 60, 60);
            }}
        }});
        </script>
        """
        components.html(kakao_map_html, height=800)