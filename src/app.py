"""
app.py

프로토타입 채팅 + 지도 통합 화면 (streamlit)
Input: 사용자 채팅 메시지
Output: 화면 왼쪽 - 채팅 대화 + 검색된 관광지 리스트 / 화면 오른쪽 - 지도에 마커 표시
"""
import streamlit as st
import folium