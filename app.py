"""
app.py

화면 구성 - 대한민국 구석구석 디자인 참고
*모든 부분을 AI로 구성했으므로, 추후 확인 필요

1단계(initial): 질문만 받는 화면
2단계(planned): 여행요약/세부일정 탭(일자별) + 카카오맵
                장소를 클릭하면 가운데에 상세 패널이 열리고 지도가 그 장소로 확대됨
"""

import streamlit as st
import streamlit.components.v1 as components
import json
import math
import os
import re
import sys
from dotenv import load_dotenv

sys.path.append(os.path.join(os.path.dirname(__file__), "src"))

from graph import build_graph
from geo import haversine_km
from route_info_view import render_route_info 
from parse_route_intent import is_route_question
from route import resolve_routing_points, get_car_route

load_dotenv(override=True)
KAKAO_JS_KEY = os.getenv("KAKAO_JS_KEY")

st.set_page_config(page_title="울릉트립 AI 여행비서", layout="wide")

DAY_COLORS = ["#3f8efc", "#22b573", "#f5824a", "#a855f7", "#ef4444"]

# ---------- 전역 CSS ----------
st.markdown("""
<style>
.block-container { padding-top: 3rem; padding-bottom: 0.5rem; }

/* 탭 스타일: 밑줄형, 선택 시 굵은 검정 밑줄 */
button[data-baseweb="tab"] {
    font-size: 15px !important;
    font-weight: 600 !important;
    color: #666 !important;
    padding: 6px 2px !important;
    margin-right: 18px !important;
}
button[data-baseweb="tab"][aria-selected="true"] {
    color: #111 !important;
    border-bottom: 3px solid #111 !important;
}

/* 계획수정 popover 버튼을 카드 스타일로 */
div[data-testid="stPopover"] button {
    border: 1px solid #ddd !important;
    border-radius: 8px !important;
    background: white !important;
    font-size: 13px !important;
}

/* 장소 카드(row_*) 전체를 클릭 영역으로: 카드 위에 투명 버튼을 겹쳐서 올림
   (stElementContainer가 기본적으로 position:relative라 inset:0이 그 안에서만 적용되던 문제를
   버튼을 담은 stElementContainer 자체를 absolute+inset:0으로 바꿔서 해결) */
div[class*="st-key-row_"] {
    position: relative;
}
div[class*="st-key-row_"] div[data-testid="stElementContainer"]:has(div[data-testid="stButton"]) {
    position: absolute !important;
    inset: 0 !important;
}
div[class*="st-key-row_"] div[data-testid="stButton"] {
    width: 100% !important;
    height: 100% !important;
}
div[class*="st-key-row_"] div[data-testid="stButton"] button {
    width: 100% !important;
    height: 100% !important;
    opacity: 0;
    padding: 0;
    border: none;
    cursor: pointer;
}

/* 상세 패널 닫기(X) 버튼: 옆의 배지 칩과 여백/높이가 맞도록 축소 */
div[class*="st-key-detail_close_wrap"] div[data-testid="stElementContainer"] {
    display: flex;
    justify-content: flex-end;
}
div[class*="st-key-detail_close_wrap"] button {
    padding: 2.5px 9px !important;
    line-height: 1.3 !important;
    min-height: 0 !important;
}
</style>
""", unsafe_allow_html=True)

# ---------- 세션 상태 ----------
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

BADGE_COLORS = {"여행지": "#3f8efc", "음식점": "#f5824a"}


def run_query(query: str):
    """질문을 그래프에 넣어 결과를 세션에 저장하고 화면 단계를 전환

    Gemini가 일시적으로 과부하(503)여서 재시도까지 실패하면, 화면을 깨뜨리는 대신
    이전 상태를 그대로 유지한 채 안내 메시지만 띄운다.
    """
    try:
        result = st.session_state.graph_app.invoke({"query": query})
    except Exception:
        import traceback
        traceback.print_exc()  # 터미널 로그에는 원인 그대로 남김
        st.toast("AI 응답이 일시적으로 원활하지 않습니다. 잠시 후 다시 시도해주세요.", icon="⚠️")
        return

    st.session_state.latest_itinerary = result["itinerary"]
    st.session_state.latest_answer = result["answer"]
    st.session_state.stage = "planned"
    st.session_state.selected_item = None  # 새 일정이 나오면 상세 패널은 닫힌 상태로 시작


def badge_label(item: dict) -> str:
    return "음식점" if item["type"] == "restaurants" else "여행지"


