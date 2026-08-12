"""
parking.py

울릉도 주요 주차장 정보
"""

import os
import requests
import streamlit as st

PARKING_LOTS = [
    {
        "name": "저동공영주차장",
        "address": "경상북도 울릉군 울릉읍 도동리 299",
        "category": "공영",
        "hours": "매일 00:00~24:00",
        "fee": "30분 / 300원",
        "lat": 37.4917552416064,
        "lng": 130.91000429341625,
    },
    {
        "name": "울릉지사주차장",
        "address": "경상북도 울릉군 울릉읍 도동리 206-14",
        "category": "공영",
        "hours": "매일 09:00~18:00",
        "fee": "무료",
        "lat": 37.48467551560074,
        "lng": 130.90592275118325,
    },
    {
        "name": "도동공영주차장",
        "address": "경상북도 울릉군 울릉읍 도동2길 23",
        "category": "공영",
        "hours": "매일 00:00~24:00",
        "fee": "60분당 1,000원",
        "lat": 37.48313695477075,
        "lng": 130.90778888069696,
    },
    {
        "name": "울릉군 공영주차장",
        "address": "경상북도 울릉군 울릉읍 도동2길 96",
        "category": "공영",
        "hours": "매일 08:00~20:00",
        "fee": "30분 300원 (10분당 100원 추가)",
        "lat": 37.48488817767162,
        "lng": 130.90419084104727,
    },
]


def _geocode_address(address: str):
    """[백업용] 카카오 로컬 API(주소 검색)로 주소 -> (lat, lng) 변환. 실패 시 None.
    PARKING_LOTS에 좌표가 없는 항목이 생겼을 때만 호출된다."""
    key = os.getenv("KAKAO_REST_API_KEY")
    if not key:
        return None
    try:
        res = requests.get(
            "https://dapi.kakao.com/v2/local/search/address.json",
            headers={"Authorization": f"KakaoAK {key}"},
            params={"query": address},
            timeout=5,
        )
        res.raise_for_status()
        docs = res.json().get("documents", [])
        if docs:
            return float(docs[0]["y"]), float(docs[0]["x"])
    except Exception as e:
        print(f"[parking] 지오코딩 실패({address}): {e}")
    return None
 
 
@st.cache_data(ttl=86400, show_spinner=False)
def get_parking_lots() -> list:
    """주차장 목록 반환. 좌표가 하드코딩돼 있으면 그대로 쓰고, 없는 항목만 지오코딩으로 보완."""
    result = []
    for lot in PARKING_LOTS:
        entry = dict(lot)
        if not entry.get("lat") or not entry.get("lng"):
            coords = _geocode_address(entry["address"])
            entry["lat"], entry["lng"] = coords if coords else (None, None)
        result.append(entry)
    return result
 
 
def _ensure_session_state():
    if "selected_parking" not in st.session_state:
        st.session_state.selected_parking = None
 
 
def render_parking_tab():
    """'🅿️ 주변 주차장' 탭 내용을 렌더링.
    카드 전체(이름/주소 영역)를 누르면 지도에 위치가 표시되고, 우측 상단 '세부정보'만 따로
    눌러야 구분/운영시간/요금이 펼쳐진다(같은 카드 안, 회색 배경)."""
    _ensure_session_state()
 
    st.markdown(
        "<div style='font-size:13px; color:#64748b; margin:16px 2px 12px 2px;'>"
        "주차장을 누르면 지도에 위치가 표시돼요.</div>",
        unsafe_allow_html=True,
    )
 
    parking_lots = get_parking_lots()
 
    for idx, lot in enumerate(parking_lots):
        is_selected = (
            st.session_state.selected_parking is not None
            and st.session_state.selected_parking["name"] == lot["name"]
        )
        border_color = "#0284c7" if is_selected else "#e2e8f0"
 
        # row_ 접두 키 컨테이너: 이 컨테이너 전체 위에 투명 버튼이 덮여서 카드 클릭 -> 지도 선택.
        # <summary>는 z-index를 투명 버튼보다 높게 줘서 그 부분만 클릭이 버튼을 뚫고 details 토글로 감.
        with st.container(key=f"row_parking_{idx}", border=False):
            st.markdown(f"""
            <div style="background:white; border:1px solid {border_color}; border-radius:16px; overflow:hidden; box-shadow:0 2px 6px rgba(0,0,0,0.02); position:relative;">
                <div style="position:relative;">
                    <div style="display:flex; align-items:center; gap:14px; padding:16px 78px 16px 16px;">
                        <div style="background:#e0f2fe; border-radius:50%; width:52px; height:52px; min-width:52px; display:flex; align-items:center; justify-content:center; font-size:22px;">🅿️</div>
                        <div style="flex:1; min-width:0;">
                            <div style="font-size:15.5px; font-weight:800; color:#0f172a;">{lot['name']}</div>
                            <div style="font-size:12.5px; color:#64748b; margin-top:2px;">{lot['address']}</div>
                        </div>
                    </div>
                    <details>
                        <summary style="position:absolute; top:16px; right:16px; z-index:11; list-style:none; cursor:pointer; font-size:12px; color:#64748b; font-weight:700; background:white; padding:2px 4px; border-radius:4px;">세부정보 ▾</summary>
                        <div style="background:#F8FAFC; padding:16px; border-top:1px solid #F1F5F9; display:flex; flex-direction:column; gap:14px;">
                            <div>
                                <div style="font-size:12.5px; font-weight:800; color:#0f172a; margin-bottom:4px;">주차장 구분</div>
                                <div style="font-size:12.5px; color:#475569;">{lot['category']}</div>
                            </div>
                            <div>
                                <div style="font-size:12.5px; font-weight:800; color:#0f172a; margin-bottom:4px;">운영시간</div>
                                <div style="font-size:12.5px; color:#475569; line-height:1.6;">{lot['hours']}</div>
                            </div>
                            <div>
                                <div style="font-size:12.5px; font-weight:800; color:#0f172a; margin-bottom:6px;">요금</div>
                                <div style="display:flex; justify-content:space-between; font-size:12.5px; color:#475569; border-bottom:1px dotted #cbd5e1; padding-bottom:6px;">
                                    <span>기본요금</span><span style="font-weight:700; color:#0f172a;">{lot['fee']}</span>
                                </div>
                            </div>
                        </div>
                    </details>
                </div>
            </div>
            """, unsafe_allow_html=True)
 
            if st.button(" ", key=f"sel_parking_{idx}", use_container_width=True):
                st.session_state.selected_parking = lot
                st.rerun()
 
        st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)
 
    if st.session_state.selected_parking is not None:
        if st.button("✕ 지도에서 숨기기", key="clear_parking", use_container_width=True):
            st.session_state.selected_parking = None
            st.rerun()
 
 
def get_selected_parking_marker():
    """지도 JS에 넘길 선택된 주차장 정보 {name, lat, lng}. 선택 없음/좌표 없음이면 None."""
    _ensure_session_state()
    lot = st.session_state.selected_parking
    if lot and lot.get("lat") and lot.get("lng"):
        return {"name": lot["name"], "lat": lot["lat"], "lng": lot["lng"]}
    return None
 