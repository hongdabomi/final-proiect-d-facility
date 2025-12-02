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

FALLBACK_MSG = (
    "주어진 질문에 대한 답변은 없습니다. "
    "질문에 명확한 내용이 없거나, 답변이 필요한 정보가 부족합니다. "
    "질문을 다시 확인해 주세요."
)

def is_facility_query(text: str) -> bool:
    """강의실/시설 관련 질문인지 대충 판단하는 함수"""
    text = text.strip()

    # 1) 강의실 코드가 포함되어 있으면 → 시설 질문일 가능성 높음
    if extract_room_code(text):
        return True

    # 2) 키워드 기반 간단 체크
    keywords = [
        "강의실", "교실", "시설", "컴퓨터", "콘센트",
        "시계", "빔프로젝터", "프로젝터", "의자", "책상",
        "칠판", "화이트보드", "전원", "멀티탭"
    ]
    return any(k in text for k in keywords)


# ----------------- 유틸리티 함수 (이미지 <-> Base64) -----------------

def image_to_base64(img: Image.Image) -> str | None:
    """PIL Image → Base64 문자열"""
    if img is None:
        return None
    buffer = io.BytesIO()
    try:
        img.save(buffer, format="JPEG")
    except Exception:
        img.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode("utf-8")


def base64_to_image(b64_str: str) -> Image.Image | None:
    """Base64 문자열 → PIL Image"""
    if not b64_str:
        return None
    try:
        img_data = base64.b64decode(b64_str)
        return Image.open(io.BytesIO(img_data))
    except Exception:
        return None

# ----------------- 페이지 설정 -----------------
st.set_page_config(
    page_title="Campus NaviBot",
    page_icon="🏫",
    layout="wide"
)

# ----------------- CSS (스타일링 유지) -----------------
# 주의: st.columns 사용 시 이 CSS는 채팅 정렬에 영향을 주지 않습니다.
# 배경 및 색상 테마만 유지됩니다.

WATERMARK_PATH = os.path.abspath("image/backimage_wide.png")
wm_b64 = ""
if os.path.exists(WATERMARK_PATH):
    with open(WATERMARK_PATH, "rb") as f:
        wm_b64 = base64.b64encode(f.read()).decode("utf-8")

raw_css = """
    <style>
    /* ---------------------------------------------------- */
    /* 1. 전체 배경 및 애니메이션 설정 */
    /* ---------------------------------------------------- */
    
    /* 전체 앱 배경에 워터마크 넣기 */
    .stApp {
        background-image: url("data:image/png;base64,WM_REPLACE_HERE");
        background-repeat: no-repeat;
        background-position: center center; /* 화면 정중앙 */
        background-size: cover; /* 워터마크 크기: 조절 가능 */
    }

    .main .block-container {
        background-color: transparent;
    }
    /* ---------------------------------------------------- */
    /* 2. 메인 타이틀 (h1) 스타일링 */
    /* ---------------------------------------------------- */
    h1 {
        /* 글자색을 흰색으로 설정 */
        color: white;
        /* 검은색 그림자 (2px x 2px 오프셋, 4px 블러)를 추가하여 선명하게 만듦 */
        /* text-shadow: 2px 2px 4px #000000; */
        /* 글꼴을 산세리프 계열로 지정 */
        font-family: 'Sans-serif';
        /* 텍스트를 중앙 정렬 */
        text-align: left;
        /* 제목 아래에 20px의 여백 추가 */
        padding-bottom: 20px;
        /* 흰색 반투명(0.5) 아래쪽 테두리(2px) 추가 */
        border-bottom: 2px solid rgba(255,255,255,0.5);
    }

    /* === 새로운 채팅 말풍선 스타일 === */

    /* 챗봇 말풍선 */
    .assistant-bubble {
        background-color: #ffffff;
        color: black;
        padding: 12px 16px;
        border-radius: 14px;
        max-width: 70%;
        display: inline-block;
        word-wrap: break-word;
        margin-top: 6px;
        margin-bottom: 6px;
        border: 1px solid rgba(255,255,255,0.3);
    }

    /* 사용자 말풍선 */
    .user-bubble {
        background-color: #1976d2;
        color: white;
        padding: 12px 16px;
        border-radius: 14px;
        max-width: 70%;
        display: inline-block;
        word-wrap: break-word;
        margin-top: 6px;
        margin-bottom: 6px;
        float: right;       /* 오른쪽 정렬 */
        clear: both;        /* 다음 말풍선이 겹치지 않도록 */
    }
    
    /* ---------------------------------------------------- */
    /* 3. 채팅 메시지 박스 스타일링 (st.info, st.success 등 st.alert 요소) */
    /* ---------------------------------------------------- */
    /* 이 코드는 st.info, st.success 등 Streamlit의 알림 위젯에 적용됨 (채팅 말풍선 역할) */
    /*.stAlert {
        background-color: white;
        /* 모서리를 둥글게(10px) 설정 */
        border-radius: 10px;
        /* 은은한 그림자 효과 추가 */
        /*box-shadow: 0 2px 4px rgba(0,0,0,0.1);*/
    }*/

    /* ---------------------------------------------------- */
    /* 4. 입력창 스타일링 */
    /* ====== 입력창 너비 줄이기 + 가운데 정렬 ====== */
    [data-testid="stChatInput"] {
        width: 20% !important;   /* ← 여기서 너비 조절 (예: 60%) */
        margin-left: auto !important;
        margin-right: auto !important;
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
    
    [data-testid="stSidebar"] img {
    max-width: 80% !important; 
    display: block;
    margin-left: auto;
    margin-right: auto; /* 80% 정도면 적당 */
    }
    
    </style>
"""

