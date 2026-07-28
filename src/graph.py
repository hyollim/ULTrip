"""
graph.py

retrieve -> plan -> generate를 LangGraph의 노드로 연결해서
질문 입력 -> 검색 -> 날짜별 배분 -> 답변 생성을 하나의 파이프라인으로 설정

Input: 사용자 질문(자연어)
Output: 일자별 일정 + 최종 답변 텍스트
"""

from typing import TypedDict
from langgraph.graph import StateGraph, END

from retrieve import retrieve_spots
from itinerary import plan_itinerary
from generate import generate_answer
from parse_trip_days import parse_trip_days

# State 정의
class GraphState(TypedDict):
    query: str  # 사용자 질문
    trip_days: int  # 여행 일수 - retrieve 노드
    candidates: list[dict]  # 관련도 순 후보 리스트 - retrieve 노드
    itinerary: list[dict]   # 일자별 일정 - plan 노드
    answer: str # 최종 답변 텍스트 - generate 노드


# 검색 노드
def retrieve_node(state: GraphState) -> GraphState:
    candidates = retrieve_spots(state["query"])
    trip_days = parse_trip_days(state["query"])
    return {"candidates": candidates, "trip_days": trip_days}

# 일자별 설정 노드
def plan_node(state: GraphState) -> GraphState:
    itinerary = plan_itinerary(state["candidates"], trip_days=state["trip_days"])
    return {"itinerary": itinerary}

# 생성 노드
def generate_node(state: GraphState) -> GraphState:
    answer = generate_answer(state["query"], state["itinerary"])
    return {"answer": answer}

# 그래프 구성: 노드 등록 -> 엣지 -> 시작점 지정 -> 컴파일
def build_graph():
    graph = StateGraph(GraphState)

    graph.add_node("retrieve", retrieve_node)
    graph.add_node("plan", plan_node)
    graph.add_node("generate", generate_node)

    graph.set_entry_point("retrieve") 
    graph.add_edge("retrieve", "plan") 
    graph.add_edge("plan", "generate") 
    graph.add_edge("generate", END)

    return graph.compile() 


# 테스트
if __name__ == "__main__":
    app = build_graph()
 

    test_queries = [
        "2박3일로 전망 좋은 곳 위주로 여행 계획해줘",
        "관광지 추천해줘",
    ]
 
    for test_query in test_queries:
        result = app.invoke({"query": test_query})
        print(f"질문: {test_query}")
        print(f"파싱된 여행 일수: {result['trip_days']}")
        print(f"실제 배분된 일수: {len(result['itinerary'])}일")
        print(f"답변:\n{result['answer']}\n")
        print("-" * 50)
