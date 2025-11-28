import json
import heapq
from collections import defaultdict
import os
import sys
import math

# --- 1. 파일 경로 설정 ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data") 
NODES_FILE = os.path.join(DATA_DIR, "nodes.json") 

# --- 2. 설정 및 전역 변수 ---
CONNECTION_RADIUS = 30  # 노드 연결 반경
IS_LOADED = False
GRAPH = defaultdict(dict)
COORD_MAP = {}

# 건물 별칭 및 입구 목록 사전 (Mapping Dictionary)
# 사용자가 입력할 수 있는 모든 이름(별칭)을 실제 nodes.json의 키값(입구들)에 매핑합니다.
BUILDING_GROUPS = {
    # [사용자 입력 이름] : [nodes.json에 있는 실제 노드 ID 리스트]
    
    # 1. 월당관 (정문, 후문 모두 포함)
    "월당관": ["월당관 정문", "월당관 후문"],
    "3관": ["월당관 정문", "월당관 후문"], # 별칭

    # 2. 일만관 (1관)
    "일만관": ["일만관"], 
    "2관": ["일만관"], # 별칭

    # 3. 승연관 (정문, 후문, 2층 문)
    "승연관": ["승연관 정문", "승연관 후문"],
    "1관": ["승연관 정문", "승연관 후문"],

    # 4. 나눔관 (정문, 후문, 자연드림 문 등)
    "나눔관": ["나눔관 정문", "나눔관 후문", "나눔관 자연드림 정문", "나눔관 자연드림 후문"],
    "5관": ["나눔관 정문", "나눔관 후문", "나눔관 자연드림 정문", "나눔관 자연드림 후문"],

    # 5. 정보과학관 (6관)
    "정보과학관": ["정보과학관 1층 문", "정보과학관 2층 문"],
    "6관": ["정보과학관 1층 문", "정보과학관 2층 문"],
    "전산관": ["정보과학관 1층 문", "정보과학관 2층 문"],

    # 6. 새천년관 (7관)
    "새천년관": ["새천년관"],
    "7관": ["새천년관"],

    # 7. 기타 건물
    "도서관": ["도서관"],
    "중앙도서관": ["도서관"],
    "8관": ["도서관"],
    "성당": ["성당"],
    "미가엘관": ["미가엘관"],
    "4관": ["미가엘관"],
    "M관": ["미가엘관"],
    "피츠버그홀": ["피츠버그홀"],
}

# --- 3. 다익스트라 알고리즘 ---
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
            # 경로 역추적
            path = []
            while current_node is not None:
                path.append(current_node)
                current_node = previous_nodes[current_node]
            return path[::-1], current_distance # 거리 정보도 함께 반환
        
        for neighbor, weight in graph.get(current_node, {}).items():
            distance = current_distance + weight
            if distance < distances[neighbor]:
                distances[neighbor] = distance
                previous_nodes[neighbor] = current_node
                heapq.heappush(pq, (distance, neighbor))
    return None, float('inf')

# --- 4. 그래프 자동 구축 ---
def build_graph_from_nodes(nodes_data):
    global GRAPH, COORD_MAP
    walkable_list = []
    
    for node_id, data in nodes_data.items():
        x, y, node_type = data[0], data[1], data[2]
        if node_type == "WALKABLE" or not node_id.startswith("Node_"):
            walkable_list.append({"id": node_id, "x": x, "y": y})
            COORD_MAP[node_id] = (x, y)
            

    for i in range(len(walkable_list)):
        node_a = walkable_list[i]
        for j in range(i + 1, len(walkable_list)):
            node_b = walkable_list[j]
            dx = node_a["x"] - node_b["x"]
            dy = node_a["y"] - node_b["y"]
            dist = math.hypot(dx, dy)
            
            if dist <= CONNECTION_RADIUS:
                GRAPH[node_a["id"]][node_b["id"]] = dist
                GRAPH[node_b["id"]][node_a["id"]] = dist


def load_graph_data():
    global IS_LOADED
    if IS_LOADED: return
    try:
        with open(NODES_FILE, 'r', encoding='utf-8') as f:
            nodes_data = json.load(f)
        build_graph_from_nodes(nodes_data)
        IS_LOADED = True
    except Exception as e:
        print(f"❌ 데이터 로딩 실패: {e}")
        sys.exit(1)

# --- 5. [핵심 기능] 이름 해석기 ---
def resolve_node_candidates(user_input):
    """
    사용자 입력(예: '1관', '월당관')을 받아서 
    실제 노드 ID 리스트(예: ['일만관'], ['월당관 정문', '월당관 후문'])로 변환
    """
    clean_input = user_input.replace(" ", "").strip() # 공백 제거 후 비교 (선택사항)
    
    # 1. 사전에 등록된 그룹 이름인지 확인
    for group_name, real_nodes in BUILDING_GROUPS.items():
        # 정확히 일치하거나, 사용자가 '월당관'이라 쳤는데 그룹키가 '월당관'인 경우
        if user_input == group_name:
            return real_nodes
    
    # 2. 사전에 없으면 nodes.json의 키값 그대로 사용 (예: "6201"이 있다면)
    if user_input in COORD_MAP:
        return [user_input]
        
    return []

# --- 6. 외부 호출 함수 (최적 경로 탐색) ---
def calculate_path(start_name, end_name):
    if not IS_LOADED:
        load_graph_data()
        
    # 1. 입력된 이름을 실제 후보군(리스트)으로 변환
    start_candidates = resolve_node_candidates(start_name)
    end_candidates = resolve_node_candidates(end_name)
    
    if not start_candidates:
        print(f"❌ '{start_name}'에 해당하는 장소를 찾을 수 없습니다.")
        return None
    if not end_candidates:
        print(f"❌ '{end_name}'에 해당하는 장소를 찾을 수 없습니다.")
        return None

    # 2. 모든 문(Start) -> 모든 문(End) 조합 중 '최단 거리' 찾기
    best_path = None
    min_dist = float('inf')
    
    for s_node in start_candidates:
        for e_node in end_candidates:
            # 같은 건물이면 스킵 (거리 0)
            if s_node == e_node: continue
            
            path_ids, dist = dijkstra_shortest_path(GRAPH, s_node, e_node)
            
            if path_ids and dist < min_dist:
                min_dist = dist
                best_path = path_ids

    # 3. 결과 반환
    if best_path:
        print(f"최적 경로 발견 거리: {min_dist:.1f}")
        return [list(COORD_MAP[node_id]) for node_id in best_path]
    else:
        print("❌ 경로를 찾을 수 없습니다.")
        return None