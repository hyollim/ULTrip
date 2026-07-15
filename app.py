# """
# app.py

# 프로토타입 채팅 + 지도 통합 화면 (streamlit)
# Input: 사용자 채팅 메시지
# Output: 화면 왼쪽 - 채팅 대화 + 검색된 관광지 리스트 / 화면 오른쪽 - 지도에 마커 표시
# """
# import streamlit as st
# import streamlit.components.v1 as components
# import json
# import os 
# import sys
# from dotenv import load_dotenv

# sys.path.append(os.path.join(os.path.dirname(__file__), "src"))
# from graph import build_graph

# load_dotenv(override=True)
# KAKAO_JS_KEY = os.getenv("KAKAO_JS_KEY")

# st.set_page_config(page_title="울릉트립 AI 여행비서", layout="wide")


# # 그래프는 한 번만 생성해서 재사용
# if "graph_app" not in st.session_state:
#     st.session_state.graph_app = build_graph()

# # 대화 기록과 최신 검색 결과를 세션에 저장
# if "chat_history" not in st.session_state:
#     st.session_state.chat_history = []
# if "latest_items" not in st.session_state:
#     st.session_state.latest_items = []


# st.title("울릉트립 AI 여행비서")

# col_chat, col_map = st.columns([1, 1.2])

# # ---------- 채팅 + 관광지 리스트 -------
# with col_chat:
#     st.subheader("채팅")

#     # 이전 대화 기록 표시
#     for question, answer in st.session_state.chat_history:
#         with st.chat_message("user"):
#             st.write(question)
#         with st.chat_message("assistant"):
#             st.write(answer)

#     # 새 질문 입력창
#     user_input = st.chat_input("울릉도 여행 계획을 세워봐요.")

#     if user_input:
#         with st.chat_message("user"):
#             st.write(user_input)

#         with st.spinner("검색하고 답변을 만드는 중..."):
#             result = st.session_state.graph_app.invoke({"query": user_input})

#         with st.chat_message("assistant"):
#             st.write(result["answer"])

#         # 대화 기록과 최신 검색 결과(지도+리스트용) 갱신
#         st.session_state.chat_history.append((user_input, result["answer"]))
#         st.session_state.latest_items = result["items"]

#         st.rerun()  # 화면을 다시 그려서 리스트/지도가 최신 결과로 갱신되게 함

#     # 검색된 관광지 리스트 표시
#     if st.session_state.latest_items:
#         st.divider()
#         st.subheader("📍 추천 관광지")

#         for i, item in enumerate(st.session_state.latest_items, start=1):
#             meta = item["metadata"]
#             with st.container(border=True):
#                 st.markdown(f"**{i}. {meta.get('name', '')}**")
#                 st.caption(meta.get("category", ""))

    
# # ---------- 카ㅏ카오맵 -------
# with col_map:
#     st.subheader("🗺️ 지도")

#     markers = []
#     for i, item in enumerate(st.session_state.latest_items, start=1):
#         meta = item["metadata"]
#         lat = meta.get("latitude")
#         lng = meta.get("longitude")
#         if lat and lng:
#             markers.append({"name": meta.get("name", ""), "lat": lat, "lng": lng, "order": i})

#     markers_json = json.dumps(markers, ensure_ascii=False)

#     kakao_map_html = f"""
#     <div id="map" style="width:100%;height:520px;"></div>
#     <script type="text/javascript" src="//dapi.kakao.com/v2/maps/sdk.js?appkey={KAKAO_JS_KEY}"></script>
#     <script>
#         var container = document.getElementById('map');
#         var options = {{
#             center: new kakao.maps.LatLng(37.4845, 130.9057),
#             level: 6  // 확대 레벨 조정 (숫자가 작을수록 확대)
#         }};
#         var map = new kakao.maps.Map(container, options);

#         var markers = {markers_json};
#         var bounds = new kakao.maps.LatLngBounds();  // 마커들이 다 보이게 지도 범위 자동 조정용

