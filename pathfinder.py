from PIL import Image, ImageDraw
import os

def draw_path_on_map(map_path, path, save_path=None, color=(255, 0, 0)):
    try:
        # 지도 파일 확인
        if not os.path.exists(map_path):
            print(f"오류: 지도 파일이 없습니다. ({map_path})")
            return None

        img = Image.open(map_path).convert("RGB")
        draw = ImageDraw.Draw(img)

        # 경로 그리기
        if path and len(path) >= 2:
            path_tuples = [tuple(p) for p in path]
            draw.line(path_tuples, fill=color, width=5)

            # 시작/끝 점 찍기
            r = 5
            sx, sy = path_tuples[0]
            ex, ey = path_tuples[-1]
            draw.ellipse((sx-r, sy-r, sx+r, sy+r), fill="blue", outline="white")
            draw.ellipse((ex-r, ey-r, ex+r, ey+r), fill="blue", outline="white")

        if save_path:
            img.save(save_path)

        return img

    except Exception as e:
        print(f"이미지 그리기 실패: {e}")
        return None