def display_category(item: dict) -> str:
    meta = item["metadata"]
    if item["type"] == "restaurants":
        return meta.get("food_category") or ""  # TODO: 중식/양식 등 음식 종류 데이터 보강되면 채우기
    return meta.get("category", "")


# 상세 패널에 갈래별로 나눠서 보여줄 필드 (Chroma 메타데이터 키, 표시 라벨)
DETAIL_FIELDS = {
    "tourist_spots": [("admission_fee", "입장료"), ("operating_hours", "운영시간"), ("notes", "비고")],
    "restaurants": [("price_range", "가격대"), ("operating_hours", "운영시간"), ("signature_menu", "대표메뉴")],
}


def clean_field_value(value: str) -> str:
    """'확인필요' 같은 미확정 표시를 지우고 자투리 공백/구두점을 정리"""
    if not value:
        return ""
    cleaned = re.sub(r"확인\s*필요", "", value)
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip(" ·-/")
    return cleaned.strip()


def escape_markdown(text: str) -> str:
    """~, *, _ 등 마크다운 특수문자를 이스케이프 (예: '09:00~18:00'이 취소선으로 렌더링되는 것 방지)"""
    return re.sub(r"([~*_`#])", r"\\\1", text)


def detail_fields(item: dict) -> list:
    """선택된 장소의 갈래별 상세 정보를 [(라벨, 값), ...] 형태로 반환 ('확인필요'뿐인 필드는 제외)"""
    meta = item["metadata"]
    labels = DETAIL_FIELDS["restaurants"] if item["type"] == "restaurants" else DETAIL_FIELDS["tourist_spots"]
    result = []
    for key, label in labels:
        value = clean_field_value(meta.get(key, ""))
        if value:
            result.append((label, value))
    return result


def has_coords(item: dict) -> bool:
    meta = item["metadata"]
    return bool(meta.get("latitude")) and bool(meta.get("longitude"))


def build_day_route(day: dict) -> list:
    """하루 일정을 지도/거리 계산에 쓸 방문 순서로 정리 (관광지 절반 -> 점심 -> 나머지 관광지 -> 저녁)"""
    spots = day["spots"]
    mid = (len(spots) + 1) // 2
    route = spots[:mid]
    if day.get("lunch"):
        route.append(day["lunch"])
    route += spots[mid:]
    if day.get("dinner"):
        route.append(day["dinner"])
    return route


# ==========================================================
# 1단계: 초기 화면
# ==========================================================
if st.session_state.stage == "initial":
    st.markdown("<br><br><br><br>", unsafe_allow_html=True)
    _, center, _ = st.columns([1, 2, 1])
    with center:
        st.markdown(
            "<h2 style='text-align:center; font-weight:700;'>울릉도 여행, 무엇이든 편하게 물어보세요</h2>"
            "<p style='text-align:center; color:#888;'>AI가 여행 코스를 계획해 드립니다</p>",
            unsafe_allow_html=True,
        )
        query = st.chat_input("예: 2박 3일 여행 계획해줘")
        if query:
            # 교통편 질문이면 코스 추천 파이프라인(run_query) 대신 새 화면으로 분기
            if is_route_question(query):
                st.session_state.stage = "route_info"
            else:
                with st.spinner("여행 코스를 만드는 중..."):
                    run_query(query)
            st.rerun()

# ==========================================================
# 2단계: 계획 화면
# ==========================================================
elif st.session_state.stage == "route_info":
    if st.button("← 처음으로 돌아가기"):
        st.session_state.stage = "initial"
        st.rerun()
    render_route_info()

