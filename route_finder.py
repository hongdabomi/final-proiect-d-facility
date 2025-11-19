#pr테스트
# route_finder.py
import json
import math
from pathlib import Path

from PIL import Image
import numpy as np
import heapq

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

NODES_PATH = DATA_DIR / "nodes.json"
MASK_PATH = DATA_DIR / "walkable_mask.jpg"

# ----- 데이터 로딩 -----
with open(NODES_PATH, "r", encoding="utf-8") as f:
    RAW_NODES = json.load(f)

# "정보과학관 2층 문"처럼 좌표가 여러 개인 경우 처리
def expand_nodes(raw_nodes):
    nodes = {}
    for name, coord in raw_nodes.items():
        if isinstance(coord[0], list):  # [[x1,y1], [x2,y2], ...]
            for idx, c in enumerate(coord, start=1):
                nodes[f"{name} {idx}"] = c
        else:
            nodes[name] = coord
    return nodes

NODES = expand_nodes(RAW_NODES)

# 마스크 이미지: 255(흰색)=통행 가능, 0(검정)=불가
MASK_IMG = Image.open(MASK_PATH).convert("L")
MASK = np.array(MASK_IMG)
H, W = MASK.shape

def in_bounds(x, y):
    return 0 <= x < W and 0 <= y < H

def is_walkable(x, y):
    if not in_bounds(x, y):
        return False
    return MASK[y, x] > 128

def find_nearest_walkable_pixel(x, y, max_radius=20):
    """
    (x, y) 주변에서 가장 가까운 흰색(통행 가능) 픽셀을 찾는다.
    max_radius 픽셀 반경 안에서 탐색. 없으면 None.
    """
    best = None
    best_dist = float("inf")

    for r in range(max_radius + 1):
        for dx in range(-r, r + 1):
            for dy in range(-r, r + 1):
                nx, ny = x + dx, y + dy
                if not in_bounds(nx, ny):
                    continue
                if is_walkable(nx, ny):
                    d = math.hypot(dx, dy)
                    if d < best_dist:
                        best_dist = d
                        best = (nx, ny)
        if best is not None:
            break

    return best


# ----- A* 알고리즘 (픽셀 단위) -----
def heuristic(a, b):
    # 유클리드 거리
    return math.hypot(a[0] - b[0], a[1] - b[1])

def astar(start, goal):
    start = (int(start[0]), int(start[1]))
    goal = (int(goal[0]), int(goal[1]))

    # 시작점 보정
    if not is_walkable(*start):
        ns = find_nearest_walkable_pixel(*start, max_radius=30)
        if ns is None:
            return None
        start = ns

    # 도착점 보정
    if not is_walkable(*goal):
        ng = find_nearest_walkable_pixel(*goal, max_radius=30)
        if ng is None:
            return None
        goal = ng


    open_set = []
    heapq.heappush(open_set, (0, start))
    came_from = {}
    g_score = {start: 0}

    directions = [
        (1, 0), (-1, 0), (0, 1), (0, -1),
        (1, 1), (1, -1), (-1, 1), (-1, -1),
    ]

    while open_set:
        _, current = heapq.heappop(open_set)

        if current == goal:
            # 경로 복원
            path = [current]
            while current in came_from:
                current = came_from[current]
                path.append(current)
            path.reverse()
            return path

        for dx, dy in directions:
            nx, ny = current[0] + dx, current[1] + dy
            if not is_walkable(nx, ny):
                continue

            neighbor = (nx, ny)
            tentative_g = g_score[current] + math.hypot(dx, dy)

            if tentative_g < g_score.get(neighbor, float("inf")):
                came_from[neighbor] = current
                g_score[neighbor] = tentative_g
                f_score = tentative_g + heuristic(neighbor, goal) 
                heapq.heappush(open_set, (f_score, neighbor))

    return None  # 경로 없음

# ----- 노드 이름으로 사용하기 위한 헬퍼 -----
def find_nearest_node_coord(name: str):
    """
    "정보과학관 2층 문"처럼 원래 이름을 넣으면
    실제 NODES dict에서 가장 가까운 분기(… 1, … 2 중 하나)를 찾아줌.
    """
    # 완전 일치 먼저
    if name in NODES:
        return NODES[name]

    # "정보과학관 2층 문" → "정보과학관 2층 문 1/2" 중 가장 가까운 거
    candidates = {k: v for k, v in NODES.items() if k.startswith(name)}
    if not candidates:
        return None

    # 일단 첫 번째 거 리턴 (원하면 더 똑똑하게)
    # 여기서는 그냥 첫 후보
    first_key = list(candidates.keys())[0]
    return candidates[first_key]

def find_route_by_names(start_name: str, end_name: str):
    start_coord = find_nearest_node_coord(start_name)
    end_coord = find_nearest_node_coord(end_name)

    if start_coord is None or end_coord is None:
        return None

    path = astar(start_coord, end_coord)
    return path
