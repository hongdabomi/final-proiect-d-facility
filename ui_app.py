import streamlit as st
from streamlit import stop

import requests
import os
import time
from PIL import Image
import path_drawer # 사용자 정의 길찾기 모듈
import io
import base64

# 실제로 존재하는 강의실 번호 모음
KNOWN_ROOMS = {
    "1501", "1502", "1503", "1504", "1505", "1508",
    "B1005",
    "3301","3302","3401","3402","3501","3502",
    "6109","6110","6201","6202","6206","6402","6403","6404","6405","6406",
    "7201","7202","7204","7205","7206","7207","7208","7301","7302","7303","7304","7305","7306","7307","7308","7309",
    "9101",
    "M201","M202","M203","M204","M205","M301","M401","M402","M403","M404","M406","M407",
}

# ----------------- 유틸리티 함수 (이미지 <-> Base64) -----------------

def image_to_base64(img: Image) -> str:
    """PIL Image 객체를 Base64 문자열로 변환합니다."""
    if img is None:
        return None
    buffer = io.BytesIO()
    try:
        # JPEG 포맷으로 저장 (투명도 없는 경우 안정적)
        img.save(buffer, format="JPEG")
    except Exception:
        # 실패 시 PNG 포맷으로 저장
        img.save(buffer, format="PNG") 
    return base64.b64encode(buffer.getvalue()).decode("utf-8")

def base64_to_image(b64_str: str) -> Image:
    """Base64 문자열을 PIL Image 객체로 복원합니다."""
    if b64_str is None:
        return None
    img_data = base64.b64decode(b64_str)
    return Image.open(io.BytesIO(img_data))

# ----------------- 페이지 설정 -----------------
st.set_page_config(
    page_title="Campus NaviBot",
    page_icon="🏫",
    layout="wide"
)