#         markers.forEach(function(m) {{
#             var position = new kakao.maps.LatLng(m.lat, m.lng);
#             bounds.extend(position);

#             // 숫자가 표시된 원형 배지를 커스텀 오버레이로 그림
#             var content = '<div style="' +
#                 'background:#4285F4; color:white; border-radius:50%; ' +
#                 'width:28px; height:28px; display:flex; align-items:center; justify-content:center; ' +
#                 'font-size:14px; font-weight:bold; border:2px solid white; ' +
#                 'box-shadow:0 1px 3px rgba(0,0,0,0.3);">' +
#                 m.order + '</div>';

#             var customOverlay = new kakao.maps.CustomOverlay({{
#                 position: position,
#                 content: content,
#                 yAnchor: 0.5
#             }});
#             customOverlay.setMap(map);

#             // 클릭하면 이름을 보여주는 인포윈도우 (투명 마커를 하나 더 얹어서 클릭 이벤트 처리)
#             var clickMarker = new kakao.maps.Marker({{
#                 position: position,
#                 opacity: 0  // 안 보이게, 클릭 이벤트만 담당
#             }});
#             clickMarker.setMap(map);

#             var infowindow = new kakao.maps.InfoWindow({{
#                 content: '<div style="padding:5px;font-size:13px;">' + m.order + '. ' + m.name + '</div>'
#             }});

#             kakao.maps.event.addListener(clickMarker, 'click', function() {{
#                 infowindow.open(map, clickMarker);
#             }});
#         }});

#         // 마커가 있으면, 모든 마커가 화면에 다 들어오도록 자동으로 확대/축소
#         if (markers.length > 0) {{
#             map.setBounds(bounds);
#         }}
#     </script>
#     """

#     components.html(kakao_map_html, height=540)


"""
app.py

역할: 울릉트립 AI 여행비서 - 대한민국 구석구석 'AI콕콕 플래너' 스타일 UI
1단계(initial): 질문만 받는 화면
2단계(planned): 여행요약/세부일정/연관기사/여행톡 탭 + 카카오맵 (좌:우 = 1:2.2)
"""

import streamlit as st
import streamlit.components.v1 as components
import json
import math
import os
import sys
from dotenv import load_dotenv

sys.path.append(os.path.join(os.path.dirname(__file__), "src"))
from graph import build_graph

load_dotenv(override=True)
KAKAO_JS_KEY = os.getenv("KAKAO_JS_KEY")

st.set_page_config(page_title="울릉트립 AI 여행비서", layout="wide")

# ---------- 전역 CSS (구석구석 느낌으로 Streamlit 기본 스타일 오버라이드) ----------
st.markdown("""
<style>
/* 상단 여백 축소 */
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
</style>
""", unsafe_allow_html=True)

# ---------- 세션 상태 ----------
if "graph_app" not in st.session_state:
    st.session_state.graph_app = build_graph()
if "stage" not in st.session_state:
    st.session_state.stage = "initial"
if "latest_items" not in st.session_state:
    st.session_state.latest_items = []
if "latest_answer" not in st.session_state:
    st.session_state.latest_answer = ""


def run_query(query: str):
    """질문을 그래프에 넣어 결과를 세션에 저장하고 화면 단계를 전환"""
    result = st.session_state.graph_app.invoke({"query": query})
    st.session_state.latest_items = result["items"]
    st.session_state.latest_answer = result["answer"]
    st.session_state.stage = "planned"


def haversine_km(lat1, lng1, lat2, lng2) -> float:
    """두 좌표 사이 직선거리(km) - 총 이동거리 표시용"""
    R = 6371
    d_lat = math.radians(lat2 - lat1)
    d_lng = math.radians(lng2 - lng1)
    a = (math.sin(d_lat / 2) ** 2
         + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(d_lng / 2) ** 2)
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


