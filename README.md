# 울릉트립 (ULTrip)

울릉도 여행 AI 챗봇. 질문을 받으면 RAG로 관광지, 음식점을 검색해 여행 코스를 추천한다.

## 실행

```
streamlit run app.py
```

## TODO

- [x] `retrieve.py`: 음식점도 함께 검색, 관련도 기준 정렬, 상위3개 고정 제거 (2026-07-27)
- [ ] `retrieve.py`: 질문을 쪼개서 여러 벡터로 나눠 검색하는 방식 검토
- [ ] 실제 사용 DB 연결 필요
- [ ] `02_geocode_spots.py`: "~일대" 등 애매한 주소에 대한 로직 필요 (TOUR001 좌표 수동 입력)
- [x] 여행 일자별 계획 도입 (2026-07-27)
- [x] 질문에서 여행 일수 자동 파싱 (2026-07-27)
- [x] 하루 배분을 LLM이 아닌 코드 로직으로 처리 — 시간예산 + 날짜별 균등 분배 (2026-07-27)
- [ ] `itinerary.py`: 분배 방식 고려 (현재 거리/동선 반영. 프롬프트 튜닝 방식x) + 이동 평균속도(AVG_SPEED_KMH=30) 적절한지 논의 필요
- [ ] `itinerary.py`: 점심/저녁 배정 로직 고도화 - 현재 첫 관광지 기준 최근접
- [ ] 직선거리를 실제 도로 거리, 시간으로 교체
- [ ] 차량 접근 불가 관광지 대응
- [ ] `requirements.txt` 작성
- [ ] 여행 코스 추천 데이터 크롤링 가능한지
- [ ] `app.py`: 음식점 카테고리(중식, 양식 등) 데이터 추가되면 `display_category()`에 반영
- [ ] `03_build_vectorstore.py`: 임베딩 배치 처리 검토, Chroma upsert 시 변경 없는 항목은 건너뛰는 로직 추가
- [ ] 질문 전 사용자 의도 추론 고려 — 데이터가 늘어난 뒤 검토
- [ ] LangGraph 파이프라인 세분화 (day 분배 노드, 거리 재정렬 노드 등)
- [ ] restaurants 빈 필드 보강 — food_category, meal_time, solo_dining_available, price_range, website, media, naver_review_keywords