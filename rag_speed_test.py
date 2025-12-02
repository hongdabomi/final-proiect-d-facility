# rag_speed_test.py
import time
from llm import llm_service, get_prompt, get_answer


def rag_full_pipeline_test(query: str):
    """
    실제 챗봇 파이프라인(리트리버 + LLM) 속도 테스트
    - llm_service.generate_answer() 안에서 하는 일을
      단계별로 쪼개서 시간 측정
    """

    print(f"\n=== 질의: {query} ===")

    # 0) LLM + 리트리버 초기화 (모델 로드 + 벡터DB 로드)
    t0 = time.perf_counter()
    llm_service._ensure_initialized()
    t1 = time.perf_counter()

    # 1) RAG 검색 + 프롬프트 구성
    series = {"query": query}
    t2 = time.perf_counter()
    series = get_prompt(
        series,
        retriever=llm_service.retriever,
        tokenizer=llm_service.tokenizer,
    )
    t3 = time.perf_counter()

    # 👇 RAG가 실제로 어떤 정보를 넘기는지 확인
    print("\n===== RAG에서 넘긴 <정보> 일부 =====")
    info_preview = series.get("prompt", "")[:600]
    print(info_preview)
    print("====================================\n")


    # 2) LLM 호출 + 후처리
    t4 = time.perf_counter()
    series = get_answer(series, llm_service.pipe)
    t5 = time.perf_counter()

    answer = series.get("Answer", "답변 생성 실패")

    print("\n===== 최종 답변 =====")
    print(answer)
    print("=====================\n")

    print(f" 초기화(모델+리트리버 준비): {t1 - t0:.2f}초")
    print(f"RAG 검색 + 프롬프트 구성 : {t3 - t2:.2f}초")
    print(f" LLM 생성 + 후처리       : {t5 - t4:.2f}초")
    print(f" 전체 파이프라인          : {t5 - t0:.2f}초")


if __name__ == "__main__":
    # 여기 쿼리는 자유롭게 바꿔도 돼!
    q = "6405에 컴퓨터 있어?"
    rag_full_pipeline_test(q)

    # 같은 세션에서 두 번째 질문도 테스트해보고 싶으면:
    # q2 = "1관 1502 강의실에 콘센트랑 시계 있는지 알려줘."
    # rag_full_pipeline_test(q2)
