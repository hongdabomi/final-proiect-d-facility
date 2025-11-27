import os
import re
import traceback
import fitz
import pandas as pd
import numpy as np
from langchain.document_loaders import DataFrameLoader
from langchain.schema import Document


def clean_text(text, title):
    # 허용 문자: 한글, 숫자, 영문, 공백, 특수문자 (기본적인 기호들)
    pattern = r"[^가-힣a-zA-Z0-9\s~!@#$%^&*()_\-+=\[\]{}|\\;:'\",.<>/?`]"
    cleaned = re.sub(pattern, "-", text)
    cleaned  = re.sub(r'\n+', '\n', cleaned )
    cleaned = re.sub(r'[ ]{3,}', '  ', cleaned)
    cleaned = re.sub(r'^(|||)(\s)*', '', cleaned)
    cleaned = re.sub(r'[\.]{4,}', '\.\.\.', cleaned)
    cleaned = re.sub(r'(법제처)( )*[0-9]+( )*(국가법령정보센터)', '', cleaned).strip()
    cleaned = re.sub(f'^({title})', '', cleaned)
    return cleaned

def clean_illegal_char(s):
    illegal_pattern = re.compile(r'[\x00-\x08\x0B\x0C\x0E-\x1F]')
    if isinstance(s, str):
        s = illegal_pattern.sub('', s)
        return re.sub(r'[\u0000-\u001F\u007F-\u009F\uFFFC]', '  ', s)
    
def get_info(doc, max_lvl):
    toc_with_locations = []
    toc_data = doc.get_toc(simple = False)
    if len(toc_data) == 0:
        print("목차 정보가 없습니다.")
        return toc_with_locations

    lvl_list = [lvl[0] for lvl in toc_data]

    try:
        assert max(lvl_list) <= max_lvl
    except:
        print(f'목차 레벨이 {max_lvl} 이상입니다.')
        print(f'max_level : {max(lvl_list)}')
        outlier_lsit = [(lvl[1], lvl[0]) for lvl in toc_data if lvl[0] > max_lvl]
        print(f'outlier : {outlier_lsit}')

    for level, title, page_num, dest in toc_data:
        title = title.strip()
        location_info = {
            "level" : level, "title": title, "page_num": page_num, "y":0.0
        }

        if 'to' in dest and isinstance(dest.get('to'), fitz.Point):
            location_info['y'] = dest['to'].y
        else:
            page = doc.load_page(page_num-1)
            search_results = page.search_for(clean_illegal_char(title).strip())
            if search_results:
                location_info['y'] = search_results[0].y0
            else:
                page = doc.load_page(page_num)
                search_results = page.search_for(clean_illegal_char(title).strip())

                if search_results:
                    location_info['y'] = search_results[0].y0
                else:
                    if page_num -2 >0:
                        page = doc.load_page(page_num-2)
                        search_results = page.search_for(clean_illegal_char(title).strip())
                        if search_results:
                            location_info['y'] = search_results[0].y0
                        else:
                            print(f"### ({title}, page: {page_num}) 텍스트를  찾지 못해 y좌표를 0으로 설정합니다.")
                    else:
                        print.info(f"### ({title}, page: {page_num}) 텍스트를  찾지 못해 y좌표를 0으로 설정합니다.")




        toc_with_locations.append(location_info)
    print("목차 분석 완료")
    return toc_with_locations

def extract_section(pdf_path, max_len, max_lvl, verbose = False):
    doc = fitz.open(pdf_path)
    source = os.path.basename(
      pdf_path
    )
    results = []

    master_toc = get_info(doc, max_lvl)

    if not master_toc:
        print(f"{source}에는 유효한 목차 정보가 없습니다.")
        return results

    print("section별로 텍스트 추출 시작")

    for i, current_section in enumerate(master_toc):
        current_level = current_section['level']
        current_title = current_section['title']
        current_title = clean_illegal_char(current_title)
        start_page_num = current_section['page_num']
        start_y = current_section['y']

        if current_level == 1:
            level1_title = current_title
            level2_title = None
            level3_title = None
        elif current_level == 2:
            level2_title = current_title
            level3_title = None
        elif current_level == 3:
            level3_title = current_title

        if i < len(master_toc) - 1:
            next_section = master_toc[i+1]
            end_page_num = next_section['page_num']
            end_y = next_section['y']

        else:
            end_page_num = doc.page_count
            end_y = doc[end_page_num-1].rect.height

        if verbose:
            print(f" - 처리중 : {current_title} (페이지 {start_page_num}(y:{start_y:.0f}))부터 페이지 {end_page_num}(y:{end_y:.0f} 페이지 직전까지)")

        section_text_parts = []

        for page_index in range(start_page_num-1, end_page_num):
            page = doc.load_page(page_index)

            clip_rect = page.rect

            if page_index == start_page_num-1:
                clip_rect.y0 = start_y
            if page_index == end_page_num-1:
                clip_rect.y1 = end_y
            try:
                section_text_parts.append(page.get_text("text", clip = clip_rect))
            except:
                print(f"Error: {traceback.format_exc()}")

        doc_text = "\n\n".join(section_text_parts).strip()
        final_text = clean_illegal_char(doc_text)
        final_text = clean_text(final_text, current_title)

        section_data = {'level': current_level , 'title': current_title , 'raw_text': final_text, 'source': source, 'prep_text': final_text,
                        'level1_title': level1_title, 'level2_title': level2_title, 'len': len(final_text) }
        if max_lvl > 2:
            section_data['level3_title'] = level3_title

        if current_section['level'] == 1 and len(final_text) > max_len:
            print(" ### 특이사항 발생 - lvl 1")
        elif current_section['level'] != 1 and len(final_text) > max_len:
            print(" ### 특이사항 발생 - lvl 2 이상")

            results.append(section_data)
        else:
            results.append(section_data)

    doc.close()
    print('추출 완료')
    return results

