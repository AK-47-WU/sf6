#!/usr/bin/env python3
"""
从 ultimateframedata.com 抓取 SF6 详细帧数据 + 判定框图片
保存到 data/<角色>/detail.json 和 data/<角色>/hitbox/*.gif
"""

import os
import sys
import json
import time
import re
import urllib.request
import urllib.parse

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(os.path.dirname(BASE_DIR), "data")
UFD_BASE = "https://ultimateframedata.com/sf6"

# 角色名 → URL slug 映射
CHAR_MAP = {
    "隆": "ryu",
    "春丽": "chunli",
    "肯": "ken",
    "古烈": "guile",
    "豪鬼": "akuma",
    "嘉米": "cammy",
    "杰米": "jamie",
    "朱莉": "juri",
    "金伯丽": "kimberly",
    "卢克": "luke",
    "曼侬": "manon",
    "玛丽莎": "marisa",
    "本田": "ehonda",
    "布兰卡": "blanka",
    "瑜伽": "dhalsim",
    "DJ": "deejay",
    "莉莉": "lily",
    "JP": "jp",
    "桑吉尔夫": "zangief",
    "拉希德": "rashid",
    "AKI": "aki",
    "爱德": "ed",
    "维嘉": "mbison",
    "特瑞": "terry",
    "不知火舞": "mai",
    "艾莲娜": "elena",
    "沙加特": "sagat",
    "C.Viper": "cviper",
    "亚力克斯": "alex",
}

# ===== 翻译映射 =====

SECTION_TRANS = {
    "Normal Attacks": "通常技",
    "Unique Attacks": "特殊技",
    "Target Combos": "连续技",
    "Jump Attacks": "跳跃技",
    "Special Moves": "必杀技",
    "Super Arts": "超必杀",
    "Misc.": "其他",
}

TYPE_TRANS = {
    "High": "上段",
    "Mid": "中段",
    "Low": "下段",
    "Overhead": "中段(头上)",
    "Throw": "投技",
    "Unblockable": "不可防",
    "Projectile": "飞行道具",
}


def translate_type(t):
    if not t or t.strip() == "--":
        return "--"
    parts = [p.strip() for p in t.split(",")]
    return ", ".join(TYPE_TRANS.get(p, p) for p in parts)


def translate_cancel(c):
    if not c or c.strip() == "--":
        return "--"
    result = c
    for en, zh in {
        "Chain": "连打取消",
        "Special": "必杀取消",
        "Super": "超杀取消",
        "Target Combo": "连续技取消",
    }.items():
        result = result.replace(en, zh)
    return result


def fetch_page(slug):
    url = f"{UFD_BASE}/{slug}"
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    })
    return urllib.request.urlopen(req, timeout=30).read().decode("utf-8")


def extract_div_text(html, class_name):
    """提取 <div class="xxx">...</div> 中的文本"""
    m = re.search(rf'<div\s+class="{class_name}"[^>]*>(.*?)</div>', html, re.DOTALL)
    if m:
        return re.sub(r'<[^>]+>', '', m.group(1)).strip()
    return ""


def split_movecontainers(section_html):
    """用 split 方式分割 movecontainer 块，避免嵌套 div 问题"""
    marker = '<div class="movecontainer">'
    parts = section_html.split(marker)
    # 第一段是 marker 前的内容（<div class="moves"> 等），跳过
    return parts[1:] if len(parts) > 1 else []


def parse_moves_from_html(html):
    """解析页面中所有 section 和 move"""
    sections = []

    # 找所有 h2.movecategory 作为 section 分割点
    sec_pattern = r'<h2\s+class="movecategory"[^>]*>\s*(.*?)\s*</h2>'
    sec_matches = list(re.finditer(sec_pattern, html, re.DOTALL))

    for i, sm in enumerate(sec_matches):
        sec_name = re.sub(r'<[^>]+>', '', sm.group(1)).strip()
        start = sm.end()
        end = sec_matches[i + 1].start() if i + 1 < len(sec_matches) else len(html)
        section_html = html[start:end]

        move_blocks = split_movecontainers(section_html)

        moves = []
        for block in move_blocks:
            move = {}
            move["name"] = extract_div_text(block, "movename")
            move["startup"] = extract_div_text(block, "startup")
            move["total_frames"] = extract_div_text(block, "totalframes")
            move["damage"] = extract_div_text(block, "basedamage")
            raw_type = extract_div_text(block, "attacktype")
            move["attack_type"] = translate_type(raw_type)
            move["attack_type_en"] = raw_type
            raw_cancel = extract_div_text(block, "cancellable")
            move["cancellable"] = translate_cancel(raw_cancel)
            move["cancellable_en"] = raw_cancel
            move["note"] = extract_div_text(block, "notes")
            if move["note"] == "--":
                move["note"] = ""
            move["on_hit"] = extract_div_text(block, "onhit")
            move["on_block"] = extract_div_text(block, "onblock")
            move["active"] = extract_div_text(block, "activeframes")
            move["recovery"] = extract_div_text(block, "recovery")

            # 判定框图片 - 从 hitbox div 内提取
            img_match = re.search(
                r'<div\s+class="hitbox">\s*<a[^>]*>\s*<img[^>]+src="([^"]+)"',
                block, re.DOTALL
            )
            if img_match:
                move["hitbox_img_url"] = img_match.group(1)
            else:
                move["hitbox_img_url"] = ""

            if move["name"]:
                moves.append(move)

        if moves:
            translated = SECTION_TRANS.get(sec_name, sec_name)
            sections.append({
                "name": translated,
                "name_en": sec_name,
                "moves": moves,
            })

    return sections


