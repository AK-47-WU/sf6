#!/usr/bin/env python3
"""从SF6官网抓取所有角色的帧数据并保存为JSON"""

import os
import json
import re
import time
import urllib.request
from html.parser import HTMLParser

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(SCRIPT_DIR, "frame_data")

# 角色映射: 中文名 -> URL slug
CHARACTERS = {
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

BASE_URL = "https://www.streetfighter.com/6/zh-hans/character/{slug}/frame"

HEADERS = [
    "招式", "发生", "持续", "硬直/全体", "命中", "防御",
    "取消", "伤害", "补正", "SA槽+", "SA槽(受命中)", "SA槽(受防御)",
    "Drive槽", "判定", "备注"
]


class FrameDataParser(HTMLParser):
    """解析SF6帧数据页面的HTML表格"""

    def __init__(self):
        super().__init__()
        self.in_table = False
        self.in_thead = False
        self.in_tbody = False
        self.in_tr = False
        self.in_td = False
        self.in_th = False
        self.in_span = False
        self.current_cell = ""
        self.current_row = []
        self.rows = []
        self.sections = []
        self.current_section = None
        self.current_section_rows = []
        self.vitality = ""
        self.td_colspan = 1

    def handle_starttag(self, tag, attrs):
        attrs_dict = dict(attrs)
        if tag == "table":
            self.in_table = True
        elif tag == "thead":
            self.in_thead = True
        elif tag == "tbody":
            self.in_tbody = True
        elif tag == "tr" and self.in_table:
            self.in_tr = True
            self.current_row = []
        elif tag == "td" and self.in_tr:
            self.in_td = True
            self.current_cell = ""
            self.td_colspan = int(attrs_dict.get("colspan", "1"))
        elif tag == "th" and self.in_tr:
            self.in_th = True
            self.current_cell = ""
        elif tag == "span" and (self.in_td or self.in_th):
            self.in_span = True
        elif tag == "br" and (self.in_td or self.in_th):
            self.current_cell += " "

    def handle_endtag(self, tag):
        if tag == "table":
            self.in_table = False
            self.in_thead = False
            self.in_tbody = False
            # Save last section
            if self.current_section and self.current_section_rows:
                self.sections.append({
                    "name": self.current_section,
                    "rows": self.current_section_rows
                })
        elif tag == "thead":
            self.in_thead = False
        elif tag == "tbody":
            self.in_tbody = False
        elif tag == "tr" and self.in_table:
            self.in_tr = False
            if self.current_row:
                # Detect section header rows (single cell spanning all columns)
                cleaned = [c.strip() for c in self.current_row]
                non_empty = [c for c in cleaned if c]
                if len(non_empty) == 1 and self.td_colspan > 5:
                    # This is a section header
                    if self.current_section and self.current_section_rows:
                        self.sections.append({
                            "name": self.current_section,
                            "rows": self.current_section_rows
                        })
                    self.current_section = non_empty[0]
                    self.current_section_rows = []
                elif len(cleaned) >= 5:
                    self.current_section_rows.append(cleaned)
        elif tag == "td":
            self.in_td = False
            self.current_row.append(self.current_cell.strip())
        elif tag == "th":
            self.in_th = False
            self.current_row.append(self.current_cell.strip())
        elif tag == "span":
            self.in_span = False

    def handle_data(self, data):
        if self.in_td or self.in_th:
            self.current_cell += data


class SectionDetectorParser(HTMLParser):
    """更简单的解析器，专门用于检测表格中的分区行"""

    def __init__(self):
        super().__init__()
        self.in_table = False
        self.in_tr = False
        self.in_td = False
        self.in_th = False
        self.current_cell = ""
        self.current_row_cells = []
        self.current_row_colspans = []
        self.all_rows = []
        self.vitality_text = ""
        self.found_vitality = False
        self.depth = 0

    def handle_starttag(self, tag, attrs):
        attrs_dict = dict(attrs)
        cls = attrs_dict.get("class", "")
        if tag == "table":
            self.in_table = True
            self.depth += 1
        elif tag == "tr" and self.in_table:
            self.in_tr = True
            self.current_row_cells = []
            self.current_row_colspans = []
        elif tag == "td" and self.in_tr:
            self.in_td = True
            self.current_cell = ""
            colspan = int(attrs_dict.get("colspan", "1"))
            self.current_row_colspans.append(colspan)
        elif tag == "th" and self.in_tr:
            self.in_th = True
            self.current_cell = ""
            self.current_row_colspans.append(1)
        elif tag == "br" and (self.in_td or self.in_th):
            self.current_cell += " "

    def handle_endtag(self, tag):
        if tag == "table":
            self.depth -= 1
            if self.depth <= 0:
                self.in_table = False
        elif tag == "tr" and self.in_tr:
            self.in_tr = False
            cells = [c.strip() for c in self.current_row_cells]
            colspans = self.current_row_colspans
            self.all_rows.append({"cells": cells, "colspans": colspans})
        elif tag == "td":
            self.in_td = False
            self.current_row_cells.append(self.current_cell)
        elif tag == "th":
            self.in_th = False
            self.current_row_cells.append(self.current_cell)

    def handle_data(self, data):
        if self.in_td or self.in_th:
            self.current_cell += data
        # Detect vitality value
        text = data.strip()
        if "Vitality" in text or "vitality" in text:
            self.found_vitality = True
        if self.found_vitality and re.match(r'^\d{4,5}$', text):
            self.vitality_text = text
            self.found_vitality = False


def parse_frame_page(html):
    """解析帧数据页面，返回结构化数据"""
    parser = SectionDetectorParser()
    parser.feed(html)

    sections = []
    current_section = None
    current_rows = []
    vitality = parser.vitality_text

    for row_info in parser.all_rows:
        cells = row_info["cells"]
        colspans = row_info["colspans"]
        cleaned = [c.strip() for c in cells]
        non_empty = [c for c in cleaned if c]

        # Section header: single non-empty text with large colspan
        max_colspan = max(colspans) if colspans else 1
        if len(non_empty) == 1 and (max_colspan >= 10 or len(cleaned) <= 2):
            section_name = non_empty[0]
            # Skip header rows that look like column headers
            if section_name in ("Vitality", "") or re.match(r'^\d+$', section_name):
                continue
            # Save previous section
            if current_section and current_rows:
                sections.append({"name": current_section, "rows": current_rows})
            current_section = section_name
            current_rows = []
        elif len(cleaned) >= 5 and current_section:
            # This is a data row, use first cell as move name
            move_data = {}
            if len(cleaned) >= 1:
                move_data["name"] = cleaned[0]
            if len(cleaned) >= 2:
                move_data["startup"] = cleaned[1]
            if len(cleaned) >= 3:
                move_data["active"] = cleaned[2]
            if len(cleaned) >= 4:
                move_data["recovery"] = cleaned[3]
            if len(cleaned) >= 5:
                move_data["hit"] = cleaned[4]
            if len(cleaned) >= 6:
                move_data["block"] = cleaned[5]
            if len(cleaned) >= 7:
                move_data["cancel"] = cleaned[6]
            if len(cleaned) >= 8:
                move_data["damage"] = cleaned[7]
            if len(cleaned) >= 9:
                move_data["scaling"] = cleaned[8]
            if len(cleaned) >= 14:
                move_data["type"] = cleaned[13]
            if len(cleaned) >= 15:
                move_data["notes"] = cleaned[14]
            current_rows.append(move_data)

    # Save last section
    if current_section and current_rows:
        sections.append({"name": current_section, "rows": current_rows})

    return {"vitality": vitality, "sections": sections}


def fetch_frame_data(slug):
    """抓取单个角色的帧数据"""
    url = BASE_URL.format(slug=slug)
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    })
    with urllib.request.urlopen(req, timeout=30) as response:
        return response.read().decode("utf-8")


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    total = len(CHARACTERS)
    success = 0
    failed = []

    for idx, (cn_name, slug) in enumerate(CHARACTERS.items(), 1):
        output_path = os.path.join(OUTPUT_DIR, f"{cn_name}.json")

        # Skip already fetched
        if os.path.exists(output_path) and os.path.getsize(output_path) > 10:
            try:
                with open(output_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
            except (json.JSONDecodeError, ValueError):
                data = {"sections": []}
            section_count = len(data.get("sections", []))
            move_count = sum(len(s.get("rows", [])) for s in data.get("sections", []))
            if move_count > 0:
                print(f"[{idx}/{total}] ⏭ {cn_name} (已有 {section_count} 分区, {move_count} 招式)")
                success += 1
                continue

        print(f"[{idx}/{total}] 🔄 正在抓取 {cn_name} ({slug})...", end=" ", flush=True)
        try:
            html = fetch_frame_data(slug)
            data = parse_frame_page(html)
            section_count = len(data.get("sections", []))
            move_count = sum(len(s.get("rows", [])) for s in data.get("sections", []))

            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

            print(f"✅ {section_count} 分区, {move_count} 招式")
            success += 1
            time.sleep(0.5)  # 礼貌延迟
        except Exception as e:
            print(f"❌ {e}")
            failed.append(cn_name)

    print(f"\n完成！成功 {success}/{total}")
    if failed:
        print(f"失败角色: {', '.join(failed)}")


if __name__ == "__main__":
    main()
