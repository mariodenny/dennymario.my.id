from flask_login import LoginManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect

db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
csrf = CSRFProtect()

login_manager.login_view = "admin_auth.login"
login_manager.login_message = "Please sign in to access the administration dashboard."
login_manager.login_message_category = "warning"
login_manager.session_protection = "strong"
