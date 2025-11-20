# llm_loader.py
import os
import random
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig, set_seed, pipeline
from tqdm import tqdm
import unicodedata

from data_parser import (
    get_text_splitter, load_documents_from_csv, add_title_to_content
)
from vector_store import (
    load_embedding_model, initialize_chroma_db, delete_collection, # initialize_empty_vectordb 대신 initialize_chroma_db 임포트
    add_documents_to_db
)
from retriever import (
    get_vector_retriever, get_bm25_retriever, get_ensemble_retriever, 
    load_reranker, get_compression_retriever
)
from config import (
    DIRECTORY, PARSED_DIR, VECTODB_DIR, COLLECTION_NAME, SEED, 
    LLM_MODEL_NAME, QUANTIZATION_CONFIG, OUTPUT_DIR
)


def setup_environment(seed: int):
    """시드 설정 및 디렉토리 생성."""
    torch.manual_seed(seed)
    set_seed(seed)
    random.seed(seed)
    
    os.makedirs(VECTODB_DIR, exist_ok=True)
    os.makedirs(PARSED_DIR, exist_ok=True)
    print(f"환경 설정 완료 (SEED: {seed})")

def load_parsed_csv_paths(parsed_dir: str) -> list[str]:
    """파싱된 CSV 파일 경로를 찾습니다 (원본 RAG.ipynb의 로직)."""
    file_paths = []
    for file in os.listdir(parsed_dir):
        if file.lower().endswith('.csv'):
            file_paths.append(os.path.join(parsed_dir, file))
    return file_paths

def initialize_llm(model_name: str, quantization_config: dict, cache_dir: str):
    """LLM과 토크나이저를 로드합니다 (원본 sentence-transformer.ipynb의 LLM 로직)."""
    # 4-bit 양자화 설정 적용
    bnb_config = BitsAndBytesConfig(
        load_in_4bit=quantization_config["load_in_4bit"],
        bnb_4bit_compute_dtype=quantization_config["bnb_4bit_compute_dtype"],
        bnb_4bit_quant_type=quantization_config["bnb_4bit_quant_type"]
    )
    
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForCausalLM.from_pretrained(
        model_name,
        torch_dtype="auto", 
        quantization_config=bnb_config,
        device_map="auto",
        cache_dir=cache_dir
    )
    model.eval()
    print(f"LLM 로드 완료: {model_name}")
    return model, tokenizer

def get_reldocs(retriever, query: str) -> str:
    """검색된 문서를 프롬프트 형식으로 포맷팅합니다."""
    # 원본 RAG.ipynb의 get_reldocs 함수 로직
    retrieved_docs = retriever.invoke(query)
    retrieved_docs = [doc for i, doc in enumerate(retrieved_docs) if len(doc.page_content) > 40]
    
    # 검색된 문서 상위 3개만 사용 (RERANKER_TOP_N과 일치)
    retrieved_input = '\n\n'.join([
        f"<정보 {i+1}>\n{doc.page_content.replace('  ', ' ').strip()}" 
        for i, doc in enumerate(retrieved_docs[:3])
    ])
    return retrieved_input

def get_answer(prompt_templated: str, llm_pipe):
    """LLM 파이프라인을 실행하고 답변을 추출합니다."""
    raw = llm_pipe(prompt_templated, max_new_tokens=1024, do_sample=False)
    response = raw[0]['generated_text']

    # Qwen3의 응답에서 assistant 부분 추출 (post_process 로직)
    if '<|im_start|>assistant' in response:
        response = response.split('<|im_start|>assistant')[1]
    if '</think>' in response:
        # <think> 태그가 있다면 그 이후만 사용
        think_end = response.find('</think>') + len('</think>')
        response = response[think_end:]

    return response.strip()

