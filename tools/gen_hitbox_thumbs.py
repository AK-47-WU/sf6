#!/usr/bin/env python3
"""
为所有角色 hitbox GIF 生成压缩版动图。
压缩版保存在 hitbox/thumb/ 目录下，文件名与原 GIF 相同。
压缩策略：缩小尺寸(max 280px宽) + 降低颜色(64色)，保留动画效果。
"""
import os
import glob
import sys
from PIL import Image

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

MAX_WIDTH = 280
COLORS = 64


def compress_gif(src, dst):
    """压缩单个 GIF：缩小尺寸 + 降低颜色数，保留动画"""
    img = Image.open(src)
    frames = []
    durations = []
    try:
        while True:
            frame = img.copy().convert('RGBA')
            if frame.width > MAX_WIDTH:
                ratio = MAX_WIDTH / frame.width
                new_size = (MAX_WIDTH, int(frame.height * ratio))
                frame = frame.resize(new_size, Image.LANCZOS)
            frames.append(frame)
            durations.append(img.info.get('duration', 50))
            img.seek(img.tell() + 1)
    except EOFError:
        pass

    if frames:
        p_frames = []
        for f in frames:
            p = f.convert('RGB').quantize(colors=COLORS, method=Image.Quantize.MEDIANCUT)
            p = p.convert('RGB').quantize(colors=COLORS)
            p_frames.append(p)
        p_frames[0].save(dst, save_all=True, append_images=p_frames[1:],
                         duration=durations, loop=0, optimize=True, disposal=2)


def generate_thumbs():
    gif_files = glob.glob(os.path.join(DATA_DIR, "*", "hitbox", "*.gif"))
    print(f"找到 {len(gif_files)} 个 GIF 文件")

    total_orig = 0
    total_thumb = 0
    count = 0
    skipped = 0

    for gif_path in gif_files:
        hitbox_dir = os.path.dirname(gif_path)
        thumb_dir = os.path.join(hitbox_dir, "thumb")
        os.makedirs(thumb_dir, exist_ok=True)

        basename = os.path.basename(gif_path)
        thumb_path = os.path.join(thumb_dir, basename)

        # Skip if thumbnail already exists and is newer than source
        if os.path.isfile(thumb_path) and os.path.getmtime(thumb_path) >= os.path.getmtime(gif_path):
            total_orig += os.path.getsize(gif_path)
            total_thumb += os.path.getsize(thumb_path)
            count += 1
            skipped += 1
            continue

        try:
            compress_gif(gif_path, thumb_path)
            gif_size = os.path.getsize(gif_path)
            thumb_size = os.path.getsize(thumb_path)
            total_orig += gif_size
            total_thumb += thumb_size
            count += 1

            if count % 20 == 0:
                char_name = os.path.basename(os.path.dirname(hitbox_dir))
                print(f"  [{count}/{len(gif_files)}] {char_name}/{basename}: "
                      f"{gif_size//1024}KB -> {thumb_size//1024}KB "
                      f"({thumb_size*100//gif_size}%)")
        except Exception as e:
            char_name = os.path.basename(os.path.dirname(hitbox_dir))
            print(f"  [ERROR] {char_name}/{basename}: {e}", file=sys.stderr)

    print(f"\n完成: {count}/{len(gif_files)} (跳过已有: {skipped})")
    print(f"原始总大小: {total_orig // 1024 // 1024}MB")
    print(f"压缩后总大小: {total_thumb // 1024 // 1024}MB")
    print(f"节省: {(total_orig - total_thumb) // 1024 // 1024}MB "
          f"({(total_orig - total_thumb) * 100 // total_orig}%)")


if __name__ == "__main__":
    generate_thumbs()