# ==========================================================
# 1단계: 초기 화면
# ==========================================================
if st.session_state.stage == "initial":
    st.markdown("<br><br><br><br>", unsafe_allow_html=True)
    _, center, _ = st.columns([1, 2, 1])
    with center:
        st.markdown(
            "<h2 style='text-align:center; font-weight:700;'>울릉도 여행, 무엇이든 편하게 물어보세요</h2>"
            "<p style='text-align:center; color:#888;'>AI가 관광지 추천부터 동선까지 계획해 드립니다</p>",
            unsafe_allow_html=True,
        )
        query = st.chat_input("예: 전망 좋은 관광지 추천해줘")
        if query:
            with st.spinner("여행 코스를 만드는 중..."):
                run_query(query)
            st.rerun()

# ==========================================================
# 2단계: 계획 화면 (구석구석 스타일)
# ==========================================================
else:
    items = st.session_state.latest_items

    # 좌표 있는 항목만 마커/거리 계산 대상으로
    marker_items = []
    for i, item in enumerate(items, start=1):
        meta = item["metadata"]
        lat, lng = meta.get("latitude"), meta.get("longitude")
        if lat and lng:
            marker_items.append({
                "order": i, "name": meta.get("name", ""),
                "category": meta.get("category", ""), "lat": lat, "lng": lng,
            })

    # 총 이동거리(직선거리 합산) 계산
    total_km = 0.0
    for a, b in zip(marker_items, marker_items[1:]):
        total_km += haversine_km(a["lat"], a["lng"], b["lat"], b["lng"])

    # 해시태그: 카테고리에서 추출 (중복 제거)
    hashtags = []
    for m in marker_items:
        for c in str(m["category"]).split("/"):
            c = c.strip()
            if c and c not in hashtags:
                hashtags.append(c)
    hashtag_html = "".join(
        f"<span style='background:rgba(255,255,255,0.92); border-radius:16px; "
        f"padding:4px 12px; font-size:12.5px; color:#333; margin-right:6px;'>#{t}</span>"
        for t in hashtags[:4]
    )

    col_left, col_map = st.columns([1, 2.2], gap="medium")

    # ---------------- 왼쪽 패널 ----------------
    with col_left:
        tab_summary, tab_detail = st.tabs(
            ["여행요약", "세부일정"]
        # tab_summary, tab_detail, tab_news, tab_talk = st.tabs(
            # ["여행요약", "세부일정", "연관기사", "여행톡"]

        )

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
                        당일여행
                    </div>
                    <div style="font-size:13.5px; line-height:1.75;">
                        · <b>총 이동거리</b> | 약 {total_km:.0f}km<br>
                        · <b>여행지역</b> | 경북 울릉군<br>
                        · 총 {len(items)}개 여행지 추천!
                    </div>
                </div>
                <div style="margin-top:12px;">{hashtag_html}</div>
            </div>
            """, unsafe_allow_html=True)

            # AI 답변은 접이식으로 (카드 아래)
            with st.expander("🤖 AI 추천 설명 보기"):
                st.write(st.session_state.latest_answer)

            # Day 1 장소 리스트 (구석구석 스타일 카드)
            st.markdown("<div style='font-size:17px; font-weight:800; margin:16px 0 4px 2px;'>Day 1</div>",
                        unsafe_allow_html=True)

            list_html = ""
            for i, item in enumerate(items, start=1):
                meta = item["metadata"]
                name = meta.get("name", "")
                category = meta.get("category", "")
                list_html += f"""
                <div style="display:flex; align-items:center; gap:14px;
                            padding:14px 4px; border-bottom:1px solid #eee;">
                    <div style="font-size:17px; font-weight:700; width:18px; color:#222;">{i}</div>
                    <div style="background:#eef4ff; border-radius:50%; width:52px; height:52px;
                                display:flex; align-items:center; justify-content:center; font-size:22px;">
                        📍
                    </div>
                    <div style="flex:1;">
                        <span style="background:#3f8efc; color:white; font-size:11px;
                                     padding:2.5px 9px; border-radius:4px; font-weight:600;">여행지</span>
                        <div style="font-size:15.5px; font-weight:700; margin-top:5px; color:#111;">{name}</div>
                        <div style="font-size:12.5px; color:#999; margin-top:2px;">{category}</div>
                    </div>
                </div>
                """
            st.markdown(list_html, unsafe_allow_html=True)

        # ===== 세부일정 =====
        with tab_detail:
            st.markdown("<div style='font-size:17px; font-weight:800; margin:6px 0;'>Day 1</div>",
                        unsafe_allow_html=True)
            for i, item in enumerate(items, start=1):
                meta = item["metadata"]
                with st.container(border=True):
                    st.markdown(f"**{i}. {meta.get('name', '')}**")
                    st.caption(meta.get("category", ""))
                    st.caption(item["document"][:100] + "...")

        # # ===== 연관기사 / 여행톡 =====
        # with tab_news:
        #     st.markdown(
        #         "<div style='text-align:center; color:#aaa; padding:60px 0;'>"
        #         "📄<br>연관 기사를 찾을 수 없습니다.</div>", unsafe_allow_html=True)
        # with tab_talk:
        #     st.markdown(
        #         "<div style='text-align:center; color:#aaa; padding:60px 0;'>"
        #         "💬<br>등록된 댓글이 없습니다.</div>", unsafe_allow_html=True)

    # ---------------- 오른쪽: 카카오맵 ----------------
    with col_map:
        markers_json = json.dumps(marker_items, ensure_ascii=False)

        kakao_map_html = f"""
        <div id="map" style="width:100%; height:760px; border-radius:8px;"></div>
        <script type="text/javascript" src="//dapi.kakao.com/v2/maps/sdk.js?appkey={KAKAO_JS_KEY}"></script>
        <script>
            var container = document.getElementById('map');
            var options = {{
                center: new kakao.maps.LatLng(37.4845, 130.9057),
                level: 8
            }};
            var map = new kakao.maps.Map(container, options);

            var markerData = {markers_json};
            var bounds = new kakao.maps.LatLngBounds();
            var linePath = [];

            for (var i = 0; i < markerData.length; i++) {{
                var m = markerData[i];
                var position = new kakao.maps.LatLng(m.lat, m.lng);
                bounds.extend(position);
                linePath.push(position);

                var badgeHtml = '<div style="background:#3f8efc;color:white;border-radius:50%;' +
                    'width:30px;height:30px;line-height:30px;text-align:center;' +
                    'font-size:14px;font-weight:700;border:2.5px solid white;' +
                    'box-shadow:0 1px 4px rgba(0,0,0,0.35);">' + m.order + '</div>';

                var overlay = new kakao.maps.CustomOverlay({{
                    position: position, content: badgeHtml,
                    yAnchor: 0.5, xAnchor: 0.5, zIndex: 2
                }});
                overlay.setMap(map);

                var clickMarker = new kakao.maps.Marker({{ position: position, opacity: 0 }});
                clickMarker.setMap(map);

                var infowindow = new kakao.maps.InfoWindow({{
                    content: '<div style="padding:6px 10px;font-size:13px;">' +
                             m.order + '. ' + m.name + '</div>'
                }});
                kakao.maps.event.addListener(clickMarker, 'click', (function(mk, iw) {{
                    return function() {{ iw.open(map, mk); }};
                }})(clickMarker, infowindow));
            }}

            if (linePath.length > 1) {{
                var polyline = new kakao.maps.Polyline({{
                    path: linePath, strokeWeight: 3.5, strokeColor: '#3f8efc',
                    strokeOpacity: 0.85, strokeStyle: 'solid'
                }});
                polyline.setMap(map);
            }}

            if (markerData.length > 0) {{
                map.setBounds(bounds, 60, 60, 60, 60);  // 여백을 두고 모든 마커가 보이게
            }}
        </script>
        """
        components.html(kakao_map_html, height=780)