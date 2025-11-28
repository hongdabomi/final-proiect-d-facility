# config.py
import os
import torch


# 원본코드 폴더 경로 (기본: 이 파일이 있는 폴더). 필요한 경우 환경변수 BASE_DIR로 오버라이드 가능.
BASE_DIR = os.environ.get("BASE_DIR", os.path.dirname(os.path.abspath(__file__)))

# 데이터 위치
classroom_pdf_path = os.path.join(BASE_DIR, "data", "classroom_data.pdf")  # PDF 파일
data_dir = os.path.join(BASE_DIR, "data")  # 필요하면 여기에 다른 데이터도 둘 수 있음


# 출력 / 벡터 DB / 문서 저장 폴더
output_dir = os.path.join(BASE_DIR, "output")
parsed_dir = os.path.join(output_dir, "parsed")
vectordb_dir = os.path.join(output_dir, "vectordb")
docstore_dir = os.path.join(output_dir, "docstore")
cache_dir = os.path.join(BASE_DIR, "model_cache")

# 디바이스 
device = "cuda:0" if torch.cuda.is_available() else "cpu"

# 임베딩
emb_model_name = "Snowflake/snowflake-arctic-embed-l-v2.0"
encode_kwargs = {"normalize_embeddings": True, "prompt_name": "query"}
emb_torch_dtype = torch.float16

# 청킹
text_chunk_size = 1024
text_chunk_overlap = 102
child_chunk_size = 256
child_chunk_overlap = 51
parent_chunk_size = 512
parent_chunk_overlap = 77


# 벡터
collection_name = "security_info"
top_k = 5

# 리랭커
reranker_model_name = "dragonkue/bge-reranker-v2-m3-ko"

# LLM 
llm_model_name = "Qwen/Qwen3-4B"
load_in_4bit = False
# 생성 토큰 수 (CPU 환경이면 너무 크지 않게 설정)
max_new_tokens = 64 #일단 수정함 256에서 64로 
