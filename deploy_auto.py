#!/usr/bin/env python3
"""
街霸6角色攻略 - 轻量自动部署脚本
从 服务器信息.txt 读取服务器凭据，使用 paramiko 自动上传部署
仅上传代码、配置和小型数据文件，跳过 hitbox/gifs/mp4/图片等大文件
"""
import os, sys, time, shutil, paramiko, stat

BASE = os.path.dirname(os.path.abspath(__file__))
REMOTE_DIR = "/opt/sf6guide"

# 需要上传的目录
INCLUDE_DIRS = ["server", "deploy"]
# 需要上传的单文件
INCLUDE_FILES = ["requirements.txt", "gunicorn.conf.py"]
# data 目录下只上传这些文件
DATA_INCLUDE = {"combo.txt", "frame.json", "detail.json"}


def read_server_info():
    """从 服务器信息.txt 读取 IP 和密码"""
    info_path = os.path.join(BASE, "服务器信息.txt")
    if not os.path.isfile(info_path):
        print("[错误] 找不到 服务器信息.txt")
        sys.exit(1)
    ip = password = None
    with open(info_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line.startswith("IP:"):
                ip = line.split(":", 1)[1].strip()
            elif line.startswith("密码:"):
                password = line.split(":", 1)[1].strip()
    if not ip or not password:
        print("[错误] 服务器信息.txt 格式不正确，需要 IP: 和 密码: 两行")
        sys.exit(1)
    return ip, "root", password


def ssh_exec(ssh, cmd, desc=""):
    """执行远程命令并打印输出"""
    if desc:
        print(f"  {desc}")
    stdin, stdout, stderr = ssh.exec_command(cmd, timeout=300)
    exit_code = stdout.channel.recv_exit_status()
    out = stdout.read().decode("utf-8", errors="replace").strip()
    err = stderr.read().decode("utf-8", errors="replace").strip()
    if out:
        for line in out.split("\n"):
            print(f"    {line}")
    if err:
        for line in err.split("\n"):
            print(f"    [stderr] {line}")
    if exit_code != 0:
        print(f"  [错误] 命令退出码 {exit_code}")
        sys.exit(1)
    return out


def sftp_upload_dir(sftp, local_dir, remote_dir, ignore=None):
    """递归上传目录"""
    count = 0
    try:
        sftp.stat(remote_dir)
    except FileNotFoundError:
        sftp.mkdir(remote_dir)
    for item in os.listdir(local_dir):
        if ignore and item in ignore:
            continue
        local_path = os.path.join(local_dir, item)
        remote_path = f"{remote_dir}/{item}"
        if os.path.isdir(local_path):
            count += sftp_upload_dir(sftp, local_path, remote_path, ignore)
        else:
            sftp.put(local_path, remote_path)
            count += 1
    return count


def main():
    ip, user, password = read_server_info()

    print("=" * 50)
    print("  街霸6攻略 - 自动部署（跳过大文件）")
    print(f"  目标: {user}@{ip}")
    print("=" * 50)

    # --- 1. SSH 连接 ---
    print("\n[1/4] 连接服务器...")
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        ssh.connect(ip, port=22, username=user, password=password, timeout=15)
    except Exception as e:
        print(f"  [错误] SSH 连接失败: {e}")
        sys.exit(1)
    print(f"  -> 已连接 {ip}")

    sftp = ssh.open_sftp()

    # 确保远程目录存在
    ssh_exec(ssh, f"mkdir -p {REMOTE_DIR}")

    # --- 2. 上传文件 ---
    print("\n[2/4] 上传文件...")
    total = 0

    # 上传代码目录
    for d in INCLUDE_DIRS:
        local = os.path.join(BASE, d)
        remote = f"{REMOTE_DIR}/{d}"
        n = sftp_upload_dir(sftp, local, remote, ignore={"__pycache__"})
        print(f"  + {d}/ ({n} 个文件)")
        total += n

    # 上传配置文件
    for f in INCLUDE_FILES:
        local = os.path.join(BASE, f)
        if os.path.isfile(local):
            sftp.put(local, f"{REMOTE_DIR}/{f}")
            print(f"  + {f}")
            total += 1

    # 上传 data 目录下的 txt/json 数据文件
    data_src = os.path.join(BASE, "data")
    data_count = 0
    ssh_exec(ssh, f"mkdir -p {REMOTE_DIR}/data")
    for char_name in sorted(os.listdir(data_src)):
        char_dir = os.path.join(data_src, char_name)
        if not os.path.isdir(char_dir):
            continue
        remote_char = f"{REMOTE_DIR}/data/{char_name}"
        ssh_exec(ssh, f"mkdir -p '{remote_char}'")
        for fname in DATA_INCLUDE:
            fpath = os.path.join(char_dir, fname)
            if os.path.isfile(fpath):
                sftp.put(fpath, f"{remote_char}/{fname}")
                data_count += 1
    print(f"  + data/ ({data_count} 个数据文件)")
    total += data_count
    print(f"  -> 共上传 {total} 个文件")

    sftp.close()

    # --- 3. 执行部署脚本 ---
    print("\n[3/4] 执行远程部署脚本...")
    ssh_exec(ssh, f"chmod +x {REMOTE_DIR}/deploy/setup.sh")
    # exec_command 阻塞等待完成，适合长命令
    stdin, stdout, stderr = ssh.exec_command(
        f"cd {REMOTE_DIR} && bash deploy/setup.sh 2>&1", timeout=600
    )
    for line in stdout:
        print(f"  {line.rstrip()}")
    exit_code = stdout.channel.recv_exit_status()
    err_out = stderr.read().decode("utf-8", errors="replace").strip()
    if err_out:
        print(f"  [stderr] {err_out}")
    if exit_code != 0:
        print(f"\n  [错误] 部署脚本退出码 {exit_code}")
        sys.exit(1)

    # --- 4. 验证服务 ---
    print("\n[4/4] 验证服务状态...")
    ssh_exec(ssh, "systemctl status sf6guide --no-pager -l", "服务状态:")
    ssh_exec(ssh, "curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:5000/api/info || echo 'API 未响应'", "API 检查:")

    ssh.close()

    print("\n" + "=" * 50)
    print("  部署完成！")
    print(f"  访问: http://{ip}")
    print("  提醒: 确保阿里云安全组已放行 80 端口")
    print("=" * 50)


if __name__ == "__main__":
    main()
