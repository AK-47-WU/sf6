#!/usr/bin/env python3
"""删除旧图片，从SF6官网重新下载全部角色图片"""

import os
import urllib.request

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
IMAGE_DIR = os.path.join(SCRIPT_DIR, "image")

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
    "瑜伽": "dhalsim",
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

BASE_URL = "https://www.streetfighter.com/6/assets/images/character/{slug}/{slug}.png"

def main():
    # Step 1: 删除所有旧图片（jpg文件）
    print("=== 删除旧 JPG 图片 ===")
    deleted = 0
    for fname in os.listdir(IMAGE_DIR):
        if fname.lower().endswith('.jpg') or fname.lower().endswith('.jpeg'):
            path = os.path.join(IMAGE_DIR, fname)
            os.remove(path)
            print(f"  🗑 已删除: {fname}")
            deleted += 1
    print(f"共删除 {deleted} 张旧图片\n")

    # Step 2: 下载缺失的 PNG
    print("=== 下载官网 PNG 图片 ===")
    success = 0
    fail = 0
    skip = 0
    for cn_name, slug in ALL_CHARACTERS.items():
        output_path = os.path.join(IMAGE_DIR, f"{cn_name}.png")
        if os.path.exists(output_path):
            print(f"  ⏭ 已存在: {cn_name}.png")
            skip += 1
            continue

        url = BASE_URL.format(slug=slug)
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            })
            with urllib.request.urlopen(req, timeout=30) as response:
                data = response.read()
                with open(output_path, "wb") as f:
                    f.write(data)
            size_kb = len(data) / 1024
            print(f"  ✅ 下载成功: {cn_name}.png ({size_kb:.0f}KB)")
            success += 1
        except Exception as e:
            print(f"  ❌ 下载失败: {cn_name} ({url}): {e}")
            fail += 1

    print(f"\n=== 完成 ===")
    print(f"已有: {skip}, 新下载: {success}, 失败: {fail}")
    print(f"图片总数: {len(os.listdir(IMAGE_DIR))}")

if __name__ == "__main__":
    main()
