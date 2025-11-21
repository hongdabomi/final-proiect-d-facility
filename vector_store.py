# vector_store.py
import torch
import chromadb
from typing import List
from langchain.vectorstores import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.documents import Document
from config import (
    EMBEDDING_MODEL_NAME, DEVICE, MODEL_KWARGS, PERSIST_DIRECTORY, 
    COLLECTION_NAME, CACHE_FOLDER, ENCODE_KWARGS
)

# 주의: MODEL_DTYPE은 config.py에 정의되어 있지만, torch.bfloat16 등을 동적으로 처리하는 부분이 복잡하여 일단 생략하고 
# config.py의 MODEL_KWARGS를 사용하여 모델을 로드하는 방식으로 단순화했습니다.
# 원본 코드와 동일하게 동작하도록 model_kwargs 내부 로직 수정.
def load_embedding_model() -> HuggingFaceEmbeddings:
    """원본 코드의 SentenceTransformerEmbeddings (HuggingFaceEmbeddings) 모델을 로드합니다."""
    
    # 원본 code의 'sentence-transformer.ipynb'의 SentenceTransformerEmbeddings 로직
    # config.py의 MODEL_KWARGS 구조를 반영하여 수정
    return HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL_NAME,
        cache_folder=CACHE_FOLDER,
        model_kwargs={
            "device": DEVICE,
            "model_kwargs": MODEL_KWARGS, # config.py에서 torch_dtype이 정의된 MODEL_KWARGS를 사용
        },
        encode_kwargs=ENCODE_KWARGS,
    )

def initialize_chroma_db(embedding_model: HuggingFaceEmbeddings, db_dir: str, collection: str) -> Chroma:
    """지정된 디렉토리와 설정으로 ChromaDB 인스턴스를 초기화합니다."""
    # ChromaDB 클라이언트 초기화
    client = chromadb.PersistentClient(path=db_dir)

    # 원본 RAG.ipynb의 Chroma 초기화 로직
    return Chroma(
        client=client,
        collection_name=collection,
        embedding_function=embedding_model
    )

def delete_collection(db_dir: str, collection: str):
    """지정된 Chroma DB 컬렉션을 삭제합니다 (중복 방지용)."""
    try:
        client = chromadb.PersistentClient(path=db_dir)
        client.delete_collection(name=collection)
        print(f"'{collection}' collection이 삭제되었습니다.")
    except Exception as e:
        # 컬렉션이 존재하지 않을 때 발생하는 에러는 무시
        print(f"컬렉션 삭제 중 오류 발생 (무시 가능): {e}")

# initialize_empty_vectordb 함수 추가 (llm_loader.py에서 사용됨)
def initialize_empty_vectordb(embedding_model: HuggingFaceEmbeddings) -> Chroma:
    """config 설정 기반으로 Chroma DB를 초기화합니다."""
    return initialize_chroma_db(embedding_model, PERSIST_DIRECTORY, COLLECTION_NAME)

def add_documents_to_db(vectordb: Chroma, split_docs: List[Document], embedding_model: HuggingFaceEmbeddings):
    """분할된 문서를 벡터 DB에 추가합니다."""
    # 원본 RAG.ipynb의 vectordb.add_documents 로직에서 불필요한 embedding 인자 제거
    vectordb.add_documents(split_docs) # embedding_model 인자는 필요 없음