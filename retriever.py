# retriever.py
from langchain.retrievers import BM25Retriever, EnsembleRetriever, ContextualCompressionRetriever
from langchain.retrievers.document_compressors import CrossEncoderReranker
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.cross_encoders import HuggingFaceCrossEncoder
from langchain.vectorstores import Chroma
from langchain.schema import Document
from config import (
    SIMPLE_RETRIEVER_K, BM25_RETRIEVER_K, ENSEMBLE_WEIGHTS, DEVICE, 
    MODEL_KWARGS, RERANKER_MODEL_NAME, RERANKER_TOP_N, OUTPUT_DIR
)


def get_vector_retriever(vector_store: Chroma):
    """Chroma 벡터 저장소 기반의 유사도 검색기 (k=5)를 생성합니다."""
    # 원본 RAG.ipynb의 vectordb.as_retriever 로직
    return vector_store.as_retriever(search_kwargs={'k': SIMPLE_RETRIEVER_K})

def get_bm25_retriever(documents: list[Document]):
    """BM25 검색기 인스턴스를 생성합니다."""
    # 원본 RAG.ipynb의 BM25Retriever.from_documents 로직
    return BM25Retriever.from_documents(documents=documents, k=BM25_RETRIEVER_K)

def get_ensemble_retriever(vector_retriever, bm25_retriever) -> EnsembleRetriever:
    """BM25와 벡터 검색기를 결합한 앙상블 검색기를 생성합니다."""
    # 원본 RAG.ipynb의 EnsembleRetriever 로직
    return EnsembleRetriever(
        retrievers=[bm25_retriever, vector_retriever],
        weights=ENSEMBLE_WEIGHTS
    )

def load_reranker() -> CrossEncoderReranker:
    """HuggingFace CrossEncoder 모델을 로드하여 CrossEncoderReranker 인스턴스를 생성합니다."""
    cache_dir = OUTPUT_DIR + '/model'
    
    # 원본 sentence-transformer.ipynb의 CrossEncoder 로드 로직
    model = HuggingFaceCrossEncoder(
        model_name=RERANKER_MODEL_NAME,
        model_kwargs={
            "device": DEVICE,
            "model_kwargs": MODEL_KWARGS,
            'cache_dir': cache_dir,
        },
    )
    # 원본 RAG.ipynb의 CrossEncoderReranker 로직
    return CrossEncoderReranker(model=model, top_n=RERANKER_TOP_N)

def get_compression_retriever(base_retriever, reranker: CrossEncoderReranker) -> ContextualCompressionRetriever:
    """기본 검색기와 리랭커를 결합한 ContextualCompressionRetriever를 생성합니다."""
    # 원본 RAG.ipynb의 ContextualCompressionRetriever 로직
    return ContextualCompressionRetriever(
        base_compressor=reranker, 
        base_retriever=base_retriever
    )