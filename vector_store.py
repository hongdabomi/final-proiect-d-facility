# vector_store.py
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from tqdm import tqdm

# sqlite3 버전이 낮을 경우 pysqlite3로 교체 시도 (Python 3.11에선 보통 안 탑니다)
try:
    import sqlite3

    if getattr(sqlite3, "sqlite_version_info", (0,)) < (3, 35, 0):
        import pysqlite3  # type: ignore

        sys.modules["sqlite3"] = pysqlite3
        sys.modules["pysqlite3"] = pysqlite3
except Exception:
    pass

from langchain_community.vectorstores import Chroma
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import DataFrameLoader, PyPDFLoader
from langchain_community.retrievers import BM25Retriever
from langchain_huggingface import HuggingFaceEmbeddings

import config


def add_title(doc):
    """Document 앞에 title 메타데이터를 본문 첫 줄로 붙여줌"""
    title = doc.metadata.get("title", "")
    if title:
        doc.page_content = f"{title}\n{doc.page_content}"
    return doc


def set_form(series):
    """CSV 한 행을 title / text 형태로 정리 (현재는 사용 안 해도 됨)"""
    if series["prep_text"]:
        text = series["prep_text"]
    else:
        series["text"] = None
        return series

    title = "Title : "

    if "level1_title" in series:
        if series["level1_title"]:
            title += series["level1_title"]
            if series.get("level2_title"):
                title += f" > {series['level2_title']}"
        else:
            title = ""
    else:
        title += series["title"]

    text = series["prep_text"]
    series["title"] = title.strip()
    series["text"] = text.strip()
    return series


def get_docs_csv(csv_path: str):
    """CSV를 LangChain Document 리스트로 변환 (현재 프로젝트에선 안 씀)"""
    data = pd.read_csv(csv_path)
    data = (
        data.replace(np.nan, None)
        .dropna(subset="prep_text")
        .apply(set_form, axis=1)
    )
    data = data.loc[data["text"].str.len() > 10].reset_index(drop=True)

    loader = DataFrameLoader(
        data[["title", "source", "text"]],
        page_content_column="text",
    )
    docs = loader.load()
    return docs


def get_docs_pdf(pdf_path: str):
    """PDF를 LangChain Document 리스트로 변환"""
    loader = PyPDFLoader(pdf_path)
    docs = loader.load()
    return docs


def load_embedding_model():
    """임베딩 모델 로드 (HuggingFaceEmbeddings)"""
    return HuggingFaceEmbeddings(
        model_name=config.emb_model_name,
        encode_kwargs=config.encode_kwargs,
        # SentenceTransformer 계열은 torch_dtype 인자를 안 받으므로 device만 지정
        model_kwargs={"device": config.device},
        cache_folder=config.cache_dir,
    )


def init_vector_store(embedding_model):
    os.makedirs(config.vectordb_dir, exist_ok=True)
    os.makedirs(config.docstore_dir, exist_ok=True)

    vectordb = Chroma(
        persist_directory=config.vectordb_dir,
        collection_name=config.collection_name,
        embedding_function=embedding_model,
    )
    return vectordb


def vectorize_files(file_paths, embedding_model):
    """
    RAG 벡터화 함수.
    PDF 파일들을 받아서:
    - split
    - title 붙이고
    - Chroma에 저장
    - BM25용 문서도 생성
    """
    split_docs_rev = []
    retriever = None
    bm25_retriever = None

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=config.text_chunk_size,
        chunk_overlap=config.text_chunk_overlap,
    )

    vectordb = init_vector_store(embedding_model)

    doc_list = []
    for file_path in tqdm(file_paths):
        print(file_path)
        ext = Path(file_path).suffix.lower()

        if ext == ".pdf":
            docs = get_docs_pdf(file_path)
            doc_list.extend(docs)
        elif ext == ".csv":
            # 이 프로젝트에선 CSV를 안 쓰지만, 혹시 몰라서 남겨두기만 함
            docs = get_docs_csv(file_path)
            doc_list.extend(docs)
        else:
            print(f"[SKIP] 지원하지 않는 형식: {file_path}")
            continue

    # 문서 split & title 붙이기
    split_docs = text_splitter.split_documents(doc_list)
    split_docs_rev = [add_title(doc) for doc in split_docs]

    # ✅ embedding_function은 이미 init_vector_store에서 넘겼기 때문에
    # add_documents에는 문서 리스트만 넣으면 됨
    vectordb.add_documents(split_docs_rev)
    vectordb.persist()

    retriever = vectordb.as_retriever(
        search_kwargs={"k": config.top_k},
    )
    bm25_retriever = BM25Retriever.from_documents(
        documents=split_docs_rev,
        k=config.top_k,
    )

    print("#" * 20, "벡터화 완료", "#" * 20)
    return {
        "vectordb": vectordb,
        "split_docs_rev": split_docs_rev,
        "retriever": retriever,
        "bm25_retriever": bm25_retriever,
    }


def load_vector_store_and_docs():
    """
    LLMService에서 호출하는 용도.
    - 이미 벡터화된 Chroma 로드
    - BM25용 문서는 PDF를 다시 로딩해서 사용 (간단하게 PDF 기준)
    """
    embedding_model = load_embedding_model()
    vectordb = init_vector_store(embedding_model)

    # config.classroom_pdf_path에 BM25용 기준 PDF 경로가 들어있다고 가정
    docs = get_docs_pdf(config.classroom_pdf_path)
    return vectordb, docs
