#!/usr/bin/env python3
"""从SF6官网下载缺失的角色图片"""

import os
import urllib.request

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
IMAGE_DIR = os.path.join(SCRIPT_DIR, "image")

# 完整角色映射: 中文名 -> (URL slug)
ALL_CHARACTERS = {
    "隆": "ryu",
    "卢克": "luke",
    "杰米": "jamie",
    "春丽": "chunli",
    "古烈": "guile",
    "金伯丽": "kimberly",
    "朱莉": "juri",
    "肯": "ken",
    "布兰卡": "blanka",
    "达尔西姆": "dhalsim",
    "本田": "ehonda",
    "DJ": "deejay",
    "曼侬": "manon",
    "玛丽莎": "marisa",
    "JP": "jp",
    "桑吉尔夫": "zangief",
    "莉莉": "lily",
    "嘉米": "cammy",
    "拉希德": "rashid",
    "AKI": "aki",
    "爱德": "ed",
    "豪鬼": "gouki_akuma",
    "维嘉": "vega_mbison",
    "特瑞": "terry",
    "不知火舞": "mai",
    "艾莲娜": "elena",
    "沙加特": "sagat",
    "C.Viper": "cviper",
    "亚力克斯": "alex",
}

# 已有图片的别名映射（已存在的用不同中文名的图片）
EXISTING_ALIASES = {
    "瑜伽": "达尔西姆",  # 瑜伽.jpg 对应 达尔西姆(dhalsim)
}

BASE_URL = "https://www.streetfighter.com/6/assets/images/character/{slug}/{slug}.png"

def get_existing_images():
    """获取已有图片的角色名集合"""
    names = set()
    if os.path.isdir(IMAGE_DIR):
        for fname in os.listdir(IMAGE_DIR):
            if fname.lower().endswith(('.jpg', '.jpeg', '.png', '.webp')):
                names.add(os.path.splitext(fname)[0])
    return names

def download_image(chinese_name, slug):
    """下载单个角色图片"""
    url = BASE_URL.format(slug=slug)
    output_path = os.path.join(IMAGE_DIR, f"{chinese_name}.png")
    
    if os.path.exists(output_path):
        print(f"  ⏭ 已存在: {chinese_name}.png")
        return True
    
    try:
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })
        with urllib.request.urlopen(req, timeout=30) as response:
            data = response.read()
            with open(output_path, "wb") as f:
                f.write(data)
        size_kb = len(data) / 1024
        print(f"  ✅ 下载成功: {chinese_name}.png ({size_kb:.0f}KB)")
        return True
    except Exception as e:
        print(f"  ❌ 下载失败: {chinese_name} ({url}): {e}")
        return False

def main():
    os.makedirs(IMAGE_DIR, exist_ok=True)
    existing = get_existing_images()
    
    # 计算需要下载的角色（排除已有图片和别名）
    alias_originals = set(EXISTING_ALIASES.values())
    need_download = []
    for cn_name, slug in ALL_CHARACTERS.items():
        if cn_name in existing:
            continue
        if cn_name in alias_originals:
            # 检查别名是否已有图片
            has_alias = any(alias in existing for alias, orig in EXISTING_ALIASES.items() if orig == cn_name)
            if has_alias:
                continue
        need_download.append((cn_name, slug))
    
    print(f"已有图片: {len(existing)} 张")
    print(f"需要下载: {len(need_download)} 张\n")
    
    success = 0
    for cn_name, slug in need_download:
        if download_image(cn_name, slug):
            success += 1
    
    print(f"\n完成！成功下载 {success}/{len(need_download)} 张图片")

if __name__ == "__main__":
    main()
