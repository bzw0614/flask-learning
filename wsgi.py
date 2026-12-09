"""WSGI 入口：flask run 与生产服务器都会从这里加载应用。"""

from app import create_app

app = create_app()
