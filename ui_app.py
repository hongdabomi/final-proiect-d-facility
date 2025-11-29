import streamlit as st
import requests
import json
import os
from PIL import Image, ImageDraw
import time

# ----------------- 공통 설정 -----------------
CHAT_API_URL = os.getenv("API_URL", "http://127.0.0.1:8000/chat")

# --- 사이드바 (안내 및 사용법) ---
with st.sidebar:
    st.header(" AI 캠퍼스 네비게이터 ")
    st.markdown("---")
    st.info("안녕하세요! 저는 **교내 강의실 및 시설 정보**를 신속하게 안내해 드리는 AI 가이드입니다. 복잡한 캠퍼스를 헤매지 마세요! ⏰")
    st.markdown("---")
    
    st.subheader("💡 사용 가이드")
    st.markdown("""
        * **길 찾기**: `6201호에서 7207호로 가는 길을 알려줘`
        * **시설 정보**: `7207에 컴퓨터, 콘센트, 시계가 있나요?`
    """)
    st.markdown("---")

    # 3. 캠퍼스 지도 섹션 (새로 추가된 부분)
# 지도 파일이 존재하는지 확인
# if os.path.exists(MAP_FILE_PATH):
    # try:
    #     # 1. 이미지 파일 로드
    #     map_image = Image.open(MAP_FILE_PATH)
        
    #     # 2. 지도 이미지 표시
    #     # use_column_width=True로 설정하여 사이드바 너비에 맞게 이미지를 조정합니다.
    #     st.sidebar.image(
    #         map_image, 
    #         caption="캠퍼스 지도 이미지", 
    #         use_column_width=True
    #     )

    #     # 3. 지도 보기 글귀 추가 (버튼 대신 간단한 설명 텍스트)
    #     # 이미지 아래에 추가하여 현재 표시된 것이 캠퍼스 지도임을 강조합니다.
    #     st.sidebar.markdown(
    #         """
    #         **현재 표시된 캠퍼스 지도 보기**
    #         """
    #     )

#     except Exception as e:
#         st.sidebar.error(f"지도 이미지 로드 오류: 파일 형식 또는 권한을 확인하세요. ({e})")
# else:
#     st.sidebar.warning(f"지도 파일을 찾을 수 없습니다: {MAP_FILE_PATH} 경로를 확인하세요.")

# 길찾기 비활성화
# ROUTE_API_URL = os.getenv("ROUTE_API_URL", "http://127.0.0.1:8000/route")
# MAP_PATH = os.getenv("MAP_PATH", "data/map.jpg")

REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "300"))

st.set_page_config(page_title="캠퍼스 통합 챗봇", layout="centered")
st.markdown("<h1 style='text-align: center;'>캠퍼스 통합 챗봇 (RAG 전용)</h1>", unsafe_allow_html=True)

caption_text = (
    " 시설/강의실/학교 정보 질문 → RAG(/chat) 사용\n"
    "  예시: <b>6405에 컴퓨터 있어?</b>, <b>월당관 시계 맞아?</b>"
)
st.markdown(f"<p style='text-align: center; font-size: 0.85em;'>{caption_text}</p>", unsafe_allow_html=True)
st.divider()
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
        progress_placeholder = st.empty()
        
        progress_placeholder.progress(0, text="🧭 최적의 경로를 검색 중...")  
        answer = ""
        try:
            payload = {"query": prompt}

            progress_placeholder.progress(30, text="🚀 서버와 통신 중...")

            response = requests.post(
                    CHAT_API_URL,
                    json=payload,
                    timeout=REQUEST_TIMEOUT,
                )
                
            progress_placeholder.progress(70, text="✅ 응답 수신 완료, 답변 생성 중...")
                
            if response.status_code == 200:
                payload = response.json()
                answer = payload.get("answer")
            if not answer or not answer.strip():
                        answer = "정보를 찾을 수 없습니다."
            else:
                    answer = f"오류: {response.status_code} - {response.text}"
                    progress_placeholder.progress(100, text="🎉 길 안내 완료!")
        except requests.exceptions.RequestException as e:
                answer = f"API 서버 연결 오류: {e} (API 주소: {CHAT_API_URL})"
        except ValueError:
                answer = "응답 처리 중 오류 발생 (JSON 파싱 실패)"
        except Exception as e:
                answer = f"예상치 못한 오류 발생: {e}"

        st.markdown(answer)
        progress_placeholder.progress(100, text="⚠️ 오류 발생!")
        
        time.sleep(0.5) 
        progress_placeholder.empty() 
        
    st.session_state.messages.append(
        {
            "role": "assistant",
            "content": answer,
            "type": "rag",
        }
    )
