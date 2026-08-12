"""
weather_banner.py

app.py의 '실시간 날씨 반영' 배너를 렌더링
"""

import streamlit as st

_SKY_ICON = {
    "맑음": "☀️",
    "구름조금": "🌤️",
    "구름많음": "⛅",
    "흐림": "☁️",
}


def render_weather_banner(itinerary: list):
    """실시간 날씨 반영 스트립 (박스 없는 인라인 버전).

    Args:
        itinerary: 전체 일정 리스트. 각 day는 day["day"](일차 번호)와
                   day.get("weather_info")(없으면 해당 일차는 건너뜀)를 가져야 함.
                   weather_info = {"sky": str, "max_pop": int, "is_rainy": bool}
    """
    days_with_weather = [d for d in itinerary if d.get("weather_info")]
    if not days_with_weather:
        return

    chips = []
    for d in days_with_weather:
        info = d["weather_info"]
        icon = _SKY_ICON.get(info["sky"], "🌡️")
        if info["is_rainy"]:
            color, bg = "#1D4ED8", "#EFF6FF"
        else:
            color, bg = "#475569", "#F8FAFC"
        chips.append(
            f'''<span style="font-size:13px; color:{color}; background:{bg};
                    border-radius:8px; padding:4px 10px; font-weight:600;
                    white-space:nowrap;">
                {icon} {d['day']}일차 · {info['sky']} · 강수 {info['max_pop']}%
            </span>'''
        )

    has_rainy = any(d["weather_info"]["is_rainy"] for d in days_with_weather)
    note = (
        '<span style="font-size:13px; color:#64748B; margin-left:4px;">'
        '비 예보 구간은 실내 관광지 위주로 재배치했어요.</span>'
        if has_rainy else ""
    )

    banner_html = f"""
    <div style="display:flex; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:18px; padding:2px 0;">
        <span style="font-size:12px; color:#94A3B8; font-weight:700; margin-right:2px;">실시간 날씨</span>
        {''.join(chips)}
        {note}
    </div>
    """
    st.markdown(banner_html, unsafe_allow_html=True)