import os
import cv2
import numpy as np
from paddleocr import PaddleOCR
import ffmpeg
import imageio

# 视频路径
VIDEO_PATH = r"E:\角色攻略\data\隆\【街霸6】毒蛇版本 隆 自用备忘录 进攻+连段+压起身 无放帧易确认 p02 2025.6.4 更新 [BV1uakZYxEhA_p2].mp4"
# 输出目录
OUT_DIR = os.path.splitext(VIDEO_PATH)[0] + "_clips"
os.makedirs(OUT_DIR, exist_ok=True)

# OCR 初始化
ocr = PaddleOCR(use_angle_cls=True, lang='ch')

# 读取视频
cap = cv2.VideoCapture(VIDEO_PATH)
fps = cap.get(cv2.CAP_PROP_FPS)
total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

# 只识别画面上半部分
ret, frame = cap.read()
if not ret:
    raise RuntimeError("无法读取视频帧")
h, w, _ = frame.shape
crop_y2 = h // 2

# 采样间隔（每隔多少帧做一次OCR）
SAMPLE_STEP = int(fps // 2)  # 每0.5秒

# 记录每段的起止帧和文字
segments = []
last_text = None
start_frame = 0

cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
for i in range(0, total_frames, SAMPLE_STEP):
    cap.set(cv2.CAP_PROP_POS_FRAMES, i)
    ret, frame = cap.read()
    if not ret:
        break
    crop = frame[:crop_y2, :, :]
    result = ocr.ocr(crop, cls=True)
    # 拼接所有检测到的文字
    text = "".join([line[1][0] for line in result[0]]) if result and result[0] else ""
    text = text.strip()
    if text != last_text:
        if last_text is not None:
            segments.append((start_frame, i-1, last_text))
        start_frame = i
        last_text = text
# 最后一段
if last_text:
    segments.append((start_frame, total_frames-1, last_text))
cap.release()

# 导出每段为 GIF
for idx, (f1, f2, text) in enumerate(segments):
    t1 = f1 / fps
    t2 = f2 / fps
    out_gif = os.path.join(OUT_DIR, f"clip_{idx+1:02d}.gif")
    (
        ffmpeg
        .input(VIDEO_PATH, ss=t1, to=t2)
        .output(out_gif, vf='fps=10,scale=512:-1:flags=lanczos', loop=0)
        .overwrite_output()
        .run(quiet=True)
    )
    print(f"导出: {out_gif}  [{t1:.2f}s ~ {t2:.2f}s]  文字: {text}")

print(f"共导出 {len(segments)} 个片段，目录: {OUT_DIR}")
