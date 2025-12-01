import streamlit as st
import requests
import json
import os
import time
from PIL import Image
import pathfinder 

# [핵심 수정] 이 설정은 무조건 import 바로 아래, 맨 처음에 와야 합니다!
st.set_page_config(page_title="캠퍼스 통합 챗봇", layout="centered")

# ----------------- 공통 설정 -----------------
CHAT_API_URL = os.getenv("CHAT_API_URL", "http://127.0.0.1:8000/chat")
ROUTE_API_URL = os.getenv("ROUTE_API_URL", "http://127.0.0.1:8000/route")

# 지도 파일 설정
MAP_PATH = os.path.join("data", "map.jpg")
OUTPUT_DIR = "output"
os.makedirs(OUTPUT_DIR, exist_ok=True) 

REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "300"))

# --- 사이드바 설정 (이게 set_page_config보다 아래에 있어야 함) ---
with st.sidebar:
    st.header("🏫 AI 캠퍼스 네비게이터")
    st.markdown("---")
    st.info("교내 강의실 및 시설 정보를 안내해 드립니다.")
    
    st.subheader("💡 사용 가이드")
    st.markdown("""
        * **길 찾기**: `1관에서 도서관 가는 길 알려줘`
        * **시설 정보**: `6405호에 컴퓨터 있어?`
    """)
    st.markdown("---")

    if os.path.exists(MAP_PATH):
        st.image(MAP_PATH, caption="캠퍼스 지도", use_column_width=True)

st.title("캠퍼스 통합 챗봇 🤖")

# ----------------- 세션 상태 초기화 -----------------
if "messages" not in st.session_state:
    st.session_state.messages = []

# ----------------- 이전 대화 출력 -----------------
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if "image" in msg:
            st.image(msg["image"], caption="경로 안내")

# ----------------- 🛠️ 길찾기 문장 파싱 함수 -----------------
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