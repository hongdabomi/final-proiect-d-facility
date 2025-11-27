# route_core.py 파일 내용
import json
import heapq
from collections import defaultdict
import os
import sys
import math
import itertools
from typing import List, Dict, Tuple

# --- 파일 경로 설정 (api_server.py와 같은 기준 디렉토리 사용) ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data") 

NODES_FILE = os.path.join(DATA_DIR, "nodes.json") 

# --- 상수 ---
STEP = 20 # 노드 간의 격자 간격 (엣지 생성 기준)
IS_LOADED = False
GRAPH = defaultdict(dict)
COORD_MAP = {}

# --- Dijkstra's 알고리즘 함수 ---
def dijkstra_shortest_path(graph, start_node, end_node):
    distances = {node: float('inf') for node in graph}
    distances[start_node] = 0
    previous_nodes = {node: None for node in graph}
    pq = [(0, start_node)]

    while pq:
        current_distance, current_node = heapq.heappop(pq)
        if current_distance > distances[current_node]:
            continue
        if current_node == end_node:
            path = []
            while current_node is not None:
                path.append(current_node)
                current_node = previous_nodes[current_node]
            return path[::-1]
        
        for neighbor, weight in graph.get(current_node, {}).items():
            distance = current_distance + weight
            if distance < distances[neighbor]:
                distances[neighbor] = distance
                previous_nodes[neighbor] = current_node
                heapq.heappush(pq, (distance, neighbor))
                
    return None

# --- 💡 자동 엣지 생성 및 그래프 구축 함수 ---
def build_graph_from_nodes(nodes_data: Dict[str, List]):
    """노드 데이터만으로 WALKABLE 노드를 연결하여 그래프를 구축합니다."""
    global GRAPH, COORD_MAP
    
    walkable_nodes = {}
    walkable_coords_to_id = {}
    
    # 1. WALKABLE 노드만 필터링 및 매핑
    for node_id, data_list in nodes_data.items():
        # data_list는 [X, Y, "TYPE"] 형태를 가정
        node_type = data_list[2] 
        
        # WALKABLE이거나 수동으로 이름 변경된 노드("관", "장", "당" 등)만 포함
        if node_type == "WALKABLE" or "관" in node_id or "장" in node_id or "당" in node_id:
            x, y = data_list[0], data_list[1]
            walkable_nodes[node_id] = (x, y)
            walkable_coords_to_id[(x, y)] = node_id
            COORD_MAP[node_id] = (x, y)
            
    # 2. 인접 노드 연결 규칙 정의 (상하좌우대각선 8방향)
    relative_positions = list(itertools.product([-STEP, 0, STEP], [-STEP, 0, STEP]))
    relative_positions.remove((0, 0))

    # 3. 엣지 생성 (인접한 WALKABLE 노드끼리 연결)
    for node_id, (x, y) in walkable_nodes.items():
        for dx, dy in relative_positions:
            neighbor_x, neighbor_y = x + dx, y + dy
            neighbor_coord = (neighbor_x, neighbor_y)

            if neighbor_coord in walkable_coords_to_id:
                neighbor_id = walkable_coords_to_id[neighbor_coord]
                
                distance = math.hypot(dx, dy) # 유클리드 거리 = Weight

                # 양방향 그래프 구축
                GRAPH[node_id][neighbor_id] = distance
                GRAPH[neighbor_id][node_id] = distance

    print(f"✅ route_core: 최종 그래프 구축 완료. 총 노드 수: {len(walkable_nodes)}개")


# --- 데이터 로딩 함수 (서버 시작 시 한 번 실행) ---
def load_graph_data():
    global IS_LOADED
    if IS_LOADED:
        return
        
    try:
        # 1. 노드 데이터 로드 (nodes.json)
        with open(NODES_FILE, 'r', encoding='utf-8') as f:
            nodes_data = json.load(f)
        
        # 2. 그래프 자동 구축
        build_graph_from_nodes(nodes_data)
        
        IS_LOADED = True
        
    except FileNotFoundError as e:
        print(f"❌ route_core 오류: 필수 데이터 파일이 없습니다. ({NODES_FILE})")
        sys.exit(1)
    except Exception as e:
        print(f"❌ route_core 오류: 그래프 데이터 로딩 중 문제 발생: {e}")

# --- 외부 호출 함수: 경로 계산 ---
def calculate_path(start_name, end_name):
    """최단 경로 노드 ID를 픽셀 좌표 리스트로 변환하여 반환"""
    if not IS_LOADED:
        load_graph_data()
        
    # 노드 이름 검색 (사용자 편의를 위해 대소문자 무시 등 처리 가능)
    
    if start_name not in COORD_MAP or end_name not in COORD_MAP:
        # 노드가 그래프에 없는 경우
        return None 

    shortest_path_ids = dijkstra_shortest_path(GRAPH, start_name, end_name)

    if not shortest_path_ids:
        return None
        
    # 노드 ID 리스트를 픽셀 좌표 리스트로 변환 [[x, y], ...]
    path_coordinates = [list(COORD_MAP[node_id]) for node_id in shortest_path_ids]
    
    return path_coordinates

# 서버 시작 시 데이터 로드를 보장하기 위해 한 번 호출
# (FastAPI의 startup event에서 호출될 예정입니다.)