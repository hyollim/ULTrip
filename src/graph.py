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


# State 정의
class GraphState(TypedDict):
    query: str            # 사용자 질문
    candidates: list[dict]  # retrieve 노드가 채울 관련도 순 후보 리스트
    itinerary: list[dict]   # plan 노드가 채울 일자별 일정
    answer: str            # generate 노드가 채울 최종 답변


# 검색 노드
def retrieve_node(state: GraphState) -> GraphState:
    candidates = retrieve_spots(state["query"])
    return {"candidates": candidates}

# 일자별 설정 노드
def plan_node(state: GraphState) -> GraphState:
    itinerary = plan_itinerary(state["candidates"])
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

    test_query = "2박 3일 여행 계획 추천해줘"

    # invoke 사용, 이후 stream 고려ㅕ
    result = app.invoke({"query": test_query})

    print(f"질문: {test_query}\n")
    print(f"답변:\n{result['answer']}")
