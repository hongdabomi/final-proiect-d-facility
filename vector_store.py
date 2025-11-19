# vector_store.py
import torch
import chromadb
from langchain.vectorstores import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.documents import Document
from config import (
    EMBEDDING_MODEL_NAME, DEVICE, MODEL_DTYPE, PERSIST_DIRECTORY, 
    COLLECTION_NAME, CACHE_FOLDER, MODEL_KWARGS, ENCODE_KWARGS
)

def load_embedding_model() -> HuggingFaceEmbeddings:
    """원본 코드의 SentenceTransformerEmbeddings (HuggingFaceEmbeddings) 모델을 로드합니다."""
    dtype = getattr(torch, MODEL_DTYPE.replace('.', '').replace('float', 'float'))
    
    # 원본 code의 'sentence-transformer.ipynb'의 SentenceTransformerEmbeddings 로직
    return HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL_NAME,
        cache_folder=CACHE_FOLDER,
        model_kwargs={
            "device": DEVICE,
            "model_kwargs": {"torch_dtype": dtype},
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

def add_documents_to_db(vectordb: Chroma, split_docs: List[Document], embedding_model: HuggingFaceEmbeddings):
    """분할된 문서를 벡터 DB에 추가합니다."""
    # 원본 RAG.ipynb의 vectordb.add_documents 로직
    vectordb.add_documents(split_docs, embedding=embedding_model)