#!/bin/bash
# ====================================
#  街霸6角色攻略 - 一键部署脚本
#  适用于 Ubuntu 22.04 低配服务器(512MB+)
#  使用方法:
#    1. 将项目上传到 /opt/sf6guide/
#    2. sudo bash /opt/sf6guide/deploy/setup.sh
# ====================================
set -e

APP_DIR="/opt/sf6guide"
VENV_DIR="$APP_DIR/venv"
SERVICE_NAME="sf6guide"
SWAP_SIZE="512M"
# 版本号用于静态资源缓存破坏，每次更新代码后递增
VERSION="3"

echo "====================================="
echo "  街霸6角色攻略 - 开始部署"
echo "====================================="

# ---------- 1. 系统依赖 ----------
echo "[1/9] 安装系统依赖..."
export DEBIAN_FRONTEND=noninteractive
apt-get update -y
apt-get install -y python3 python3-venv python3-pip nginx

# ---------- 2. Swap（低内存必须） ----------
echo "[2/9] 配置 Swap..."
if [ ! -f /swapfile ]; then
    fallocate -l $SWAP_SIZE /swapfile
    chmod 600 /swapfile
    mkswap /swapfile
    swapon /swapfile
    echo '/swapfile none swap sw 0 0' >> /etc/fstab
    echo "  -> 已创建 $SWAP_SIZE swap"
else
    echo "  -> Swap 已存在，跳过"
fi

# ---------- 3. Python 虚拟环境 ----------
echo "[3/9] 创建 Python 虚拟环境..."
cd "$APP_DIR"
rm -rf "$VENV_DIR"
python3 -m venv "$VENV_DIR"
"$VENV_DIR/bin/pip" install --upgrade pip -q
"$VENV_DIR/bin/pip" install -r requirements.txt -q

# ---------- 4. Gunicorn 配置（低配优化） ----------
echo "[4/9] 写入 Gunicorn 配置..."
cat > "$APP_DIR/gunicorn.conf.py" << 'GCEOF'
bind = "127.0.0.1:5000"
workers = 1
threads = 1
worker_class = "gthread"
timeout = 30
accesslog = "-"
errorlog = "-"
loglevel = "info"
GCEOF

# ---------- 5. systemd 服务 ----------
echo "[5/9] 配置 systemd 服务..."
cat > /etc/systemd/system/${SERVICE_NAME}.service << SDEOF
[Unit]
Description=SF6 Guide Web Service
After=network.target

[Service]
User=www-data
Group=www-data
WorkingDirectory=$APP_DIR
Environment="PATH=$VENV_DIR/bin"
ExecStart=$VENV_DIR/bin/gunicorn -c gunicorn.conf.py server.app:app
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
SDEOF

# ---------- 6. Nginx 配置 ----------
echo "[6/9] 配置 Nginx..."
cat > /etc/nginx/sites-available/$SERVICE_NAME << 'NGEOF'
server {
    listen 80;
    server_name _;

    # 静态文件由 Nginx 直接处理
    location /static/ {
        alias /opt/sf6guide/server/static/;
        expires 7d;
        add_header Cache-Control "public, immutable";
    }

    # 角色图片
    location /images/ {
        alias /opt/sf6guide/data/;
        expires 7d;
        add_header Cache-Control "public, immutable";
        try_files $uri =404;
    }

    # 代理到 Gunicorn
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
NGEOF

ln -sf /etc/nginx/sites-available/$SERVICE_NAME /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default

# ---------- 7. 静态文件版本号（破坏浏览器缓存） ----------
echo "[7/9] 注入静态资源版本号 v${VERSION}..."
sed -i "s|style\.css[^\"]*\"|style.css?v=${VERSION}\"|g" "$APP_DIR/server/templates/index.html"
sed -i "s|app\.js[^\"]*\"|app.js?v=${VERSION}\"|g" "$APP_DIR/server/templates/index.html"

# ---------- 8. 权限 & 启动服务 ----------
echo "[8/9] 设置权限并启动服务..."
chown -R www-data:www-data "$APP_DIR"
systemctl daemon-reload
systemctl enable $SERVICE_NAME
systemctl restart $SERVICE_NAME
nginx -t
systemctl reload nginx

# ---------- 9. 防火墙 ----------
echo "[9/9] 配置防火墙..."
ufw allow 22/tcp
ufw allow 80/tcp
ufw --force enable

echo ""
echo "====================================="
echo "  部署完成！"
echo "====================================="
echo ""
systemctl status $SERVICE_NAME --no-pager
echo ""
free -h | head -3
echo ""
echo "请访问: http://$(curl -s ifconfig.me 2>/dev/null || echo '你的公网IP')"
echo ""
echo "提醒: 请确保阿里云安全组已放行 80 端口"