# ----------------- CSS (스타일링 유지) -----------------
# 주의: st.columns 사용 시 이 CSS는 채팅 정렬에 영향을 주지 않습니다.
# 배경 및 색상 테마만 유지됩니다.
st.markdown("""
    <style>
    /* ---------------------------------------------------- */
    /* 1. 전체 배경 및 애니메이션 설정 */
    /* ---------------------------------------------------- */
    .stApp {
        /* 네 가지 색상을 -45도 방향으로 섞은 그라데이션 배경을 설정 */
        background: linear-gradient(-45deg, #ee7752, #e73c7e, #23a6d5, #23d5ab);
        /* 그라데이션 영역을 화면보다 4배 크게 설정하여 부드러운 애니메이션 준비 */
        background-size: 400% 400%;
        /* 'gradient'라는 이름의 애니메이션을 15초 동안 부드럽게(ease) 무한 반복 */
        animation: gradient 15s ease infinite;
    }
    
    /* 애니메이션의 동작을 정의 */
    @keyframes gradient {
        /* 시작점: 배경 위치를 0% 50%로 설정 */
        0% { background-position: 0% 50%; }
        /* 중간점: 배경 위치를 100% 50%로 이동 */
        50% { background-position: 100% 50%; }
        /* 끝점: 배경 위치를 다시 0% 50%로 복귀 */
        100% { background-position: 0% 50%; }
    }

    /* ---------------------------------------------------- */
    /* 2. 메인 타이틀 (h1) 스타일링 */
    /* ---------------------------------------------------- */
    h1 {
        /* 글자색을 흰색으로 설정 */
        color: white;
        /* 검은색 그림자 (2px x 2px 오프셋, 4px 블러)를 추가하여 선명하게 만듦 */
        *text-shadow: 2px 2px 4px #000000;*
        /* 글꼴을 산세리프 계열로 지정 */
        font-family: 'Sans-serif';
        /* 텍스트를 중앙 정렬 */
        text-align: left;
        /* 제목 아래에 20px의 여백 추가 */
        padding-bottom: 20px;
        /* 흰색 반투명(0.5) 아래쪽 테두리(2px) 추가 */
        border-bottom: 2px solid rgba(255,255,255,0.5);
    }
    
    /* ---------------------------------------------------- */
    /* 3. 채팅 메시지 박스 스타일링 (st.info, st.success 등 st.alert 요소) */
    /* ---------------------------------------------------- */
    /* 이 코드는 st.info, st.success 등 Streamlit의 알림 위젯에 적용됨 (채팅 말풍선 역할) */
    .stAlert {
        background-color: white;
        /* 모서리를 둥글게(10px) 설정 */
        border-radius: 10px;
        /* 은은한 그림자 효과 추가 */
        /*box-shadow: 0 2px 4px rgba(0,0,0,0.1);*/
    }

    /* ---------------------------------------------------- */
    /* 4. 입력창 스타일링 */
    /* ---------------------------------------------------- */
    /* 채팅 입력창 전체를 감싸는 컨테이너 */
    .stChatInputContainer {
        /* 컨테이너 아래에 20px 여백 추가 */
        padding-bottom: 20px;
    }

    /* 채팅 입력 필드 자체를 targeting */
    [data-testid="stChatInput"] {
        /* 배경색을 반투명 흰색(0.9)으로 강제 설정 (!important) */
        background-color: rgba(255, 255, 255, 0.9) !important;
        /* 모서리를 둥글게(30px) 강제 설정 */
        border-radius: 30px !important;
        /* 파란색 테두리(2px) 강제 설정 */
        border: 2px solid #23a6d5 !important;
        /* 입력 텍스트 색상을 검은색으로 강제 설정 */
        color: black !important;
    }
    
    img {
    /* 이미지의 최대 너비를 500px로 제한합니다. (원하는 크기로 조절 가능) */
    max-width: 30% !important;
            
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

# ----------------- 세션 상태 초기화 및 초기화 버튼 -----------------
if "messages" not in st.session_state:
    st.session_state.messages = [] 

# ----------------- 사이드바 -----------------
with st.sidebar:
    st.header(" AI 캠퍼스 네비게이터 ")
    st.markdown("---")
    st.info("안녕하세요! 저는 **교내 강의실 및 시설 정보**를 신속하게 안내해 드리는 AI 가이드입니다.")
    st.markdown("---")
    st.subheader("💡 사용 가이드")
    st.markdown("""
        * **길 찾기**: `새천년관에서 미가엘관까지 가는 길 알려줘`
        * **시설 정보**: `7207에 컴퓨터, 콘센트, 시계가 있나요?`
    """)
    st.markdown("---")
    if os.path.exists(MAP_PATH):
    # use_container_width=True로 변경
        st.image(MAP_PATH, caption="캠퍼스 지도", use_container_width=True)
    


# ----------------- 이전 대화 출력 (st.columns로 강제 정렬) -----------------
for msg in st.session_state.messages:
    role = msg["role"]
    content = msg["content"]
    image_b64 = msg.get("image_b64")
    
    # 챗봇(assistant) 메시지: 왼쪽 정렬
    if role == "assistant":
        # [왼쪽 여백(0.5), 내용(8), 오른쪽 여백(1.5)] 비율로 배치
        cols = st.columns([0.5, 8, 1.5]) 
        with cols[1]:
            st.markdown("🤖 **Campus NaviBot**", unsafe_allow_html=True)
            # st.info는 메시지 박스 스타일을 제공
            st.info(content) 
            
            # 이미지 출력
            if image_b64:
                try:
                    img_obj = base64_to_image(image_b64) 
                    if img_obj:
                    # use_container_width=True로 변경
                        st.image(img_obj, caption="경로 안내", use_container_width=True)
                except:
                    st.warning("이미지 복원 실패")
            st.markdown("---", unsafe_allow_html=True) 

    # 사용자(user) 메시지: 오른쪽 정렬
    elif role == "user":
        # [왼쪽 여백(1.5), 내용(8), 오른쪽 여백(0.5)] 비율로 배치
        cols = st.columns([1.5, 8, 0.5])
        with cols[1]:
            # CSS를 덮어쓰는 대신 텍스트 자체를 오른쪽 정렬
            st.markdown("<p style='text-align: right;'>🧑‍💻 <b>나</b></p>", unsafe_allow_html=True)
            # st.success는 메시지 박스 스타일을 제공하며, 오른쪽 정렬은 Streamlit 기본값에 따름
            st.success(content)
            st.markdown("---", unsafe_allow_html=True)

def clean_answer(text: str) -> str:
    """
    LLM 답변에서 불필요한 뒷부분(데이터 나열 등)을 잘라낸다.
    - '존재하지 않습니다.'
    - '에 대한 정보가 없습니다.'
    같은 표현이 나오면, 그 문장까지만 남긴다.
    """
    if not text:
        return text

    # 자를 기준이 되는 표현들
    markers = [
        "존재하지 않습니다.",
        "에 대한 정보가 없습니다.",
    ]

    # 가장 먼저 등장하는 마커 기준으로 자르기
    cut_idx = None
    for m in markers:
        idx = text.find(m)
        if idx != -1:
            end_pos = idx + len(m)
            if cut_idx is None or end_pos < cut_idx:
                cut_idx = end_pos

    if cut_idx is not None:
        return text[:cut_idx]

    # 못 찾으면 원문 그대로
    return text


import re

def extract_room_code(text: str):
    text = text.strip()

    # 1) 영문자 + 숫자 (M307 같은 강의실)
    m = re.search(r'\b([A-Za-z]\d{3,4})\b', text)
    if m:
        return m.group(1)

    # 2) 숫자 강의실 (6602, 1501 등) — 조사 붙어도 OK
    m = re.search(r'(\d{3,4})(?=\D|$)', text)
    if m:
        return m.group(1)

    return None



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

prompt = st.chat_input("질문을 입력하세요...")

if prompt:
    # 1. 사용자 메시지 저장 및 출력 (오른쪽 정렬)
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    # st.columns를 사용하여 출력
    user_cols = st.columns([1.5, 8, 0.5])
    with user_cols[1]:
        st.markdown("<p style='text-align: right;'>🧑‍💻 <b>나</b></p>", unsafe_allow_html=True)
        st.success(prompt)
        st.markdown("---", unsafe_allow_html=True)

    # 2. start/end 파싱
    start_node, end_node = parse_route_from_text(prompt)

    # 챗봇 메시지 영역 (왼쪽 정렬)
    assistant_cols = st.columns([0.5, 8, 1.5])
    with assistant_cols[1]:
        
                # ================= [A] 길찾기 모드 =================
        if start_node and end_node:
            status = st.empty()

            # ✅ 0단계: 출발/도착에 들어간 강의실 코드가 실제로 존재하는지 먼저 확인
            invalid_rooms = []

            for name in (start_node, end_node):
                room_code = extract_room_code(name)
                # 강의실 코드가 뽑혔는데, KNOWN_ROOMS에 없다면 → 잘못된 강의실
                if room_code and room_code not in KNOWN_ROOMS:
                    invalid_rooms.append(room_code)

            if invalid_rooms:
                invalid_str = ", ".join(sorted(set(invalid_rooms)))
                status.empty()
                st.markdown("🤖 **Campus NaviBot**", unsafe_allow_html=True)
                st.info(f"{invalid_str}은/는 없는 강의실입니다. 올바른 강의실을 입력해주세요.")
                st.markdown("---", unsafe_allow_html=True)

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": f"{invalid_str}은/는 없는 강의실입니다. 올바른 강의실을 입력해주세요."
                })
                # 여기서는 굳이 st.stop() 안 써도 됨. 아래 try 블록은 실행되지 않음.
            
            else:
                # ✅ 여기서부터는 출발/도착이 '유효한 건물/강의실'일 때만 실행
                status.info(f"🏃‍♂️ **{start_node}** → **{end_node}** 경로 계산 중...")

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
                        result_img = path_drawer.draw_path_on_map(
                            MAP_PATH,
                            path_tuples,
                            save_path=None
                        )
                        
                        if result_img is None:
                            status.error("이미지 생성 실패")
                            msg = f"❌ '{start_node}'에서 '{end_node}'로 가는 길을 찾을 수 없습니다."
                            st.session_state.messages.append({
                                "role": "assistant",
                                "content": msg
                            })
                        else:
                            status.empty()
                            st.markdown("🤖 **Campus NaviBot**", unsafe_allow_html=True)
                            st.info(f"✅ 완료! **{start_node}**에서 **{end_node}**로 가는 최적 경로입니다.")
                            st.image(result_img, caption=f"{start_node} → {end_node}", use_container_width=True)

                            img_b64 = image_to_base64(result_img)
                            st.session_state.messages.append({
                                "role": "assistant",
                                "content": f"**{start_node}**에서 **{end_node}**로 가는 최적 경로입니다.",
                                "image_b64": img_b64
                            })
                    else:
                        msg = f"❌ '{start_node}'에서 '{end_node}'로 가는 길을 찾을 수 없습니다."
                        status.error(msg)
                        st.session_state.messages.append({
                            "role": "assistant",
                            "content": msg
                        })

                except Exception as e:
                    status.error(f"통신 또는 처리 오류: {e}")
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": f"통신 또는 처리 오류: {e}"
                    })

        # ================= [B] 일반 대화 (RAG) 모드 =================
            # 3) RAG 모드
        else:
            with st.chat_message("assistant"):
                progress = st.empty()
                progress.info("🤖 답변 생성 중...")

                # ✅ 0단계: 강의실 코드 먼저 뽑아서, 데이터에 없는 강의실이면 바로 차단
                room_code = extract_room_code(prompt)
                if room_code and room_code not in KNOWN_ROOMS:
                    progress.empty()
                    msg = f"{room_code} 강의실은 제공된 데이터에 존재하지 않습니다."

                    st.markdown("🤖 **Campus NaviBot**", unsafe_allow_html=True)
                    st.info(msg)
                    st.markdown("---", unsafe_allow_html=True)

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": msg
                    })
                    st.stop()   # ⬅️ 여기서 더 이상 /chat 호출 안 하고 종료

                try:
                    response = requests.post(
                        CHAT_API_URL,
                        json={"query": prompt},
                        timeout=REQUEST_TIMEOUT
                    )

                    if response.status_code == 200:
                        raw_answer = response.json().get(
                            "answer",
                            "죄송합니다. 답변을 생성하지 못했습니다."
                        )

                        # (옵션) clean_answer 적용
                        answer = clean_answer(raw_answer or "")

                        progress.empty()
                        st.markdown("🤖 **Campus NaviBot**", unsafe_allow_html=True)
                        st.info(answer)
                        st.markdown("---", unsafe_allow_html=True)

                        st.session_state.messages.append({
                            "role": "assistant",
                            "content": answer or raw_answer or ""
                        })
                    else:
                        progress.error(f"API 오류: {response.status_code}")
                        st.session_state.messages.append({
                            "role": "assistant",
                            "content": f"API 오류: {response.status_code}"
                        })

                except Exception as e:
                    progress.error(f"연결 오류: {e}")
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": f"연결 오류: {e}"
                    })
