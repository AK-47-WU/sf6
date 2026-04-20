#!/usr/bin/env pwsh
# ====================================
#  街霸6角色攻略 - Windows 一键部署脚本
#  用法: 右键 -> 用 PowerShell 运行
#  或在终端: powershell -ExecutionPolicy Bypass -File deploy.ps1
# ====================================

$ErrorActionPreference = "Stop"
$SERVER_IP = "120.79.159.96"
$SERVER_USER = "root"
$REMOTE_DIR = "/opt/sf6guide"
$ARCHIVE = "sf6guide_deploy.tar.gz"

Write-Host ""
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host "  街霸6角色攻略 - 部署到服务器" -ForegroundColor Cyan
Write-Host "  目标: $SERVER_USER@$SERVER_IP" -ForegroundColor Cyan
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host ""

# ---------- 1. 打包项目文件 ----------
Write-Host "[1/4] 打包项目文件..." -ForegroundColor Yellow

Push-Location $PSScriptRoot

# 创建需要排除的模式列表
$excludePatterns = @(
    "--exclude=__pycache__",
    "--exclude=*.pyc",
    "--exclude=_*.py",
    "--exclude=*.bat",
    "--exclude=服务器信息.txt",
    "--exclude=sf6guide_deploy.tar.gz",
    "--exclude=deploy.ps1",
    "--exclude=tools",
    "--exclude=.git",
    "--exclude=_*.txt",
    "--exclude=_*.html",
    "--exclude=_*.css",
    "--exclude=_*.js"
)

# 使用 tar 打包必要文件
$tarArgs = @("-czf", $ARCHIVE) + $excludePatterns + @(
    "server",
    "data",
    "deploy",
    "requirements.txt",
    "gunicorn.conf.py"
)

Write-Host "  正在压缩..." -ForegroundColor Gray
tar @tarArgs

$archiveSize = [math]::Round((Get-Item $ARCHIVE).Length / 1MB, 1)
Write-Host "  -> 打包完成: $ARCHIVE ($archiveSize MB)" -ForegroundColor Green

# ---------- 2. 上传到服务器 ----------
Write-Host ""
Write-Host "[2/4] 上传到服务器 ($SERVER_IP)..." -ForegroundColor Yellow
Write-Host "  (需要输入服务器密码)" -ForegroundColor Gray

# 先确保远程目录存在
ssh "${SERVER_USER}@${SERVER_IP}" "mkdir -p $REMOTE_DIR"

# 上传压缩包
scp $ARCHIVE "${SERVER_USER}@${SERVER_IP}:${REMOTE_DIR}/"

if ($LASTEXITCODE -ne 0) {
    Write-Host "  [错误] 上传失败！" -ForegroundColor Red
    Pop-Location
    exit 1
}
Write-Host "  -> 上传完成" -ForegroundColor Green

# ---------- 3. 远程解压并部署 ----------
Write-Host ""
Write-Host "[3/4] 远程部署中..." -ForegroundColor Yellow

$remoteScript = @"
set -e
cd $REMOTE_DIR
echo '  -> 解压文件...'
tar -xzf $ARCHIVE --overwrite
rm -f $ARCHIVE
echo '  -> 解压完成'

# 设置执行权限
chmod +x deploy/setup.sh

# 执行部署脚本
echo '  -> 执行部署脚本...'
bash deploy/setup.sh
"@

ssh "${SERVER_USER}@${SERVER_IP}" $remoteScript

if ($LASTEXITCODE -ne 0) {
    Write-Host "  [错误] 远程部署失败！" -ForegroundColor Red
    Pop-Location
    exit 1
}

# ---------- 4. 清理本地临时文件 ----------
Write-Host ""
Write-Host "[4/4] 清理临时文件..." -ForegroundColor Yellow
Remove-Item -Force $ARCHIVE -ErrorAction SilentlyContinue
Write-Host "  -> 已清理" -ForegroundColor Green

Pop-Location

Write-Host ""
Write-Host "=====================================" -ForegroundColor Green
Write-Host "  部署完成！" -ForegroundColor Green
Write-Host "=====================================" -ForegroundColor Green
Write-Host ""
Write-Host "  访问地址: http://$SERVER_IP" -ForegroundColor Cyan
Write-Host ""
Write-Host "  提醒: 请确保阿里云安全组已放行 80 端口" -ForegroundColor Yellow
Write-Host ""
