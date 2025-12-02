import streamlit as st
import requests
import os
import time
from PIL import Image, ImageDraw
import path_drawer

# ----------------- 페이지 설정 -----------------
st.set_page_config(
    page_title="Campus NaviBot",
    page_icon="🏫",
    layout="centered"
)

# ----------------- CSS -----------------
st.markdown("""
    <style>
    .stApp {
        background: linear-gradient(-45deg, #ee7752, #e73c7e, #23a6d5, #23d5ab);
        background-size: 400% 400%;
        animation: gradient 15s ease infinite;
    }
    
    @keyframes gradient {
        0% { background-position: 0% 50%; }
        50% { background-position: 100% 50%; }
        100% { background-position: 0% 50%; }
    }

    h1 {
        color: white;
        text-shadow: 2px 2px 4px #000000;
        font-family: 'Sans-serif';
        text-align: center;
        padding-bottom: 20px;
        border-bottom: 2px solid rgba(255,255,255,0.5);
    }

    [data-testid="stChatMessage"] {
        background-color: rgba(255, 255, 255, 0.85);
        border-radius: 15px;
        padding: 15px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        margin-bottom: 10px;
        border: 1px solid rgba(255,255,255,0.5);
    }

    [data-testid="stChatMessage"] [data-testid="stChatMessageAvatarUser"] {
        background-color: #e73c7e !important;
    }

    [data-testid="stChatMessage"] [data-testid="stChatMessageAvatarAssistant"] {
        background-color: #23a6d5 !important;
    }

    .stChatInputContainer {
        padding-bottom: 20px;
    }

    [data-testid="stChatInput"] {
        background-color: rgba(255, 255, 255, 0.9) !important;
        border-radius: 30px !important;
        border: 2px solid #23a6d5 !important;
        color: black !important;
    }

    .stAlert {
        background-color: rgba(255, 255, 255, 0.95);
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    </style>
""", unsafe_allow_html=True)

# ----------------- 헤더 -----------------
st.markdown("<h1>🏫 Campus NaviBot</h1>", unsafe_allow_html=True)
st.caption("🎓 학교 건물 길찾기 & 강의실 정보 AI 도우미 (RAG + 길찾기 통합)")
st.markdown(
    "<p style='text-align: center; font-size: 0.85em;'>"
    "시설/강의실/학교 정보 질문은 RAG(/chat),<br>"
    "건물 간 이동은 길찾기(/route)를 사용합니다.<br>"
    "예시: <b>6405에 컴퓨터 있어?</b>, <b>새천년관에서 미가엘관까지 가는 길 알려줘</b>"
    "</p>",
    unsafe_allow_html=True
)
st.divider()

# ----------------- 설정 값 -----------------
CHAT_API_URL = os.getenv("API_URL", "http://127.0.0.1:8000/chat")
ROUTE_API_URL = os.getenv("ROUTE_API_URL", "http://127.0.0.1:8000/route")

MAP_PATH = os.path.join("data", "map.jpg")
OUTPUT_DIR = "output"
os.makedirs(OUTPUT_DIR, exist_ok=True)

REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "300"))

# ----------------- 사이드바 -----------------
with st.sidebar:
    st.header(" AI 캠퍼스 네비게이터 ")
    st.markdown("---")
    st.info("안녕하세요! 저는 **교내 강의실 및 시설 정보**를 신속하게 안내해 드리는 AI 가이드입니다. 복잡한 캠퍼스를 헤매지 마세요! ⏰")
    st.markdown("---")

    st.subheader("💡 사용 가이드")
    st.markdown("""
        * **길 찾기**: `새천년관에서 미가엘관까지 가는 길 알려줘`
        * **시설 정보**: `7207에 컴퓨터, 콘센트, 시계가 있나요?`
    """)
    st.markdown("---")

    if os.path.exists(MAP_PATH):
        st.image(MAP_PATH, caption="캠퍼스 지도", use_container_width=True)

# ----------------- 세션 상태 -----------------
if "messages" not in st.session_state:
    st.session_state.messages = []   # [{role, content, image_path?}]

# ----------------- 이전 대화 출력 -----------------
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if "image" in msg:   # ← 여기!
            st.image(msg["image"], caption="경로 안내")


# ----------------- 길찾기 파서 -----------------
def parse_route_from_text(text: str):
    text = text.strip()
    start = None
    end = None

    if "에서" in text:
        try:
            parts = text.split("에서", 1)
            start = parts[0].strip()
            rest = parts[1]
            if "까지" in rest:
                end = rest.split("까지")[0].strip()
            elif "가는" in rest:
                end = rest.split("가는")[0].strip()
            elif "로" in rest:
                end = rest.split("로")[0].strip()
            else:
                end = rest.strip()
        except:
            pass
    elif "->" in text:
        try:
            parts = text.split("->")
            start = parts[0].strip()
            end = parts[1].strip()
        except:
            pass

    def clean_name(name):
        if not name:
            return None
        for w in ["으로", "길", "알려줘", "어떻게", "가나요", "경로"]:
            name = name.replace(w, "")
        return name.strip()

    return clean_name(start), clean_name(end)

prompt = st.chat_input("질문을 입력하세요...")

if prompt:

    # 사용자 메시지 저장 + 출력
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # 1) start/end 파싱
    start_node, end_node = parse_route_from_text(prompt)

                # 2) 길찾기 모드
    if start_node and end_node:
        with st.chat_message("assistant"):
            status = st.empty()
            status.info(f"{start_node} → {end_node} 경로 계산 중...")

            try:
                response = requests.post(
                    ROUTE_API_URL,
                    json={"start": start_node, "end": end_node},
                    timeout=10
                )
                data = response.json()
                path_coords = data.get("path", [])

                if path_coords:
                    path_tuples = [tuple(p) for p in path_coords]

                    # 1️⃣ 디버그에서 했던 그대로: 메모리상의 이미지 객체 먼저 만들기
                    result_img = path_drawer.draw_path_on_map(
                        MAP_PATH,
                        path_tuples,
                        save_path=None    # 여기서는 파일 저장 X
                    )

                    if result_img is None:
                        status.error("이미지 생성 실패 (draw_path_on_map이 None 반환)")
                    else:
                        # 2️⃣ 채팅 버블 안에 바로 보여줌
                        status.success("완료!")
                        st.image(result_img, caption=f"{start_node} → {end_node}")

                        # 3️⃣ 세션에는 이미지 객체 그대로 저장
                        st.session_state.messages.append({
                            "role": "assistant",
                            "content": f"{start_node} → {end_node} 경로입니다.",
                            "image": result_img
                        })
                else:
                    status.error("경로 없음")

            except Exception as e:
                status.error(str(e))
        # 3) RAG 모드 (길찾기가 아닐 때)
    else:
        with st.chat_message("assistant"):
            progress = st.empty()
            progress.text("답변 생성 중...")

            try:
                response = requests.post(
                    CHAT_API_URL,
                    json={"query": prompt},
                    timeout=REQUEST_TIMEOUT
                )

                if response.status_code == 200:
                    answer = response.json().get(
                        "answer",
                        "죄송합니다. 답변을 생성하지 못했습니다."
                    )
                    progress.empty()
                    st.markdown(answer)

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer
                    })
                else:
                    progress.error(f"API 오류: {response.status_code}")

            except Exception as e:
                progress.error(f"연결 오류: {e}")

