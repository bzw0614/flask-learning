# Flask CLI 会自动读取本文件（依赖 python-dotenv）
# 等价于每次执行 flask 命令前设置 FLASK_APP=wsgi:app、FLASK_DEBUG=1
FLASK_APP=wsgi:app
FLASK_DEBUG=1
