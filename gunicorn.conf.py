# Gunicorn 生产环境配置（低内存优化 - 403MB RAM）
bind = "127.0.0.1:5000"
workers = 1
threads = 2
worker_class = "gthread"
timeout = 60
graceful_timeout = 30
max_requests = 500
max_requests_jitter = 50
accesslog = "-"
errorlog = "-"
loglevel = "info"