def build_full_rag_components():
    """RAG 파이프라인의 모든 구성 요소를 구축합니다."""
    
    # 1. 환경 설정 및 데이터 로드 (RAG.ipynb의 초기 단계)
    setup_environment(SEED)
    file_paths = load_parsed_csv_paths(PARSED_DIR)
    
    # 2. 임베딩 모델 및 DB 초기화
    embedding_model = load_embedding_model() # vector_store.py
    delete_collection(VECTODB_DIR, COLLECTION_NAME) # vector_store.py (중복 방지)
    # initialize_empty_vectordb 대신 initialize_chroma_db를 사용하여 ChromaDB 초기화
    vectordb = initialize_chroma_db(embedding_model, VECTODB_DIR, COLLECTION_NAME) 

    # 3. 문서 로딩 및 청킹
    doc_list = []
    for file_path in tqdm(file_paths, desc="Loading Documents"):
        # 원본 RAG.ipynb는 PDF 파싱 후 CSV로 저장했으므로, CSV 로딩만 진행
        docs = load_documents_from_csv(file_path) # data_parser.py
        doc_list.extend(docs)
    
    text_splitter = get_text_splitter() # data_parser.py
    split_docs = text_splitter.split_documents(doc_list) 
    split_docs_rev = [add_title_to_content(doc) for doc in split_docs] # data_parser.py

    # 4. 벡터 DB에 문서 추가 및 검색기 생성
    add_documents_to_db(vectordb, split_docs_rev, embedding_model) # vector_store.py
    vector_retriever = get_vector_retriever(vectordb) # retriever.py
    bm25_retriever = get_bm25_retriever(split_docs_rev) # retriever.py
    
    # 5. 앙상블 검색기 및 리랭커 결합
    ensemble_retriever = get_ensemble_retriever(vector_retriever, bm25_retriever) # retriever.py
    reranker = load_reranker() # retriever.py
    compression_retriever = get_compression_retriever(ensemble_retriever, reranker) # retriever.py
    
    return compression_retriever

def main():
    """메인 실행 함수."""
    # LLM 모델 로드 (시간이 오래 걸림)
    model, tokenizer = initialize_llm(LLM_MODEL_NAME, QUANTIZATION_CONFIG, OUTPUT_DIR + '/model')
    llm_pipe = pipeline(model=model, task='text-generation', tokenizer=tokenizer)
    
    # RAG 구성 요소 구축
    retriever = build_full_rag_components()
    
    # --- RAG 질의응답 테스트 ---
    queries = [
        "개인 정보 보호법에 의거한 개인정보 파기법 알려줘.",
        "개인정보 보호법에서 개인정보 보호 위원회의 구성원은 어떻게 돼?",
        "대통령도 개인정보 보호 위원회에 위원을 겸할수 있어?"
    ]
    
    for query in queries:
        print("\n" + "="*80)
        print(f"❓ 질문: {query}")
        
        # 1. 문맥 검색 및 프롬프트 생성
        retrieved_input = get_reldocs(retriever, query)
        
        full_prompt = f"""주어진 <질문>에 대하여 아래의 <정보>를 활용해 간략하게 답변하세요.

<정보>
{retrieved_input}

<질문>
{query}

<답변>
"""
        messages = [
            {"role": "system", "content": "당신은 대한민국 법률 전문가입니다."},
            {"role": "user", "content": full_prompt},
        ]
        prompt_templated = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True, enable_thinking=False)

        # 2. LLM 답변 생성
        answer = get_answer(prompt_templated, llm_pipe)
        
        print(f"✅ 답변: {answer}")
        
if __name__ == "__main__":
    # RAG.ipynb의 PDF 파싱 로직은 별도의 스크립트 실행을 가정하거나, 
    # extract_section 함수를 data_parser.py에 복사하여 이전에 실행했어야 함.
    # 코랩에서 실행 시 12번 셀의 PDF 파싱 코드를 먼저 실행하여 CSV 파일을 생성해야 합니다.
    
    main()
    print("성공적인 실행을 위해 코랩에서 PDF 파싱 후 생성된 CSV 파일이 '/content/drive/MyDrive/RAG 실습/output/parsed'에 있어야 합니다.")
    print("LLM 로드에 시간이 오래 걸리므로, 필요 시 main() 함수를 주석 해제 후 사용하세요.")