else:
    itinerary = st.session_state.latest_itinerary
    day_routes = [build_day_route(day) for day in itinerary]

    # 일자별 색상을 입힌 지도 마커 + 총 이동거리
    all_markers = []
    day_paths = {}  
    walk_paths = []  # 차도 끝점 ↔ 실제 마커 점선용 좌표 리스트
    total_km = 0.0
    JITTER_DEG = 0.0004 

    for day_idx, route in enumerate(day_routes):
        color = DAY_COLORS[day_idx % len(DAY_COLORS)]
        prev = None
        order = 1 
        seen_coords = {}
        day_km = 0.0
        day_points = []
        day_names = []
        item_coords_list = []  # 당일 각 장소의 (원본lat, 원본lng, routing_lat, routing_lng,이름) 관리

        for item in route:
            if not has_coords(item):
                continue
            meta = item["metadata"]
            lat, lng = float(meta["latitude"]), float(meta["longitude"])
            
            r_lat = meta.get("routing_latitude")
            r_lng = meta.get("routing_longitude")
            
            has_routing = bool(r_lat and r_lng and str(r_lat).strip() != "" and str(r_lng).strip() != "")
            route_lat = float(r_lat) if has_routing else lat
            route_lng = float(r_lng) if has_routing else lng

            day_points.append((route_lng, route_lat))
            day_names.append(meta.get("name", "이름없음"))
            item_coords_list.append((lat, lng, route_lat, route_lng, meta.get("name", "")))

            # 지도 마커용 중복 좌표 보정(Jittering) 처리
            coord_key = (round(lat, 5), round(lng, 5))
            dup_index = seen_coords.get(coord_key, 0)
            seen_coords[coord_key] = dup_index + 1
            marker_lat = lat + JITTER_DEG * math.cos(dup_index * 2.4) if dup_index > 0 else lat
            marker_lng = lng + JITTER_DEG * math.sin(dup_index * 2.4) if dup_index > 0 else lng

            all_markers.append({
                "order": order, "day": day_idx + 1, "color": color,
                "lat": marker_lat, "lng": marker_lng,
                "real_lat": lat, "real_lng": lng
            })
            if prev is not None:
                day_km += haversine_km(prev["lat"], prev["lng"], lat, lng)
            prev = {"lat": lat, "lng": lng}
            order += 1

        # 카카오모빌리티 API 호출
        path, dist_m, _dur_s = get_car_route(tuple(day_points), day_names)
        if path:
            day_paths[day_idx + 1] = path
            total_km += dist_m / 1000

            # (방안 A) 라우팅 좌표(주차장)와 원본 마커 위치 간 거리가 있으면 점선(walk_paths) 추가
            for real_lat, real_lng, route_lat, route_lng, spot_name in item_coords_list:
                dist_m_walk = haversine_km(route_lat, route_lng, real_lat, real_lng) * 1000.0
                # 라우팅 위치와 마커 위치 차이가 10m 이상 ~ 1km 이내일 때 보행 점선 생성
                if 10.0 <= dist_m_walk <= 1000.0:
                    walk_paths.append({
                        "color": color,
                        "path": [[route_lat, route_lng], [real_lat, real_lng]]
                    })
        else:
            total_km += day_km

    total_spots = sum(len(day["spots"]) for day in itinerary)
    meal_count = sum((1 if day.get("lunch") else 0) + (1 if day.get("dinner") else 0) for day in itinerary)
    nights = max(len(itinerary) - 1, 0)

    # 해시태그 추출
    hashtags = []
    for day in itinerary:
        for spot in day["spots"]:
            for c in str(spot["metadata"].get("category", "")).split("/"):
                c = c.strip()
                if c and c not in hashtags:
                    hashtags.append(c)
    hashtag_html = "".join(
        f"<span style='background:rgba(255,255,255,0.92); border-radius:16px; "
        f"padding:4px 12px; font-size:12.5px; color:#333; margin-right:6px;'>#{t}</span>"
        for t in hashtags[:4]
    )

    show_detail = st.session_state.selected_item is not None
    if show_detail:
        col_left, col_detail, col_map = st.columns([1, 1.1, 2.1], gap="medium")
    else:
        col_left, col_map = st.columns([1, 2.2], gap="medium")
        col_detail = None

    # ---------------- 왼쪽 패널 (지도 높이에 맞춘 고정 높이 + 내부 스크롤) ----------------
    with col_left:
      with st.container(height=780, border=False):
        tab_summary, tab_detail = st.tabs(["여행요약", "세부일정"])

        # ===== 여행요약 =====
        with tab_summary:
            # 헤더 행: 계획수정 popover (여행요약 박스 안에서 입력 가능)
            head_l, head_r = st.columns([2.4, 1])
            with head_r:
                with st.popover("✏️ 계획수정", use_container_width=True):
                    st.caption("수정하고 싶은 내용을 입력해주세요")
                    new_query = st.text_input(
                        "수정 요청", key="edit_input",
                        label_visibility="collapsed",
                        placeholder="예: 실내 관광지로 바꿔줘",
                    )
                    if st.button("적용", key="edit_submit", use_container_width=True):
                        if new_query:
                            with st.spinner("코스를 다시 만드는 중..."):
                                run_query(new_query)
                            st.rerun()

            # 파란 헤더 카드 (구석구석 스타일)
            st.markdown(f"""
            <div style="background:linear-gradient(135deg,#3f8efc,#4aa3df);
                        border-radius:14px; padding:18px 18px 16px 18px; color:white;">
                <div style="font-size:18px; font-weight:800; letter-spacing:-0.3px;">
                    이효림님을 위한 여행코스
                </div>
                <div style="background:white; border-radius:12px; padding:14px;
                            margin-top:12px; color:#333; display:flex; align-items:center; gap:14px;">
                    <div style="background:#3f8efc; color:white; border-radius:50%;
                                min-width:60px; height:60px; display:flex; align-items:center;
                                justify-content:center; font-weight:700; font-size:12.5px;">
                        {nights}박 {len(itinerary)}일
                    </div>
                    <div style="font-size:13.5px; line-height:1.75;">
                        · <b>총 이동거리</b> | 약 {total_km:.0f}km<br>
                        · <b>여행지역</b> | 경북 울릉군<br>
                        · 여행지 {total_spots}곳 + 식사 {meal_count}회
                    </div>
                </div>
                <div style="margin-top:12px;">{hashtag_html}</div>
            </div>
            """, unsafe_allow_html=True)


            # 일자별 장소 리스트 (구석구석 스타일 카드, 클릭하면 상세 패널 + 지도 확대)
            for day in itinerary:
                st.markdown(f"<div style='font-size:17px; font-weight:800; margin:16px 0 4px 2px;'>Day {day['day']}</div>",
                            unsafe_allow_html=True)

                for stop_no, item in enumerate(build_day_route(day), start=1):
                    meta = item["metadata"]
                    name = meta.get("name", "")
                    category = display_category(item)
                    badge = badge_label(item)
                    badge_color = BADGE_COLORS[badge]
                    icon = "🍽️" if badge == "음식점" else "📍"
                    is_selected = st.session_state.selected_item is item
                    row_bg = "#eef4ff" if is_selected else "white"

                    with st.container(key=f"row_{day['day']}_{stop_no}", border=False):
                        st.markdown(f"""
                        <div style="display:flex; align-items:center; gap:14px;
                                    padding:14px 4px; border-bottom:1px solid #eee; background:{row_bg};">
                            <div style="font-size:17px; font-weight:700; width:18px; color:#222;">{stop_no}</div>
                            <div style="background:#eef4ff; border-radius:50%; width:52px; height:52px;
                                        display:flex; align-items:center; justify-content:center; font-size:22px;">
                                {icon}
                            </div>
                            <div style="flex:1;">
                                <span style="background:{badge_color}; color:white; font-size:11px;
                                             padding:2.5px 9px; border-radius:4px; font-weight:600;">{badge}</span>
                                <div style="font-size:15.5px; font-weight:700; margin-top:5px; color:#111;">{name}</div>
                                <div style="font-size:12.5px; color:#999; margin-top:2px;">{category}</div>
                            </div>
                        </div>
                        """, unsafe_allow_html=True)
                        if st.button(" ", key=f"sel_{day['day']}_{stop_no}", use_container_width=True):
                            st.session_state.selected_item = item
                            st.rerun()

        # ===== 세부일정 =====
        with tab_detail:
            st.markdown(st.session_state.latest_answer)

    # ---------------- 가운데: 선택한 장소 상세 패널 (선택했을 때만 표시) ----------------
    if col_detail is not None:
        with col_detail:
            with st.container(height=780, border=True):
                selected = st.session_state.selected_item
                meta = selected["metadata"]
                badge = badge_label(selected)
                category = display_category(selected)
                address = clean_field_value(meta.get("address", ""))
                fields = detail_fields(selected)

                # 이미지 자리 (실제 사진 데이터 준비되면 여기에 st.image로 교체)
                st.markdown("""
                <div style="width:100%; height:180px; border-radius:10px; margin-bottom:14px;
                            background:#eef4ff;"></div>
                """, unsafe_allow_html=True)

                head_l, head_r = st.columns([3, 1], vertical_alignment="center")
                with head_l:
                    st.markdown(
                        f"<span style='background:{BADGE_COLORS[badge]}; color:white; font-size:11px; "
                        f"padding:2.5px 9px; border-radius:4px; font-weight:600;'>{badge}</span>",
                        unsafe_allow_html=True,
                    )
                with head_r:
                    with st.container(key="detail_close_wrap"):
                        if st.button("✕", key="deselect_item"):
                            st.session_state.selected_item = None
                            st.rerun()

                st.markdown(f"### {meta.get('name', '')}")
                if category:
                    st.caption(category)

                if address:
                    st.markdown(f" **주소**　{escape_markdown(address)}")
                if fields:
                    st.markdown(" **안내**")
                    for label, value in fields:
                        st.markdown(f"- **{label}**：{escape_markdown(value)}")

    # ---------------- 오른쪽: 카카오맵 ----------------
    with col_map:
        markers_json = json.dumps(all_markers, ensure_ascii=False)
        day_paths_json = json.dumps(
            {k: [[lat, lng] for lat, lng in v] for k, v in day_paths.items()},
            ensure_ascii=False,
        )
        walk_paths_json = json.dumps(walk_paths, ensure_ascii=False)

        selected = st.session_state.selected_item
        selected_json = "null"
        if selected is not None and has_coords(selected):
            selected_json = json.dumps({
                "lat": selected["metadata"]["latitude"],
                "lng": selected["metadata"]["longitude"],
            })

        legend_items = "".join(
            f"""<div style="display:flex; align-items:center; gap:6px;">
                    <span style="width:10px; height:10px; border-radius:50%;
                                 background:{DAY_COLORS[i % len(DAY_COLORS)]}; display:inline-block;"></span>
                    <span style="font-size:12.5px; color:#333;">{i+1}일차</span>
                </div>"""
            for i in range(len(itinerary))
        )

        kakao_map_html = f"""
        <div style="position:relative;">
            <div id="map" style="width:100%; height:760px; border-radius:8px;"></div>
            <div style="position:absolute; top:12px; right:12px; z-index:10;
                        background:white; border-radius:10px; padding:10px 16px;
                        box-shadow:0 2px 8px rgba(0,0,0,0.15);
                        display:flex; gap:16px;">
                {legend_items}
            </div>
        </div>
        <script type="text/javascript"
                src="https://dapi.kakao.com/v2/maps/sdk.js?appkey={KAKAO_JS_KEY}&autoload=false"></script>
        <script>
        kakao.maps.load(function() {{
            var container = document.getElementById('map');
            var options = {{
                center: new kakao.maps.LatLng(37.4845, 130.9057),
                level: 8
            }};
            var map = new kakao.maps.Map(container, options);

            var markerData = {markers_json};
            var dayPaths = {day_paths_json};
            var walkPaths = {walk_paths_json};
            var bounds = new kakao.maps.LatLngBounds();

            // 1. 마커 오버레이 생성
            for (var i = 0; i < markerData.length; i++) {{
                var m = markerData[i];
                var position = new kakao.maps.LatLng(m.lat, m.lng);
                bounds.extend(position);

                var badgeHtml = '<div style="background:' + m.color + ';color:white;border-radius:50%;' +
                    'width:30px;height:30px;line-height:30px;text-align:center;' +
                    'font-size:14px;font-weight:700;border:2.5px solid white;' +
                    'box-shadow:0 1px 4px rgba(0,0,0,0.35);">' + m.order + '</div>';

                new kakao.maps.CustomOverlay({{
                    position: position, content: badgeHtml,
                    yAnchor: 0.5, xAnchor: 0.5, zIndex: 2
                }}).setMap(map);
            }}

            // 2. 차량 경로 (실선)
            for (var day in dayPaths) {{
                var kakaoPath = dayPaths[day].map(function(p) {{ return new kakao.maps.LatLng(p[0], p[1]); }});
                if (kakaoPath.length > 1) {{
                    new kakao.maps.Polyline({{
                        path: kakaoPath, strokeWeight: 3.5,
                        strokeColor: markerData.find(m => m.day == day)?.color || '#3f8efc',
                        strokeOpacity: 0.85, strokeStyle: 'solid'
                    }}).setMap(map);
                }}
            }}

            // 3. 차도 끝점 ~ 마커 보행 구간 (점선)
            for (var w = 0; w < walkPaths.length; w++) {{
                var wp = walkPaths[w];
                var dashKakaoPath = wp.path.map(function(p) {{ return new kakao.maps.LatLng(p[0], p[1]); }});
                new kakao.maps.Polyline({{
                    path: dashKakaoPath,
                    strokeWeight: 3,
                    strokeColor: wp.color,
                    strokeOpacity: 0.8,
                    strokeStyle: 'dash'
                }}).setMap(map);
            }}

            var selected = {selected_json};
            if (selected) {{
                map.setCenter(new kakao.maps.LatLng(selected.lat, selected.lng));
                map.setLevel(4);
            }} else if (markerData.length > 0) {{
                map.setBounds(bounds, 60, 60, 60, 60);
            }}
        }});
        </script>
        """
        components.html(kakao_map_html, height=780)