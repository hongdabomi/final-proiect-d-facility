# ingest.py
import os
from pathlib import Path

from vector_store import load_embedding_model, vectorize_files

# 현재 ingest.py가 있는 폴더 (원본코드)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# 👉 PDF를 어디서 읽을지 기준 폴더
#   - 지금은 프로젝트 루트(BASE_DIR) 전체에서 PDF를 찾도록 함
#   - 만약 ./data 폴더에만 PDF가 있다면 아래를 이렇게 바꿔도 됨:
#       DATA_DIR = os.path.join(BASE_DIR, "data")
DATA_DIR = BASE_DIR


def find_pdf_files():
    """DATA_DIR 아래에서 PDF 파일만 재귀적으로 수집"""
    targets = []
    for root, dirs, files in os.walk(DATA_DIR):
        # 가상환경/라이브러리 폴더는 스킵
        if ".venv" in root or "site-packages" in root:
            continue

        for f in files:
            ext = Path(f).suffix.lower()
            if ext == ".pdf":
                targets.append(os.path.join(root, f))

    return targets


def main():
    targets = find_pdf_files()
    print(f"{len(targets)}개 PDF 벡터화 시작")

    if not targets:
        print("⚠ PDF를 하나도 찾지 못했어요. PDF 위치를 확인하고 DATA_DIR 경로를 조정해 주세요.")
        print(f"현재 DATA_DIR: {DATA_DIR}")
        return

    embed = load_embedding_model()
    vectorize_files(targets, embed)


if __name__ == "__main__":
    main()
