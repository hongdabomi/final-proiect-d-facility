from contextlib import asynccontextmanager
from pathlib import Path
import os
import sys

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uvicorn

#추가!
from route_core import calculate_path

# 현재 파일 디렉터리를 PYTHONPATH에 추가 (uvicorn을 다른 위치에서 실행해도 로컬 모듈 인식)
BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))


llm_service = None
_llm_import_error = None
try:
    from llm import (  # noqa: E402
        llm_service as _llm_service,
        get_prompt,
        get_answer,
    )
except Exception as exc:
    _llm_import_error = exc


@asynccontextmanager
async def lifespan(app: FastAPI):
    """서버 시작 시 LLM/RAG 리소스를 한 번만 로드."""
    global llm_service

    if _llm_import_error is not None:
        raise RuntimeError(f"llm import 실패: {_llm_import_error}")

    llm_service = _llm_service
    try:
        llm_service._ensure_initialized()
    except Exception as exc:
        llm_service = None
        raise RuntimeError(f"LLM 초기화 실패: {exc}") from exc

    yield

    # 종료 시 정리할 리소스가 있으면 여기에 추가


class ChatRequest(BaseModel):
    query: str

class ChatResponse(BaseModel):
    answer: str


# ----------------- 길찾기 모델 -----------------
#주석 제거!
class RouteRequest(BaseModel):
    start: str
    end: str

class RouteResponse(BaseModel):
    path: list

app = FastAPI(lifespan=lifespan)


# ----------------- /chat 엔드포인트 (그대로 유지) -----------------
@app.post("/chat", response_model=ChatResponse)
def handle_chat(request: ChatRequest):
    try:
        if llm_service is None:
            raise RuntimeError("LLM 서비스가 초기화되지 않았습니다.")

        llm_service._ensure_initialized()

        # RAG 파이프라인 실행
        series = {"query": request.query}
        series = get_prompt(
            series,
            retriever=llm_service.retriever,
            tokenizer=llm_service.tokenizer,
        )
        series = get_answer(series, llm_service.pipe)

        return ChatResponse(answer=series.get("Answer", "답변 생성 실패"))

    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


# ----------------- /route 엔드포인트 전체 주석 처리 -----------------
#주석 제거 및 변경!
@app.post("/route", response_model=RouteResponse)
def get_route(req: RouteRequest):
    path = calculate_path(req.start, req.end)
    if path is None:
        return RouteResponse(path=[])
    return RouteResponse(path=path)


if __name__ == "__main__":
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
