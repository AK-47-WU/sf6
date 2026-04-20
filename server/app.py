#!/usr/bin/env python3
"""
街霸6角色攻略查阅器 - Web 服务
Flask 服务端，提供 API 接口和静态资源服务
"""

import os
import json
import time
from flask import Flask, jsonify, send_from_directory, render_template

# ===== 路径配置 =====
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")

app = Flask(
    __name__,
    template_folder=os.path.join(os.path.dirname(__file__), "templates"),
    static_folder=os.path.join(os.path.dirname(__file__), "static"),
)


# ===== 简易缓存 =====
_cache = {}
_CACHE_TTL = 300  # 5 分钟


def _get_cached(key, loader):
    """带 TTL 的简易缓存"""
    now = time.time()
    if key in _cache:
        data, ts = _cache[key]
        if now - ts < _CACHE_TTL:
            return data
    data = loader()
    _cache[key] = (data, now)
    return data


# ===== 数据加载 =====

def _list_characters():
    """列出 data/ 下所有角色目录名"""
    if not os.path.isdir(DATA_DIR):
        return []
    return sorted(
        d for d in os.listdir(DATA_DIR)
        if os.path.isdir(os.path.join(DATA_DIR, d))
    )


def _fix_combo_content(content):
    """修复缺失的【符号"""
    lines = content.split('\n')
    for i, line in enumerate(lines):
        stripped = line.lstrip()
        if stripped and stripped[0] != '【' and '】' in stripped:
            bracket_pos = stripped.index('】')
            candidate = stripped[:bracket_pos]
            if 1 <= len(candidate) <= 10 and not any(c in candidate for c in '+-""'):
                lines[i] = line[:len(line) - len(stripped)] + '【' + stripped
    return '\n'.join(lines)


def _read_single_combo(name):
    """读取单个角色的 combo.txt"""
    combo_path = os.path.join(DATA_DIR, name, "combo.txt")
    if not os.path.isfile(combo_path):
        return None
    with open(combo_path, "r", encoding="utf-8") as f:
        content = f.read()
    return _fix_combo_content(content)


def _load_single_frame(name):
    """读取单个角色的 frame.json"""
    frame_path = os.path.join(DATA_DIR, name, "frame.json")
    if not os.path.isfile(frame_path):
        return None
    with open(frame_path, "r", encoding="utf-8") as f:
        return json.load(f)


def _load_single_detail(name):
    """读取单个角色的 detail.json"""
    detail_path = os.path.join(DATA_DIR, name, "detail.json")
    if not os.path.isfile(detail_path):
        return None
    with open(detail_path, "r", encoding="utf-8") as f:
        return json.load(f)


def read_character_files():
    """读取所有角色攻略文件（带缓存）"""
    def _load():
        characters = {}
        for name in _list_characters():
            content = _read_single_combo(name)
            if content is not None:
                characters[name] = content
        return characters
    return _get_cached("all_combos", _load)


def load_frame_data():
    """加载所有角色的帧数据 JSON（带缓存）"""
    def _load():
        frame_data = {}
        for name in _list_characters():
            data = _load_single_frame(name)
            if data is not None:
                frame_data[name] = data
        return frame_data
    return _get_cached("all_frames", _load)


def scan_images():
    """扫描角色目录中的肖像图片（带缓存）"""
    def _load():
        image_map = {}
        for name in _list_characters():
            char_dir = os.path.join(DATA_DIR, name)
            for ext in (".png", ".jpg", ".jpeg", ".webp"):
                img_path = os.path.join(char_dir, f"portrait{ext}")
                if os.path.isfile(img_path):
                    image_map[name] = f"/images/{name}/portrait{ext}"
                    break
        return image_map
    return _get_cached("all_images", _load)


def load_detail_data():
    """加载所有角色的详细帧数据（带缓存）"""
    def _load():
        detail_data = {}
        for name in _list_characters():
            data = _load_single_detail(name)
            if data is not None:
                detail_data[name] = data
        return detail_data
    return _get_cached("all_details", _load)


# ===== 页面路由 =====

@app.route("/")
def index():
    return render_template("index.html")


# ===== 静态图片路由 =====

@app.route("/images/<name>/<filename>")
def serve_image(name, filename):
    char_dir = os.path.join(DATA_DIR, name)
    return send_from_directory(char_dir, filename)


