from routes.auth import auth_bp
from routes.citizen import citizen_bp
from routes.admin import admin_bp
from routes.worker import worker_bp

__all__ = ["auth_bp", "citizen_bp", "admin_bp", "worker_bp"]
