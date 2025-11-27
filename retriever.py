# retriever.py
"""
LangChain 1.1.0 이후로 retrievers 모듈이 langchain_classic으로 이동했다.
환경마다 설치된 버전이 다를 수 있으므로, 신규 경로를 우선 시도하고
없을 경우 기존 경로(langchain.retrievers)로 fallback 한다.
"""
try:
    from langchain_classic.retrievers import (
        ContextualCompressionRetriever,
        EnsembleRetriever,
    )
    from langchain_classic.retrievers.document_compressors import (
        CrossEncoderReranker,
    )
except ModuleNotFoundError:
    # 오래된 langchain 버전에서 사용
    from langchain.retrievers import (
        ContextualCompressionRetriever,
        EnsembleRetriever,
    )
    from langchain.retrievers.document_compressors import CrossEncoderReranker
from langchain_community.retrievers import BM25Retriever
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.cross_encoders import HuggingFaceCrossEncoder
import torch
import config


def build_basic_retrievers(vector_store, docs):
    dense = vector_store.as_retriever(search_kwargs={"k": config.top_k})
    bm25 = BM25Retriever.from_documents(documents=docs, k=config.top_k)
    return dense, bm25


def build_ensemble_retriever(bm25_retriever, dense_retriever):
    return EnsembleRetriever(
        retrievers=[bm25_retriever, dense_retriever],
        weights=[0.45, 0.55],
    )


def load_reranker():
    model_kwargs = {
        "torch_dtype": torch.float16,
    }
    reranker_model = HuggingFaceCrossEncoder(
        model_name=config.reranker_model_name,
        model_kwargs={
            "device": config.device,
            "model_kwargs": model_kwargs,
            "cache_dir": config.cache_dir,
        },
    )
    return CrossEncoderReranker(model=reranker_model, top_n=3)


def build_compression_retriever(ensemble_retriever, reranker):
    return ContextualCompressionRetriever(
        base_compressor=reranker,
        base_retriever=ensemble_retriever,
    )


def build_full_retriever(vector_store, docs):
    dense, bm25 = build_basic_retrievers(vector_store, docs)
    ensemble = build_ensemble_retriever(bm25, dense)
    reranker = load_reranker()
    compression_retriever = build_compression_retriever(ensemble, reranker)
    return compression_retriever


def get_reldocs(retriever, query, score_threshold=0.8):
    retrieved_docs = retriever.invoke(query)
    retrieved_docs = [
        doc for i, doc in enumerate(retrieved_docs)
        if len(doc.page_content) > 40
    ]
    retrieved_input = "\n\n".join(
        [
            f"<정보 {i+1}>\n{doc.page_content.replace(' ', ' ').strip()}"
            for i, doc in enumerate(retrieved_docs[:3])
        ]
    )
    return retrieved_input
