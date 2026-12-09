"""集中创建扩展实例，避免循环导入。

所有扩展都在这里实例化，但先不绑定具体应用；
在 create_app() 中调用 init_app(app) 完成绑定。这种写法是
"应用工厂 + 扩展" 模式的标准做法。
"""

from flask_login import LoginManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import CSRFProtect

db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
csrf = CSRFProtect()
