
import json
import heapq
import math
from PIL import Image, ImageDraw


# ---------------------------------------------------------
# 1) JSON 로드
# ---------------------------------------------------------
def load_nodes_json(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    nodes = {}
    for k, v in data.items():
        x, y = int(v[0]), int(v[1])
        nodes[k] = (x, y)
    return nodes


def nodes_to_walkable_set(nodes):
    return set(nodes.values())


# ---------------------------------------------------------
# 2) 가까운 노드 찾기
# ---------------------------------------------------------
def nearest_node(walkable, p):
    px, py = p
    best = None
    best_d = float("inf")
    for (x, y) in walkable:
        d = (x - px)**2 + (y - py)**2
        if d < best_d:
            best_d = d
            best = (x, y)
    return best


# ---------------------------------------------------------
# 3) A* 최단 경로
# ---------------------------------------------------------
def astar_path(walkable, start, goal, step=20, allow_diag=True):

    if start not in walkable:
        start = nearest_node(walkable, start)
    if goal not in walkable:
        goal = nearest_node(walkable, goal)

    directions = [
        ( step, 0), (-step, 0),
        (0,  step), (0, -step)
    ]
    if allow_diag:
        directions += [
            ( step,  step), ( step, -step),
            (-step,  step), (-step, -step)
        ]

    def heuristic(a, b):
        return math.hypot(a[0]-b[0], a[1]-b[1])

    g = {start: 0}
    f = {start: heuristic(start, goal)}
    prev = {}

    pq = [(f[start], start)]

    while pq:
        _, cur = heapq.heappop(pq)

        if cur == goal:
            path = []
            node = goal
            while node != start:
                path.append(node)
                node = prev[node]
            path.append(start)
            path.reverse()
            return path

        cx, cy = cur
        cur_g = g[cur]

        for dx, dy in directions:
            nxt = (cx + dx, cy + dy)
            if nxt not in walkable:
                continue

            w = math.hypot(dx, dy)
            tentative_g = cur_g + w

            if nxt not in g or tentative_g < g[nxt]:
                prev[nxt] = cur
                g[nxt] = tentative_g
                f[nxt] = tentative_g + heuristic(nxt, goal)
                heapq.heappush(pq, (f[nxt], nxt))

    return None


# ---------------------------------------------------------
# 4) 이미지 위에 경로 그리기
# ---------------------------------------------------------
def draw_path_on_map(map_path, path, save_path="result_path.jpg", color=(255,0,0)):
    img = Image.open(map_path).convert("RGB")
    draw = ImageDraw.Draw(img)

    if len(path) >= 2:
        for i in range(len(path)-1):
            x1, y1 = path[i]
            x2, y2 = path[i+1]
            draw.line((x1, y1, x2, y2), fill=color, width=5)

    img.save(save_path)
    print(f"경로가 그려진 이미지 저장 완료: {save_path}")
    return img


# ---------------------------------------------------------
# 5) 실행 예시
# ---------------------------------------------------------
if __name__ == "__main__":
    nodes = load_nodes_json("data/nodes.json")
    walkable = nodes_to_walkable_set(nodes)

    start = (0, 0)         # 원하는 좌표로 넣기
    goal = (400, 800)

    print("경로 계산 중...")
    path = astar_path(walkable, start, goal)

    if path is None:
        print("경로 없음!")
    else:
        print("경로 길이:", len(path))
        print("경로 미리보기:", path[:10], "...")

        draw_path_on_map("data/map.jpg", path, "route_output.jpg")
