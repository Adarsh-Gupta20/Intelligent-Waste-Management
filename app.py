import os
from datetime import datetime
from flask import Flask, render_template

from config import Config
from extensions import csrf, db, login_manager
from models import CollectionRequest, Dustbin, User
from routes import admin_bp, auth_bp, citizen_bp, worker_bp
from utils.priority import (
    PRIORITY_LEVELS,
    REQUEST_STATUSES,
    WASTE_CATEGORIES,
    get_priority_badge,
    get_status_badge,
)


def create_app(config_class=Config) -> Flask:
    """Application factory for the Intelligent Waste Management System."""
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)

    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(citizen_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(worker_bp)

    @app.context_processor
    def inject_template_helpers():
        return {
            "get_priority_badge": get_priority_badge,
            "get_status_badge": get_status_badge,
            "WASTE_CATEGORIES": WASTE_CATEGORIES,
            "PRIORITY_LEVELS": PRIORITY_LEVELS,
            "REQUEST_STATUSES": REQUEST_STATUSES,
            "current_year": datetime.now().year,
        }

    @app.route("/")
    def index():
        summary = {
            "total_bins": Dustbin.query.count(),
            "completed_pickups": CollectionRequest.query.filter_by(
                status="Completed"
            ).count(),
            "active_citizens": User.query.filter_by(
                role="citizen", is_active=True
            ).count(),
            "critical_bins": Dustbin.query.filter(Dustbin.fill_level >= 95).count(),
        }
        return render_template("index.html", summary=summary)

    @app.route("/about")
    def about():
        return render_template("about.html")

    @app.errorhandler(403)
    def forbidden_error(_error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found_error(_error):
        return render_template("errors/404.html"), 404

    with app.app_context():
        db.create_all()

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