# combo GIF 路由
@app.route("/images/<name>/gifs/<filename>")
def serve_combo_gif(name, filename):
    gif_dir = os.path.join(DATA_DIR, name, "gifs")
    return send_from_directory(gif_dir, filename)


@app.route("/images/<name>/hitbox/<filename>")
def serve_hitbox(name, filename):
    hitbox_dir = os.path.join(DATA_DIR, name, "hitbox")
    return send_from_directory(hitbox_dir, filename)


@app.route("/images/<name>/hitbox/thumb/<filename>")
def serve_hitbox_thumb(name, filename):
    thumb_dir = os.path.join(DATA_DIR, name, "hitbox", "thumb")
    return send_from_directory(thumb_dir, filename)


# ===== API 路由 =====

@app.route("/api/character-list")
def api_character_list():
    """获取角色名称列表（轻量）"""
    return jsonify(_list_characters())


@app.route("/api/characters")
def api_characters():
    """获取所有角色攻略数据"""
    return jsonify(read_character_files())


@app.route("/api/characters/<name>")
def api_character(name):
    """获取单个角色攻略"""
    content = _get_cached(f"combo_{name}", lambda: _read_single_combo(name))
    if content is not None:
        return jsonify({"name": name, "content": content})
    return jsonify({"error": "角色不存在"}), 404


@app.route("/api/frame-data")
def api_frame_data():
    """获取所有角色帧数据"""
    return jsonify(load_frame_data())


@app.route("/api/frame-data/<name>")
def api_frame_data_single(name):
    """获取单个角色帧数据"""
    data = _get_cached(f"frame_{name}", lambda: _load_single_frame(name))
    if data is not None:
        return jsonify(data)
    return jsonify({"error": "帧数据不存在"}), 404


@app.route("/api/images")
def api_images():
    """获取角色图片映射"""
    return jsonify(scan_images())


@app.route("/api/gifs/<name>")
def api_gifs(name):
    """获取角色 GIF 文件列表（排序），附带修改时间用于缓存失效"""
    gifs_dir = os.path.join(DATA_DIR, name, "gifs")
    if not os.path.isdir(gifs_dir):
        return jsonify([])
    result = []
    for f in sorted(os.listdir(gifs_dir)):
        if f.lower().endswith(".gif"):
            mtime = int(os.path.getmtime(os.path.join(gifs_dir, f)))
            result.append({"name": f, "v": mtime})
    return jsonify(result)


@app.route("/api/detail")
def api_detail():
    """获取所有角色详细帧数据"""
    return jsonify(load_detail_data())


@app.route("/api/detail/<name>")
def api_detail_single(name):
    """获取单个角色详细帧数据"""
    data = _get_cached(f"detail_{name}", lambda: _load_single_detail(name))
    if data is not None:
        return jsonify(data)
    return jsonify({"error": "详细数据不存在"}), 404


@app.route("/api/search")
def api_search():
    """服务端全局搜索：只返回匹配结果，不暴露全量数据"""
    from flask import request
    query = request.args.get("q", "").strip()
    if not query:
        return jsonify([])
    keywords = query.lower().split()
    characters = read_character_files()
    results = []
    for name, text in characters.items():
        lines = text.split("\n")
        matches = []
        for i, line in enumerate(lines):
            stripped = line.strip()
            if not stripped:
                continue
            lower = stripped.lower()
            if all(kw in lower for kw in keywords):
                matches.append(stripped)
                if len(matches) >= 30:
                    break
        if matches:
            results.append({"name": name, "matches": matches})
    return jsonify(results)


@app.route("/api/info")
def api_info():
    """获取服务信息"""
    characters = read_character_files()
    frame_data = load_frame_data()
    images = scan_images()
    return jsonify({
        "character_count": len(characters),
        "frame_data_count": len(frame_data),
        "image_count": len(images),
        "characters": sorted(characters.keys()),
    })


# ===== 启动 =====

if __name__ == "__main__":
    print("🎮 街霸6角色攻略查阅器 - Web 服务")
    print(f"📂 数据目录: {DATA_DIR}")

    chars = read_character_files()
    frames = load_frame_data()
    imgs = scan_images()
    print(f"✅ 已加载 {len(chars)} 个角色攻略，{len(frames)} 个帧数据，{len(imgs)} 张图片")
    print()
    print("🌐 服务地址: http://localhost:5000")
    print("   按 Ctrl+C 停止服务")
    print()

    app.run(host="0.0.0.0", port=5000, debug=True)
