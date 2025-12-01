import streamlit as st
import requests
import json
import os
from PIL import Image, ImageDraw
import time
# 추가!
import pathfinder 

st.set_page_config(
    page_title="Campus NaviBot",
    page_icon="🏫",
    layout="centered"
)

# 화려한 UI를 위한 CSS 주입
st.markdown("""
    <style>
    /* 1. 전체 배경: 움직이는 그라데이션 애니메이션 (Flashy!) */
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

    /* 2. 메인 타이틀 스타일링 */
    h1 {
        color: white;
        text-shadow: 2px 2px 4px #000000;
        font-family: 'Sans-serif';
        text-align: center;
        padding-bottom: 20px;
        border-bottom: 2px solid rgba(255,255,255,0.5);
    }

    /* 3. 채팅 메시지 컨테이너 스타일 (Glassmorphism 효과) */
    [data-testid="stChatMessage"] {
        background-color: rgba(255, 255, 255, 0.85); /* 반투명 흰색 */
        border-radius: 15px;
        padding: 15px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        margin-bottom: 10px;
        border: 1px solid rgba(255,255,255,0.5);
    }

    /* 사용자 메시지 아이콘 배경색 변경 */
    [data-testid="stChatMessage"] [data-testid="stChatMessageAvatarUser"] {
        background-color: #e73c7e !important;
    }

    /* 봇 메시지 아이콘 배경색 변경 */
    [data-testid="stChatMessage"] [data-testid="stChatMessageAvatarAssistant"] {
        background-color: #23a6d5 !important;
    }

    /* 4. 입력창 스타일링 */
    .stChatInputContainer {
        padding-bottom: 20px;
    }
    
    /* 입력창 내부 박스 */
    [data-testid="stChatInput"] {
        background-color: rgba(255, 255, 255, 0.9) !important;
        border-radius: 30px !important;
        border: 2px solid #23a6d5 !important;
        color: black !important;
    }
    
    /* 5. 알림 메시지 (Status) 스타일 강화 */
    .stAlert {
        background-color: rgba(255, 255, 255, 0.95);
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    </style>
    """, unsafe_allow_html=True)

# 헤더 추가 (제목)
st.markdown("<h1 style='text-align: center;'>🏫 Campus NaviBot</h1>", unsafe_allow_html=True)
st.caption("🎓 학교 건물 길찾기 & 강의실 정보 AI 도우미")
st.divider()

# ----------------- 공통 설정 -----------------
CHAT_API_URL = os.getenv("API_URL", "http://127.0.0.1:8000/chat")
#추가 !
ROUTE_API_URL = os.getenv("ROUTE_API_URL", "http://127.0.0.1:8000/route")

# 추가 ! 지도 파일 설정
MAP_PATH = os.path.join("data", "map.jpg")
OUTPUT_DIR = "output"
os.makedirs(OUTPUT_DIR, exist_ok=True) 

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

    # 추가!? # 3. 캠퍼스 지도 섹션 (새로 추가된 부분)?
    if os.path.exists(MAP_PATH):
        st.image(MAP_PATH, caption="캠퍼스 지도", use_column_width=True)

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
        #수정!
        st.markdown(msg["content"])
        if "image" in msg:
            st.image(msg["image"], caption="경로 안내")

# ----------------- 길찾기 문장 파싱 함수 (주석 해제 및 수정 !) -----------------

def parse_route_from_text(text: str):
    text = text.strip()
    start = None
    end = None

    if "에서" in text:
        try:
            parts = text.split("에서", 1)
            start = parts[0].strip()
            rest = parts[1]
            if "까지" in rest: end = rest.split("까지")[0].strip()
            elif "가는" in rest: end = rest.split("가는")[0].strip()
            elif "로" in rest: end = rest.split("로")[0].strip()
            else: end = rest.strip()
        except: pass
    elif "->" in text:
        try:
            parts = text.split("->")
            start = parts[0].strip()
            end = parts[1].strip()
        except: pass

    def clean_name(name):
        if not name: return None
        for w in ["으로", "길", "알려줘", "어떻게", "가나요", "경로"]:
            name = name.replace(w, "")
        return name.strip()

    return clean_name(start), clean_name(end)


# ----------------- 메인 챗봇 입력 -----------------
if prompt := st.chat_input("메시지를 입력하세요..."):
    # 사용자 메시지 저장 + 출력
    st.session_state.messages.append(
        {"role": "user", "content": prompt, "type": "user"}
    )
    with st.chat_message("user"):
        st.markdown(prompt)

    # 길찾기 판단 활성화 !
    start, end = parse_route_from_text(prompt)

    # 길찾기 코드 전체 비활성화
    
    # ----------------- 메인 챗봇 입력 -----------------
if prompt := st.chat_input("질문을 입력하세요..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    start_node, end_node = parse_route_from_text(prompt)

    # ================= [A] 길찾기 모드 =================
    if start_node and end_node:
        with st.chat_message("assistant"):
            status = st.empty()
            status.info(f"🏃‍♂️ **{start_node}**에서 **{end_node}**까지 경로를 계산합니다...")
            
            try:
                response = requests.post(
                    ROUTE_API_URL, 
                    json={"start": start_node, "end": end_node},
                    timeout=10
                )
                
                if response.status_code == 200:
                    data = response.json()
                    path_coords = data.get("path", [])
                    
                    if path_coords:
                        path_tuples = [tuple(p) for p in path_coords]
                        
                        # 파일 저장 없이 이미지 객체 반환
                        result_img = pathfinder.draw_path_on_map(MAP_PATH, path_tuples, save_path=None)
                        
                        if result_img:
                            status.success("✅ 경로 탐색 완료!")
                            st.image(result_img, caption=f"{start_node} → {end_node}")
                            
                            st.session_state.messages.append({
                                "role": "assistant", 
                                "content": f"**{start_node}**에서 **{end_node}**로 가는 최적 경로입니다.",
                                "image": result_img 
                            })
                        else:
                            status.error("❌ 지도 이미지를 생성할 수 없습니다.")
                    else:
                        msg = f"❌ '{start_node}'에서 '{end_node}'로 가는 길을 찾을 수 없습니다."
                        status.warning(msg)
                        st.session_state.messages.append({"role": "assistant", "content": msg})
                else:
                    status.error("서버 통신 오류")
            except Exception as e:
                status.error(f"오류 발생: {e}")

    # ================= [B] 일반 대화 (RAG) 모드 =================
    else:
        with st.chat_message("assistant"):
            progress = st.empty()
            progress.text("🤖 답변 생성 중...")
            
            try:
                response = requests.post(
                    CHAT_API_URL,
                    json={"query": prompt},
                    timeout=REQUEST_TIMEOUT,
                )
                
                if response.status_code == 200:
                    answer = response.json().get("answer", "죄송합니다. 답변을 생성하지 못했습니다.")
                    progress.empty()
                    st.markdown(answer)
                    st.session_state.messages.append({"role": "assistant", "content": answer})
                else:
                    progress.error(f"API 오류: {response.status_code}")
            except Exception as e:
                progress.error(f"연결 오류: {e}")