st.markdown(
        raw_css.replace("WM_REPLACE_HERE", wm_b64),
        unsafe_allow_html=True
    )

    # ----------------- 헤더 -----------------
st.markdown("<h1>🏫SKHU Campus NaviBot</h1>", unsafe_allow_html=True)
    #st.caption("0")
    #st.markdown(
        #"<p style='text-align: center; font-size: 0.85em;'>",
        #unsafe_allow_html=True
    #)
    #st.divider()

# ----------------- 설정 값 -----------------
CHAT_API_URL = os.getenv("API_URL", "http://127.0.0.1:8000/chat")
ROUTE_API_URL = os.getenv("ROUTE_API_URL", "http://127.0.0.1:8000/route")
MAP_PATH = os.path.join("data", "map.jpg")
map2_path = os.path.join("data","map2.jpg")
OUTPUT_DIR = "output"
os.makedirs(OUTPUT_DIR, exist_ok=True)
REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "300"))

# ----------------- 세션 상태 초기화 및 초기화 버튼 -----------------
if "messages" not in st.session_state:
    st.session_state.messages = [] 

# ----------------- 사이드바 -----------------
with st.sidebar:
    st.markdown("""
    <h1 style="font-size: 28px; font-weight: 700; margin-bottom: 80px; text-align: left;">
       SKHU AI Campus NaviBot
    </h1>
    """, unsafe_allow_html=True)
    #st.markdown("---")
    st.info("안녕하세요! 저는 **강의실 길 찾기** 를제공하고 **강의실 내부 시설**을 신속하게 안내해 드리는 SKHU AI Campus NaviBot입니다! ")
    #st.markdown("---")

    st.markdown("""
    <h2 style="
        font-size: 25px; 
        font-weight: bold;  
        margin-top: 30px;      /* ← 여백 추가 */
    ">
        💡 사용 가이드
    </h2>

    <div style="font-size: 18px; margin-top: 5px;">
        <ul>
            <li><b>길 찾기</b>: <code>새천년관에서 미가엘관까지 가는 길 알려줘</code></li>
            <li><b>시설 정보</b>: <code>7207에 컴퓨터, 콘센트, 시계가 있나요?</code></li>
        </ul>
    </div>
    """, unsafe_allow_html=True)


    st.markdown("---")
    if os.path.exists(map2_path):
        st.markdown("<div style='text-align: center;'>", unsafe_allow_html=True)
        st.image(map2_path, caption="길찾기 지도", width=220)
        st.markdown("</div>", unsafe_allow_html=True)
    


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
            st.markdown("**Campus NaviBot**", unsafe_allow_html=True)
            # st.info는 메시지 박스 스타일을 제공
            st.markdown(f"<div class='assistant-bubble'>{content}</div>", unsafe_allow_html=True) 
            
            if image_b64:
                img_obj = base64_to_image(image_b64)
                if img_obj:
                    st.image(img_obj, caption="경로 안내", width=500)

    

    # 사용자(user) 메시지: 오른쪽 정렬
    elif role == "user":
        # [왼쪽 여백(1.5), 내용(8), 오른쪽 여백(0.5)] 비율로 배치
        cols = st.columns([1.5, 8, 0.5])
        with cols[1]:
            # CSS를 덮어쓰는 대신 텍스트 자체를 오른쪽 정렬
            st.markdown("<p style='text-align: right;'>🧑‍💻</p>", unsafe_allow_html=True)
            # st.success는 메시지 박스 스타일을 제공하며, 오른쪽 정렬은 Streamlit 기본값에 따름
            st.markdown(f"<div class='user-bubble'>{content}</div>", unsafe_allow_html=True)
            #st.markdown("---", unsafe_allow_html=True)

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
        st.markdown("<p style='text-align: right;'>🧑‍💻</p>", unsafe_allow_html=True)
        st.markdown(
            f"<div class='user-bubble'>{prompt}</div>",
            unsafe_allow_html=True
        )
        #st.markdown("---", unsafe_allow_html=True)

    # 2. start/end 파싱
    start_node, end_node = parse_route_from_text(prompt)

    def is_route_query(text: str) -> bool:
        text = text.strip()
        # "새천년관에서 미가엘관까지 가는 길 알려줘" 같은 문장만 허용
        return ("에서" in text) and (
            "까지" in text or "가는 길" in text or "가는길" in text or "가야" in text
        )

    route_mode = start_node and end_node and is_route_query(prompt)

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
                st.markdown("**Campus NaviBot**", unsafe_allow_html=True)
                st.markdown(
                    f"<div class='assistant-bubble'>{invalid_str}은/는 없는 강의실입니다. 올바른 강의실을 입력해주세요.</div>",
                    unsafe_allow_html=True,
                )

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": f"{invalid_str}은/는 없는 강의실입니다. 올바른 강의실을 입력해주세요."
                })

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
                            st.markdown("**Campus NaviBot**", unsafe_allow_html=True)
                            st.markdown(
                                f"""
                                <div class='assistant-bubble'>
                                    <b>{start_node}</b>에서 <b>{end_node}</b>로 가는 최적 경로입니다.
                                </div>
                                """,
                                unsafe_allow_html=True
                            )

                            # 🔹 result_img를 PIL.Image로 보정
                            pil_img = result_img
                            if not isinstance(result_img, Image.Image):
                                pil_img = Image.fromarray(result_img)

                            # 화면에도 한번 보여주고
                            st.image(pil_img, caption=f"{start_node} → {end_node}", width=500)

                            # 세션에는 base64만 저장 (✋ 여기서 딱 한 번만 append!!)
                            img_b64 = image_to_base64(pil_img)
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
        else:
            # 0) 먼저 이 질문이 우리 서비스 주제(강의실/시설)랑 관련 있는지 확인
            if not is_facility_query(prompt):
                st.markdown("**Campus NaviBot**", unsafe_allow_html=True)
                st.markdown(
                    f"<div class='assistant-bubble'>{FALLBACK_MSG}</div>",
                    unsafe_allow_html=True,
                )

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": FALLBACK_MSG,
                })
                st.stop()   # ⬅️ 여기서 이 턴 종료 (API 안 감)

            # 🔽 여기부터는 "시설/강의실 관련"이라고 판정된 질문만 들어옴
            # ⚠️ st.chat_message("assistant") 없애고, 그냥 columns 안에서 처리
            progress = st.empty()
            progress.info("🤖 답변 생성 중...")

            # ✅ 0단계: 강의실 코드 먼저 뽑아서, 데이터에 없는 강의실이면 바로 차단
            room_code = extract_room_code(prompt)
            if room_code and room_code not in KNOWN_ROOMS:
                progress.empty()
                msg = f"{room_code} 강의실은 제공된 데이터에 존재하지 않습니다."

                st.markdown("**Campus NaviBot**", unsafe_allow_html=True)
                st.markdown(
                    f"<div class='assistant-bubble'>{msg}</div>",
                    unsafe_allow_html=True,
                )

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": msg
                })
                st.stop()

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

                    answer = clean_answer(raw_answer or "")

                    progress.empty()
                    st.markdown("**Campus NaviBot**", unsafe_allow_html=True)
                    st.markdown(
                        f"<div class='assistant-bubble'>{answer}</div>",
                        unsafe_allow_html=True,
                    )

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

