from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig, pipeline
import torch
import traceback
import config
from retriever import get_reldocs, build_full_retriever


def load_llm():
    """
    LLM + Tokenizer 로드
    - config.load_in_4bit이 True이면 4bit 시도
    - 실패하면 자동으로 일반 모드(cpu/f32 등)로 fallback
    """
    quantization_config = None

    # 4bit를 사용할 경우에만 bitsandbytes 설정 시도
    if getattr(config, "load_in_4bit", False):
        try:
            quantization_config = BitsAndBytesConfig(
                load_in_4bit=True,
                bnb_4bit_compute_dtype=torch.bfloat16,
                bnb_4bit_quant_type="nf4",
            )
            print("[LLM] 4bit quantization 모드로 로드 시도")
        except Exception as e:
            print("[LLM] 4bit 설정 실패, 일반 모드로 전환:", e)
            quantization_config = None

    # 디바이스 / dtype 결정
    if torch.cuda.is_available():
        device_map = "auto"
        torch_dtype = torch.float16  # GPU 있으면 half로
    else:
        device_map = "cpu"
        torch_dtype = torch.float32  # CPU에서는 fp32가 더 안전
        print("[LLM] CUDA 미사용, CPU 모드로 로드")

    tokenizer = AutoTokenizer.from_pretrained(
        config.llm_model_name,
        cache_dir=config.cache_dir,
        trust_remote_code=True,
    )

    model_kwargs = {
        "torch_dtype": torch_dtype,
        "device_map": device_map,
        "cache_dir": config.cache_dir,
        "trust_remote_code": True, 
    }
    
    if quantization_config is not None:
        # 4bit 설정이 성공했을 때만 추가
        model_kwargs["quantization_config"] = quantization_config

    model = AutoModelForCausalLM.from_pretrained(
        config.llm_model_name,
        **model_kwargs,
    )
    model.eval()
    return model, tokenizer


def build_pipe(model, tokenizer):
    """HuggingFace pipeline 생성"""
    return pipeline(model=model, task="text-generation", tokenizer=tokenizer)


def get_prompt(series, retriever, tokenizer):
    """질문 + 검색된 정보로 프롬프트 구성"""
    info = get_reldocs(retriever=retriever, query=series["query"])
    full_prompt = f"""주어진 <질문>에 대하여 아래의 <정보>를 활용해 간략하게 답변하세요.

{info}

<질문>
{series['query']}

<답변>\n"""

    messages = [
        {"role": "system", "content": "당신은 성공회대학교 강의실 내부 안내 도우미, 데이터에 있는 강의실만 대답해."},
        {"role": "user", "content": full_prompt},
    ]
    prompt = tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True,
        enable_thinking=False,
    )

    series["prompt"] = full_prompt
    series["prompt_templated"] = prompt
    return series


def get_answer(series, pipe):
    """LLM 호출해서 답변 생성"""
    try:
        prompt = series["prompt_templated"]
        raw = pipe(
            prompt,
            max_new_tokens=getattr(config, "max_new_tokens", 64),#원래 256에서 64로 변경함 
            do_sample=False,
        )
        series["raw_answer"] = raw
        series = post_process(series)
        return series
    except Exception:
        print(series.get("prompt_templated", "")[:50])
        print(f"> {traceback.format_exc()}")
        return series


def answer_extraction(response: str) -> str:
    """모델 출력에서 실제 assistant 답변 부분만 깔끔히 추출"""
    try:
        # assistant 부분 추출
        if "<|im_start|>assistant" in response:
            response = response.split("<|im_start|>assistant")[1]

        # <think> 태그 이후 부분만 사용
        if "</think>" in response:
            think_end = response.find("</think>") + len("</think>")
            response = response[think_end:]

        response = response.strip()
        return response
    except Exception:
        print("Error in answer_extraction!")
        print(f"{traceback.format_exc()}")
        return response


def post_process(series):
    """raw_answer에서 최종 Answer만 추출"""
    try:
        answer = series["raw_answer"]
        answer = answer_extraction(answer[0]["generated_text"])
        series["Answer"] = answer
        return series
    except Exception:
        print(f"> {traceback.format_exc()}")
        series["Answer"] = "답변 처리 중 오류가 발생했습니다."
        return series


class LLMService:
    """모델 + 리트리버를 관리하는 서비스 래퍼"""

    def __init__(self):
        self.model = None
        self.tokenizer = None
        self.pipe = None
        self.retriever = None

    # ---------------- 내부 초기화 함수들 ----------------
    def _init_llm(self):
        if self.model is None or self.tokenizer is None or self.pipe is None:
            self.model, self.tokenizer = load_llm()
            self.pipe = build_pipe(self.model, self.tokenizer)

    def _init_retriever(self):
        if self.retriever is None:
            # vector_store + docs는 vector_store.py에서 불러온다고 가정
            from vector_store import load_vector_store_and_docs
            vector_store, docs = load_vector_store_and_docs()
            self.retriever = build_full_retriever(vector_store, docs)

    def _ensure_initialized(self):
        """generate_answer 호출 전에 LLM + retriever 준비"""
        self._init_llm()
        self._init_retriever()

    # ---------------- 외부에서 쓰는 메서드 ----------------
    def generate_answer(self, query: str) -> str:
        """FastAPI /chat에서 호출되는 최종 진입점"""
        self._ensure_initialized()
        series = {"query": query}
        series = get_prompt(series, retriever=self.retriever, tokenizer=self.tokenizer)
        series = get_answer(series, self.pipe)
        return series.get("Answer", "죄송합니다. 답변 생성에 실패했습니다.")


# api_server.py에서 import해서 쓰는 객체
llm_service = LLMService()
