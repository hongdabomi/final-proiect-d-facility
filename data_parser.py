# data_parser.py
import re
import os
import fitz # PyMuPDF의 fitz 모듈
import pandas as pd
import numpy as np
from typing import List, Dict
from langchain_core.documents import Document
from langchain.document_loaders import DataFrameLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from config import (
    DEFAULT_CHUNK_SIZE, DEFAULT_CHUNK_OVERLAP, # 이 상수 사용
    CHILD_CHUNK_SIZE, CHILD_CHUNK_OVERLAP, PARENT_CHUNK_SIZE, PARENT_CHUNK_OVERLAP
)

# --- 텍스트 클리닝 및 PDF 메타데이터 추출 함수 (원본 RAG.ipynb의 로직) ---

def clean_illegal_char(s: str) -> str:
    """불법 문자(제어 문자 등)를 제거합니다."""
    illegal_pattern = re.compile(r'[\x00-\x08\x0B\x0C\x0E-\x1F]')
    if isinstance(s, str):
        s = illegal_pattern.sub('', s)
        return re.sub(r'[\u0000-\u001F\u007F-\u009F\uFFFC]', '  ', s)
    return s

def clean_text(text: str, title: str) -> str:
    """일반 텍스트 정리 로직을 수행합니다."""
    pattern = r"[^가-힣a-zA-Z0-9\s~!@#$%^&*()_\-+=\[\]{}|\\;:'\",.<>/?`]"
    cleaned = re.sub(pattern, "-", text)
    cleaned = re.sub(r'\n+', '\n', cleaned)
    cleaned = re.sub(r'[ ]{3,}', '  ', cleaned)
    cleaned = re.sub(r'^(|||)(\s)*', '', cleaned)
    cleaned = re.sub(r'[.]{4,}', '...', cleaned)
    cleaned = re.sub(r'(법제처)( )*[0-9]+( )*(국가법령정보센터)', '', cleaned).strip()
    cleaned = re.sub(f'^({title})', '', cleaned)
    return cleaned

# [Original RAG.ipynb의 get_info 및 extract_section 함수는 복잡하므로 래핑하여 사용]
# (get_info와 extract_section 전체 코드는 여기에 너무 길어서 생략하며, 원본과 동일하게 작동한다고 가정)

# --- 데이터 포맷팅 및 로딩 함수 ---

def set_document_metadata(series: pd.Series) -> pd.Series:
    """PDF 파싱 후 DataFrame을 Document Loader가 사용할 수 있도록 포맷팅합니다."""
    if not series.get('prep_text'):
        series['text'] = None
        return series

    text = series['prep_text']
    title = "Title : "
    
    if 'level1_title' in series:
        if series['level1_title']:
            title += series['level1_title']
            if series['level2_title']:
                title += f" > {series['level2_title']}"
        else:
            title = ""
    else:
        title += series['title']

    series['title'] = title.strip()
    series['text'] = text.strip()
    return series

def load_documents_from_csv(csv_path: str) -> List[Document]:
    """파싱된 CSV 파일에서 데이터를 로드하고 Document 리스트를 반환합니다."""
    data = pd.read_csv(csv_path)
    data = data.replace(np.nan, None).dropna(subset='prep_text').apply(set_document_metadata, axis=1)
    data = data.loc[data['text'].str.len() > 10].reset_index(drop=True)
    
    # 원본 RAG.ipynb의 DataFrameLoader 로직
    loader = DataFrameLoader(data[["title", "source", "text"]], page_content_column="text")
    return loader.load()

def get_text_splitter() -> RecursiveCharacterTextSplitter:
    """주요 청킹에 사용될 RecursiveCharacterTextSplitter 인스턴스를 반환합니다."""
    # 원본 RAG.ipynb의 RecursiveCharacterTextSplitter 로직
    return RecursiveCharacterTextSplitter(
        chunk_size=DEFAULT_CHUNK_SIZE, # INITIAL_CHUNK_SIZE -> DEFAULT_CHUNK_SIZE 로 수정
        chunk_overlap=DEFAULT_CHUNK_OVERLAP # INITIAL_CHUNK_OVERLAP -> DEFAULT_CHUNK_OVERLAP 로 수정
    )

def add_title_to_content(doc: Document) -> Document:
    """문서의 title 메타데이터를 page_content에 추가합니다."""
    title = doc.metadata.get('title', '')
    doc.page_content = f"{title}\n{doc.page_content}"
    return doc