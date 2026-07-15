"""
graph.py

retrieve와 generate를 LangGraph의 노드로 연결해서
질문 입력 -> 검색 -> 답변 생성을 하나의 파이프라인으로 설정한다

Input: 사용자 질문(자연어)
Output: 최종 답변 텍스트
"""

from typing import TypedDict
from langgraph.graph import StateGraph, END

from retrieve import retrieve_spots
from generate import generate_answer


# State 정의
class GraphState(TypedDict):
    query: str # 사용자 질문
    items: list[dict] # retrieve 노드가 채울 검색 결과
    answer: str # generate 노드가 채울 최종 답변


# 노드 1: 검색 노드
def retrieve_node(state: GraphState) -> GraphState:
    items = retrieve_spots(state["query"])
    return {"items": items} # state에 items 필드 채워서 반환

# 노드 2: 생성 노드
def generate_node(state: GraphState) -> GraphState:
    answer = generate_answer(state["query"], state["items"])
    return {"answer":answer}

# 그래프 구성: 노드 등록 -> 엣지 -> 시작점 지정 -> 컴파일
def build_graph():
    graph = StateGraph(GraphState) # 그래프 생성

    graph.add_node("retrieve", retrieve_node)  
    graph.add_node("generate", generate_node) 

    graph.set_entry_point("retrieve")           # 그래프 시작 지점을 "retrieve"로 지정
    graph.add_edge("retrieve", "generate")      # retrieve -> generate 연결
    graph.add_edge("generate", END)             # generate 실행 후 그래프 종료

    return graph.compile()  # 실행 가능한 형태로 컴파일해서 반환


# 테스트
if __name__ == "__main__":
    app = build_graph()
    
    test_query = "전망 좋은 곳 추천해줘"

    # invoke 사용(그래프 전체를 한 번 실행하고, 최종 결과 상태를 통째로 받음), 이후 stream 고려ㅕ
    result = app.invoke({"query": test_query})

    print(f"질문: {test_query}\n")
    print(f"답변:\n{result['answer']}")