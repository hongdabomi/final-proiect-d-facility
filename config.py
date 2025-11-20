# config.py
import torch

# --- 1. 파일 경로 설정 (Google Drive 기준) ---
# 코랩 사용 시 Google Drive 마운트 필수.
DIRECTORY = "/content/drive/MyDrive/RAG 실습/data"
OUTPUT_DIR = "/content/drive/MyDrive/RAG 실습/output"
PARSED_DIR = OUTPUT_DIR + '/parsed'
VECTODB_DIR = OUTPUT_DIR + '/vectordb'
DOCSTORE_DIR = OUTPUT_DIR + '/docstore' # ParentDocumentRetriever Docstore 경로

# --- 2. 임베딩 모델 설정 (Sentence-Transformer) ---
EMBEDDING_MODEL_NAME = "Snowflake/snowflake-arctic-embed-l-v2.0"
CACHE_FOLDER = OUTPUT_DIR + '/model' # 모델 캐시 저장 경로


# 임베딩 모델의 torch_dtype 및 device 설정
MODEL_KWARGS = {
    "torch_dtype": torch.float16,
}
ENCODE_KWARGS = {
    "normalize_embeddings": True,
    "prompt_name": "query"
}
DEVICE = "cuda:0" if torch.cuda.is_available() else "cpu"

# --- 3. 텍스트 분할 (청킹) 설정 ---
DEFAULT_CHUNK_SIZE = 1024
DEFAULT_CHUNK_OVERLAP = 102

# ParentDocumentRetriever 청킹 (원본 코드에 없으므로 기본값 유지)
CHILD_CHUNK_SIZE = 256
CHILD_CHUNK_OVERLAP = 51
PARENT_CHUNK_SIZE = 512
PARENT_CHUNK_OVERLAP = 77

# --- 4. 벡터 저장소 및 검색 설정 ---
COLLECTION_NAME = 'security_info'
SIMPLE_RETRIEVER_K = 5
BM25_RETRIEVER_K = 5
ENSEMBLE_WEIGHTS = [0.45, 0.55] # BM25, VectorDB 순서

# --- 5. 리랭커 (Reranker) 설정 ---
RERANKER_MODEL_NAME = 'dragonkue/bge-reranker-v2-m3-ko'
RERANKER_TOP_N = 3

# --- 6. LLM 설정 (Qwen3-4B) ---
LLM_MODEL_NAME = "Qwen/Qwen3-4B"
# 양자화 설정 (원본 코드의 BitsAndBytesConfig)
QUANTIZATION_CONFIG = {
    "load_in_4bit": True,
    "bnb_4bit_compute_dtype": torch.bfloat16,
    "bnb_4bit_quant_type": "nf4"
}

# --- 7. 기타 설정 ---
SEED = 7
SCORE_THRESHOLD = 0.8