pdf_folder_path = directory
parsed_dir = os.path.join(output_dir, 'parsed')
os.makedirs(parsed_dir, exist_ok=True)

extension = '.pdf'
file_path_list = []
for file_path in os.listdir(pdf_folder_path):
    if file_path.lower().endswith(extension):
        file_path_list.append(os.path.join(pdf_folder_path, file_path))

for pdf_path in file_path_list:

    print(f"### {pdf_path} ###")
    dir, source = os.path.split(pdf_path)

    content_list = extract_section(pdf_path, verbose=False, max_len=10000, max_lvl= 2)

    if content_list:
        pd.DataFrame.from_dict(content_list).to_csv(os.path.join(parsed_dir, f'parsed_type1_{source}.csv'))
    else:
        print('목차가 존재하지 않는 파일이 존재합니다.')
        
import os
from tqdm import tqdm
def get_file_paths(directory):
    file_paths = []
    for root, dirs, files in os.walk(directory):
        for file in files:
            if file.lower().endswith('.pdf') or file.lower().endswith('.csv'):
               file_paths.append(os.path.join(root, file))
    return file_paths


file_paths = get_file_paths(parsed_dir)

for path in tqdm(file_paths):
    print(path)

len(file_paths)

def set_form(series):
    if series['prep_text']:
        text = series['prep_text']
    else:
        series['text'] = None
        return series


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

    text = series['prep_text']
    series['title'] = title.strip()
    series['text'] = text.strip()
    return series


def get_docs_csv(excel_path):
    data = pd.read_csv(excel_path)
    data = data.replace(np.nan, None).dropna(subset = 'prep_text').apply(set_form, axis =1)
    data = data.loc[data['text'].str.len() > 10].reset_index(drop = True)
    loader = DataFrameLoader(data[["title", "source", "text"]], page_content_column="text")
    doc = loader.load()
    return doc


text_splitter = RecursiveCharacterTextSplitter(chunk_size = 1024, chunk_overlap = 102)
collection_name = 'security_info'

vectordb_dir = os.path.join(output_dir, 'vectordb')
os.makedirs(vectordb_dir, exist_ok=True)
docstore_dir = os.path.join(output_dir, 'docstore')
os.makedirs(docstore_dir, exist_ok=True)

vectordb = Chroma(persist_directory = vectordb_dir,
                  collection_name = collection_name,
                  embedding_function = embedding_model)


def get_docs_pdf(pdf_path):
    """
    강의실 한 줄 정보를 개별 Document로 변환합니다.
    줄 형식 예시:
    건물은 1관이고 강의실 번호는 1501이고 컴퓨터는 없고 콘센트는 우측 맨 뒤 2구이고 시계는 7분 빠름이며 정원은 26입니다.
    """
    doc = fitz.open(pdf_path)
    text_parts = []
    for page in doc:
        text_parts.append(page.get_text())
    doc.close()
    text = "\n".join(text_parts)

    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    pattern = re.compile(
        r"건물은\s*(?P<building>\d+관)이고\s*강의실 번호는\s*(?P<room>\d+)"
        r"이고\s*컴퓨터는\s*(?P<computer>.+?)고\s*콘센트는\s*(?P<outlet>.+?)"
        r"고\s*시계는\s*(?P<clock>.+?)이며\s*정원은\s*(?P<capacity>\d+)"
    )

    docs = []
    source = os.path.basename(pdf_path)
    for line in lines:
        match = pattern.search(line.replace("\n", " "))
        if match:
            meta = match.groupdict()
            try:
                meta["capacity"] = int(meta["capacity"])
            except Exception:
                pass
        else:
            meta = {}
        meta.setdefault("source", source)
        docs.append(Document(page_content=line, metadata=meta))
    return docs

