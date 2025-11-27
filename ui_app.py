import streamlit as st
import requests
import json
import os
from PIL import Image, ImageDraw

# ----------------- 공통 설정 -----------------
CHAT_API_URL = os.getenv("API_URL", "http://127.0.0.1:8000/chat")

# 길찾기 비활성화
# ROUTE_API_URL = os.getenv("ROUTE_API_URL", "http://127.0.0.1:8000/route")
# MAP_PATH = os.getenv("MAP_PATH", "data/map.jpg")

REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "300"))

st.set_page_config(page_title="캠퍼스 통합 챗봇", layout="centered")
st.title("캠퍼스 통합 챗봇 (RAG 전용)")

st.caption(
    "- 시설/강의실/학교 정보 질문 → RAG(/chat) 사용\n"
    "  예시: `6405에 컴퓨터 있어?`, `월당관 시계 맞아?`"
)

# ----------------- 세션 상태 초기화 -----------------
if "messages" not in st.session_state:
    st.session_state.messages = []  # [{role, content, type, ...}]

# ----------------- 이전 대화 출력 -----------------
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        # 길찾기 이미지 표시 부분 → 비활성화
        # if msg.get("type") == "route":
        #     st.markdown(msg["content"])
        #     if "image" in msg and msg["image"] is not None:
        #         st.image(msg["image"], caption=msg.get("caption", "경로 지도"))
        # else:
        st.markdown(msg["content"])

# ----------------- 길찾기 문장 파싱 함수 (전체 주석 처리) -----------------

# def parse_route_from_text(text: str):
#     text = text.strip()

#     start = None
#     end = None

#     # "에서 ~까지" 패턴
#     if "에서" in text and "까지" in text:
#         try:
#             before_eseo, after_eseo = text.split("에서", 1)
#             between, _ = after_eseo.split("까지", 1)
#             start = before_eseo.strip()
#             end = between.strip()
#         except ValueError:
#             pass

#     # "->" 또는 "→" 패턴
#     if (start is None or end is None) and ("->" in text or "→" in text):
#         arrow = "->" if "->" in text else "→"
#         try:
#             s, e = text.split(arrow, 1)
#             start = s.strip()
#             end = e.strip()
#         except ValueError:
#             pass

#     # "출발, 도착" 패턴
#     if (start is None or end is None) and ("," in text):
#         try:
#             s, e = text.split(",", 1)
#             start = s.strip()
#             end = e.strip()
#         except ValueError:
#             pass

#     # 길찾기 불용어 제거
#     def clean_name(name: str):
#         for token in ["가는 길 알려줘", "가는 법 알려줘", "길 알려줘", "어떻게 가나요",
#                       "어떻게 가", "가는 길", "까지", "에서"]:
#             name = name.replace(token, "")
#         return name.strip()

#     if start:
#         start = clean_name(start)
#     if end:
#         end = clean_name(end)

#     if not start or not end:
#         return None, None

#     return start, end


# ----------------- 메인 챗봇 입력 -----------------
if prompt := st.chat_input("메시지를 입력하세요..."):
    # 사용자 메시지 저장 + 출력
    st.session_state.messages.append(
        {"role": "user", "content": prompt, "type": "user"}
    )
    with st.chat_message("user"):
        st.markdown(prompt)

    # 길찾기 판단 비활성화
    # start, end = parse_route_from_text(prompt)

    # 길찾기 코드 전체 비활성화
    
    # if start and end:
    #     ... (전체 주석)
    

    # ---------- RAG(/chat) 응답 처리 ----------
    with st.chat_message("assistant"):
        with st.spinner("답변 생성 중입니다..."):
            try:
                payload = {"query": prompt}
                response = requests.post(
                    CHAT_API_URL,
                    json=payload,
                    timeout=REQUEST_TIMEOUT,
                )

                if response.status_code == 200:
                    payload = response.json()
                    answer = payload.get("answer")
                    if not answer or not answer.strip():
                        answer = "정보를 찾을 수 없습니다."
                else:
                    answer = f"오류: {response.status_code} - {response.text}"

            except requests.exceptions.RequestException as e:
                answer = f"API 서버 연결 오류: {e} (API 주소: {CHAT_API_URL})"
            except ValueError:
                answer = "응답 처리 중 오류 발생 (JSON 파싱 실패)"
            except Exception as e:
                answer = f"예상치 못한 오류 발생: {e}"

            st.markdown(answer)

    st.session_state.messages.append(
        {
            "role": "assistant",
            "content": answer,
            "type": "rag",
        }
    )
