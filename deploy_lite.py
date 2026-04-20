#!/usr/bin/env python3
"""
街霸6角色攻略 - 轻量部署脚本
仅上传代码、配置和小型数据文件，跳过 hitbox/gifs/mp4/图片等大文件
"""
import subprocess, sys, os, tempfile, shutil

SERVER = "120.79.159.96"
USER = "root"
REMOTE_DIR = "/opt/sf6guide"
BASE = os.path.dirname(os.path.abspath(__file__))

# 需要上传的目录/文件（相对于项目根目录）
INCLUDE_DIRS = ["server", "deploy"]
INCLUDE_FILES = ["requirements.txt", "gunicorn.conf.py"]

# data 目录下只上传这些文件名
DATA_INCLUDE = {"combo.txt", "frame.json", "detail.json"}

def run(cmd, **kw):
    print(f"  $ {cmd}")
    r = subprocess.run(cmd, shell=True, **kw)
    if r.returncode != 0:
        print(f"  [错误] 返回码 {r.returncode}")
        sys.exit(1)

def main():
    print("=" * 50)
    print("  街霸6攻略 - 轻量部署（跳过大文件）")
    print(f"  目标: {USER}@{SERVER}")
    print("=" * 50)

    # --- 1. 构建临时打包目录 ---
    print("\n[1/4] 准备打包文件...")
    staging = os.path.join(BASE, "_deploy_staging")
    if os.path.exists(staging):
        # Windows 权限问题处理
        for root, dirs, files in os.walk(staging):
            for f in files:
                fp = os.path.join(root, f)
                try:
                    os.chmod(fp, 0o777)
                    os.remove(fp)
                except Exception:
                    pass
        shutil.rmtree(staging, ignore_errors=True)
    os.makedirs(staging, exist_ok=True)

    # 复制代码目录
    for d in INCLUDE_DIRS:
        src = os.path.join(BASE, d)
        dst = os.path.join(staging, d)
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns(
            "__pycache__", "*.pyc"))
        print(f"  + {d}/")

    # 复制配置文件
    for f in INCLUDE_FILES:
        src = os.path.join(BASE, f)
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(staging, f))
            print(f"  + {f}")

    # 复制 data 目录下的小文件
    data_src = os.path.join(BASE, "data")
    data_dst = os.path.join(staging, "data")
    count = 0
    for char_name in sorted(os.listdir(data_src)):
        char_dir = os.path.join(data_src, char_name)
        if not os.path.isdir(char_dir):
            continue
        char_dst = os.path.join(data_dst, char_name)
        os.makedirs(char_dst, exist_ok=True)
        for fname in DATA_INCLUDE:
            fpath = os.path.join(char_dir, fname)
            if os.path.isfile(fpath):
                shutil.copy2(fpath, os.path.join(char_dst, fname))
                count += 1
    print(f"  + data/ ({count} 个文本/JSON文件)")

    # --- 2. 打包 ---
    print("\n[2/4] 打包...")
    archive = os.path.join(BASE, "sf6guide_lite.tar.gz")
    run(f'tar -czf "{archive}" -C "{staging}" .')
    size_kb = os.path.getsize(archive) / 1024
    print(f"  -> {size_kb:.0f} KB")

    # 清理临时目录
    shutil.rmtree(staging, ignore_errors=True)

    # --- 3. 上传 ---
    print(f"\n[3/4] 上传到 {SERVER}...")
    print("  (需要输入密码)")
    run(f'ssh {USER}@{SERVER} "mkdir -p {REMOTE_DIR}"')
    run(f'scp "{archive}" {USER}@{SERVER}:{REMOTE_DIR}/')

    # --- 4. 远程部署 ---
    print("\n[4/4] 远程部署...")
    remote_cmds = f"""
set -e
cd {REMOTE_DIR}
echo '解压文件...'
tar -xzf sf6guide_lite.tar.gz --overwrite
rm -f sf6guide_lite.tar.gz
chmod +x deploy/setup.sh
echo '执行部署脚本...'
bash deploy/setup.sh
"""
    run(f'ssh {USER}@{SERVER} "{remote_cmds}"')

    # 清理本地包
    os.remove(archive)

    print("\n" + "=" * 50)
    print("  部署完成！")
    print(f"  访问: http://{SERVER}")
    print("  提醒: 确保阿里云安全组已放行 80 端口")
    print("=" * 50)

if __name__ == "__main__":
    main()