def download_hitbox_images(char_name, slug, sections):
    """下载角色的所有判定框图片"""
    hitbox_dir = os.path.join(DATA_DIR, char_name, "hitbox")
    os.makedirs(hitbox_dir, exist_ok=True)

    downloaded = 0
    for sec in sections:
        for move in sec.get("moves", []):
            rel_url = move.get("hitbox_img_url", "")
            if not rel_url:
                move["hitbox_img"] = ""
                continue

            # 构建完整 URL
            if rel_url.startswith("http"):
                full_url = rel_url
            else:
                full_url = f"{UFD_BASE}/{rel_url}"

            # 文件名直接用原始文件名
            filename = os.path.basename(urllib.parse.urlparse(rel_url).path)
            filepath = os.path.join(hitbox_dir, filename)
            move["hitbox_img"] = f"hitbox/{filename}"

            if os.path.isfile(filepath):
                continue

            try:
                req = urllib.request.Request(full_url, headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
                })
                data = urllib.request.urlopen(req, timeout=5).read()
                with open(filepath, "wb") as f:
                    f.write(data)
                downloaded += 1
            except Exception as e:
                print(f"    ⚠️ 图片下载失败: {move['name']} ({full_url}) - {e}")
                move["hitbox_img"] = ""

    return downloaded


def process_character(char_name, slug):
    print(f"\n{'='*50}")
    print(f"  {char_name} ({slug})")
    print(f"{'='*50}")

    print(f"  📥 下载页面...")
    try:
        html = fetch_page(slug)
        print(f"  ✅ 页面大小: {len(html)} bytes")
    except Exception as e:
        print(f"  ❌ 下载失败: {e}")
        return False

    print(f"  🔍 解析数据...")
    sections = parse_moves_from_html(html)
    total_moves = sum(len(s["moves"]) for s in sections)
    print(f"  ✅ {len(sections)} 个分区, {total_moves} 个招式")
    for sec in sections:
        print(f"    📋 {sec['name']} ({len(sec['moves'])} 招)")

    print(f"  🖼️ 下载判定框图片...")
    img_count = download_hitbox_images(char_name, slug, sections)
    print(f"  ✅ 新下载 {img_count} 张图片")

    # 清理临时字段
    for sec in sections:
        for move in sec["moves"]:
            move.pop("hitbox_img_url", None)

    detail_data = {
        "character": char_name,
        "slug": slug,
        "source": "ultimateframedata.com",
        "sections": sections,
    }

    detail_path = os.path.join(DATA_DIR, char_name, "detail.json")
    os.makedirs(os.path.dirname(detail_path), exist_ok=True)
    with open(detail_path, "w", encoding="utf-8") as f:
        json.dump(detail_data, f, ensure_ascii=False, indent=2)
    print(f"  💾 已保存: detail.json")

    return True


def main():
    print("🎮 街霸6 详细帧数据爬虫")
    print(f"📂 数据目录: {DATA_DIR}")
    print(f"🌐 数据源: ultimateframedata.com")
    print()

    # --skip-existing: 跳过已有 detail.json 的角色
    skip_existing = "--skip-existing" in sys.argv
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    targets = args if args else list(CHAR_MAP.keys())

    success = 0
    skipped = 0
    for char_name in targets:
        if char_name not in CHAR_MAP:
            print(f"⚠️ 未知角色: {char_name}")
            continue
        if skip_existing and os.path.isfile(os.path.join(DATA_DIR, char_name, "detail.json")):
            print(f"  ⏭️ 跳过 {char_name} (已有 detail.json)")
            skipped += 1
            continue
        slug = CHAR_MAP[char_name]
        if process_character(char_name, slug):
            success += 1
        time.sleep(1)

    print(f"\n{'='*50}")
    print(f"✅ 完成！成功处理 {success}/{len(targets)} 个角色 (跳过 {skipped})")


if __name__ == "__main__":
    main()
