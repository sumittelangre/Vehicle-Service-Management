from flask import Flask, flash, redirect, render_template, url_for
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFError, CSRFProtect
from sqlalchemy.exc import SQLAlchemyError

from app.utils.formatting import dmy, inr
from config import Config

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    csrf.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please log in to continue."
    login_manager.login_message_category = "warning"

    from app.routes import auth, bookings, customers, dashboard, invoices, parts, vehicles

    app.register_blueprint(auth.bp)
    app.register_blueprint(dashboard.bp)
    app.register_blueprint(customers.bp)
    app.register_blueprint(vehicles.bp)
    app.register_blueprint(parts.bp)
    app.register_blueprint(bookings.bp)
    app.register_blueprint(invoices.bp)
    app.jinja_env.filters["inr"] = inr
    app.jinja_env.filters["dmy"] = dmy

    @app.context_processor
    def inject_settings():
        return {"service_center_name": app.config["SERVICE_CENTER_NAME"]}

    register_error_handlers(app)
    return app


def register_error_handlers(app):
    def show_error(code, title, message):
        return render_template("errors/error.html", code=code, title=title, message=message), code

    @app.errorhandler(403)
    def forbidden(error):
        return show_error(403, "Access denied", "You do not have permission to open this page.")

    @app.errorhandler(404)
    def not_found(error):
        return show_error(404, "Page not found", "The page or record you asked for does not exist.")

    @app.errorhandler(CSRFError)
    def csrf_failed(error):
        flash("The form expired or was invalid. Please try again.", "warning")
        return redirect(url_for("dashboard.index"))

    @app.errorhandler(SQLAlchemyError)
    def database_error(error):
        db.session.rollback()
        app.logger.error("Database error: %s", error)
        return show_error(500, "Database error", "Something went wrong while saving or reading data. Please try again.")

    @app.errorhandler(500)
    def server_error(error):
        return show_error(500, "Something went wrong", "An unexpected error occurred. Please try again.")