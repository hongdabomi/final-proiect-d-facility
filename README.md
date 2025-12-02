# final-proiect-d-facility
# 🏫 SKHU 강의실 길찾기 & 시설 안내 챗봇 (SKHU Wayfinder)


> **성공회대학교** 2025-2학기 오픈소스SW개발 Team Project  
> **개발 기간:** 2025.11 ~ 2025.12


## 📑 목차
- [개요](#개요)
- [기획 의도 및 배경](#기획-의도-및-배경)
- [주요 기능](#주요-기능)
- [시스템 아키텍처](#시스템-아키텍처)
- [시연 영상 및 스크린샷](#시연-영상-및-스크린샷)
- [서비스 이용 가이드](#서비스-이용-가이드)
- [팀원 소개 및 기여도](#팀원-소개-및-기여도)

---

# 개요
- **프로젝트 이름:** SKHU Campus NaviBot
- **주제:** 성공회대학교 강의실 길 찾기를 제공하고 강의실 내부 시설 정보를 알려주는 챗봇 서비스
- **개발 환경 및 언어:**
  
  ![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
  ![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=Streamlit&logoColor=white)
  ![Visual Studio Code](https://img.shields.io/badge/Visual%20Studio%20Code-007ACC?style=for-the-badge&logo=Visual%20Studio%20Code&logoColor=white)
  ![Git](https://img.shields.io/badge/Git-F05032?style=for-the-badge&logo=git&logoColor=white)
  ![GitHub](https://img.shields.io/badge/GitHub-181717?style=for-the-badge&logo=github&logoColor=white)

- **배포 URL:** [http://192.168.63.18:8501](http://192.168.63.18:8501) (교내망 접속 필요)

---

# 기획 의도 및 배경

### 📘 문제점 (Problem)
성공회대학교는 캠퍼스 구조가 복잡하여 신입생이나 외부인이 강의실을 찾기 어렵다는 문제가 지속적으로 제기되었습니다. 또한, 강의실 내부 정보에 대한 접근성이 낮아 다음과 같은 불편함이 있었습니다.
1. **복잡한 구조:** 건물 간 연결 통로와 강의실 위치 파악의 어려움
2. **정보의 부재:** 각 강의실의 **컴퓨터 유무, 콘센트 위치, 수용 인원, 시계** 등 세부 시설 정보를 학생들이 미리 알 수 있는 방법이 전무함

### 💡 해결방법 (Solution)
사용자가 위치한 건물부터 목적지까지의 최적 경로를 안내하고, 도착할 강의실의 상세 시설 정보를 제공하는 **통합 안내 챗봇**을 개발했습니다.

### 🚀 기대 효과
- **길찾기 불편 해소:** 낯선 강의실도 챗봇을 통해 쉽게 찾아갈 수 있습니다.
- **편의성 증대:** 시설 정보 부족으로 인한 헛걸음을 방지합니다.
- **효율적 공간 활용:** 수업 및 학습 목적에 맞는 최적의 공간을 선택할 수 있도록 지원합니다.

---

# 주요 기능

| 기능 | 설명 |
| :--- | :--- |
| **📍 길찾기 안내** | 사용자의 현재 위치와 목적지를 입력받아 텍스트 및 이미지로 경로를 안내합니다. |
| **🖥️ 시설 정보 조회** | 강의실 호수를 입력하면 내부 시설(PC, 콘센트, 인원 등) 정보를 제공합니다. |
| **💬 대화형 인터페이스** | 자연어 처리를 통해 실제 사람에게 묻는 듯한 챗봇 경험을 제공합니다. |

---

# 시스템 아키텍처

<img src="image/architecture.png" width="600px">
- **Frontend:** Streamlit을 활용한 직관적인 웹 인터페이스 구성
- **Backend:** Python 기반의 데이터 처리 및 경로 탐색 알고리즘
- **Data:** 강의실 위치, 시설 정보 등을 구조화된 데이터(pdf)로 관리

--- 
# 오픈소스 및 기술 스택 통합

### FastAPI (api_server.py)
- `/chat`: **LLM + RAG 기반** 시설 안내 응답 생성
-` /route`: **Dijkstra 기반** 최단 경로 탐색 API 제공
- **lifespan 이벤트**로** LLM·벡터스토어** 선로드 ->지연 최소화

### Streamlit (ui_app.py)
- `CHAT_API_URL` / `ROUTE_API_URL` 로 FastAPI에 REST 호출
- `path_drawer.py`에서 생성한 경로 이미지를 Base64로 받아 즉시 렌더링
- 사용자/챗봇 메시지가 구분된 **대화형 인터페이스** 제공

### LangChain + ChromaDB + HuggingFace
- PDF 로딩·청킹·벡터화
- dense/BM25 앙상블
- HF 임베딩/LLM 파이프라인.

### Docker 
- GPU 런타임 컨테이너
- `start.sh`로 FastAPI+Streamlit 동시 기동.

### GitHub Actions
- self-hosted runner 기반 자동 빌드/재기동
(`.github/workflows/deploy.yml`).


# 시스템 아키텍처 & 데이터 흐름
- Streamlit UI (`ui_app.py`) : 입력 분기(길찾기/시설 QnA), 지도 렌더링, 챗 히스토리 관리.
- FastAPI (`api_server.py`) : `/chat`(RAG 기반 질의응답), `/route`(다익스트라 최단경로).
- RAG 파이프라인(`ingest.py`) : PDF 벡터화 → Chroma(`output/vectordb`) persist → 서비스 기동 시 `llm.py`가 벡터스토어+PDF를 로드해 dense+BM25 앙상블 리트리버 구성.
- 모델 스택: 임베딩 `Snowflake/snowflake-arctic-embed-l-v2.0`, LLM `Qwen/Qwen3-4B`(CPU fp32/GPU fp16, 4bit 옵션 지원), 캐시 `model_cache/`.
- 경로 탐색: `route_core.py`가 `data/nodes.json`을 WALKABLE 노드 그래프로 구성 후 다익스트라로 최단 경로 좌표 리스트 반환, `path_drawer.py`가 `data/map.jpg` 위에 경로 시각화.
- 데이터 : `data/classroom_data.pdf`(시설 정보), `data/nodes.json`(그래프), `data/map.jpg`/`map2.jpg`(지도), 결과물은 `output/` 하위에 저장.

### 3) 운영/배포 현황
- **배포 URL:** [http://192.168.63.18:8501](http://192.168.63.18:8501) *(교내망 접속 필요)*  
  - 포트 8501: Streamlit, 포트 8000: FastAPI.
- **컨테이너 운영:** `Dockerfile` + `start.sh` 사용. `start.sh`가 FastAPI(백그라운드) → Streamlit(포그라운드) 순서로 실행.
- **리소스 요구사항:** GPU 사용 시 fp16 권장, 메모리 부족 시 `config.max_new_tokens` 축소 또는 `config.load_in_4bit=True`로 경량화.


## 시연 영상 및 스크린샷

| 메인 화면 | 길찾기 결과 화면 |
| :---: | :---: |
| ![메인 화면](https://via.placeholder.com/400x300?text=Main+Screen) | ![길찾기 화면](https://via.placeholder.com/400x300?text=Route+Result) |
| *(메인 접속 화면 캡처)* | *(경로 안내가 표시된 화면 캡처)* |

| 시설 정보 조회 |
| :---: |
| ![시설 정보](https://via.placeholder.com/400x300?text=Facility+Info) |
| *(강의실 상세 정보 조회 화면 캡처)* |

---

# 자동화 배포 (CI/CD)
- **트리거:** `main` 브랜치 `git push`.
- **플로우:** checkout → docker build → 기존 컨테이너 stop/rm → 새 컨테이너 run(`--gpus all`, `--restart unless-stopped`, 8000/8501 포트).
- **파일:** `.github/workflows/deploy.yml`
- **전제:** self-hosted runner에 Docker+GPU 준비(확인 완료), 모델 캐시 유지 필요 시 `-v /host/model_cache:/app/model_cache` 마운트로 수정 가능.

# API 스펙 (요약)
- `POST /chat` — 요청: `{"query": "7207에 콘센트 있어?"}` → 응답: `{"answer": "..."}`
- `POST /route` — 요청: `{"start": "새천년관", "end": "미가엘관"}` → 응답: `{"path": [[x1,y1], [x2,y2], ...]}` (없으면 빈 리스트)
# 서비스 이용 가이드 

본 서비스는 별도의 설치 없이 웹 브라우저를 통해 접속하여 이용할 수 있습니다.

### 1. 서비스 접속
아래 링크를 클릭하여 서비스 페이지로 이동합니다. (교내 Wi-Fi 또는 내부망 접속 필요)
- **URL:** [http://192.168.63.18:8501](http://192.168.63.18:8501)

### 2. 기능 선택 및 사용
1. **길찾기 모드**
   - 채팅창에 출발지와 목적지(건물 이름)를 입력합니다.
   - 전송 버튼을 누르면 최적 경로 텍스트와 약도 이미지가 출력됩니다.
   
2. **시설 정보 조회 모드**
   - 정보를 알고 싶은 강의실 호수(예: 6405)와 해당 강의실에서 알고 싶은 정보를 입력합니다. 
   - 해당 강의실의 **PC 유무, 시계 유뮤, 시계의 세부 특이사항, 콘센트 위치, 수용 인원** 정보가 표시됩니다.

### 3. 로컬 실행 방법 (개발자용)
소스 코드를 다운로드하여 로컬 환경에서 실행하려면 아래 명령어를 사용하세요.

```bash
# 레포지토리 복제
git clone [https://github.com/username/final-project-d-facility.git](https://github.com/username/final-project-d-facility.git)

# 패키지 설치
pip install -r requirements.txt

# 최초 1회: PDF 벡터화 → output/vectordb 생성
python ingest.py           

# 앱 실행
streamlit run app.py
```
실행 후 브라우저가 자동으로 열리며, 열리지 않을 경우 터미널에 표시된 `http://localhost:8501`로 접속하세요.

#### Docker
```bash
docker build -t skhu-wayfinder .
docker run --gpus all -p 8000:8000 -p 8501:8501 skhu-wayfinder
# 컨테이너 내부에서 /start.sh 가 FastAPI -> Streamlit 순서로 기동
```
---

## 팀원 소개 및 기여도

| 이름 | GitHub | 기여 내용 |
| :---: | :---: | :--- |
| **강미소** | [@misokk](https://github.com/misokk) | • 데이터 수집<br>• 길찾기 알고리즘 구현<br>• RAG 고도화 및 버그 리포팅  |
| **김건희** | [@gunhee-cpu](https://github.com/gunhee-cpu) |• 데이터 수집<br> • Streamlit UI 레이아웃 설계<br>• 사용자 입력 폼 및 반응형 디자인 구현 |
| **박현** | [@Hyeon-0310](https://github.com/Hyeon-0310) |• 데이터 수집<br>  • Streamlit UI 레이아웃 설계<br> • RAG 모듈화|
| **홍다보미** | [@hongdabomi](https://github.com/hongdabomi) | • 데이터 수집<br> • 데이터베이스 설계<br>• RAG 고도화 및 버그 리포팅|

---

## License
This project is licensed under the terms of the [MIT license](./LICENSE).