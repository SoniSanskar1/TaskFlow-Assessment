from __future__ import annotations

import logging
import os
import uuid

from flask import Flask, g, jsonify, request
from werkzeug.exceptions import NotFound, HTTPException

from app.api import projects_bp, tasks_bp
from app.db import create_database
from app.models import Base
from app.observability import configure_logging
from app.services.exceptions import AppError


def create_app(test_config: dict | None = None) -> Flask:
    configure_logging(level=logging.INFO)

    app = Flask(__name__)
    app.config.from_mapping(
        DATABASE_URL=os.getenv("DATABASE_URL", "sqlite:///taskflow.db"),
        JSON_SORT_KEYS=False,
    )
    if test_config:
        app.config.update(test_config)

    db = create_database(app.config["DATABASE_URL"])
    app.extensions["db"] = db

    if app.config.get("CREATE_TABLES", False):
        Base.metadata.create_all(bind=db.engine)

    @app.before_request
    def _attach_request_context():
        g.request_id = request.headers.get("X-Request-Id") or str(uuid.uuid4())
        g.rollback_only = False
        if request.method == "OPTIONS":
            return ("", 204)
        g.db = db.SessionLocal()

    @app.after_request
    def _set_response_headers(response):
        response.headers["X-Request-Id"] = getattr(g, "request_id", "")
        # Dev-friendly CORS (Postgres-ready backend; frontend runs separately)
        response.headers.setdefault("Access-Control-Allow-Origin", "*")
        response.headers.setdefault("Access-Control-Allow-Headers", "Content-Type, X-Request-Id")
        response.headers.setdefault("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        return response

    @app.teardown_request
    def _cleanup_db(exc):
        session = getattr(g, "db", None)
        if session is None:
            return
        try:
            if exc is None and not getattr(g, "rollback_only", False):
                session.commit()
            else:
                session.rollback()
        finally:
            session.close()

    # Blueprints
    app.register_blueprint(projects_bp)
    app.register_blueprint(tasks_bp)

    # Error handling
    def _mark_rollback_only():
        g.rollback_only = True
        session = getattr(g, "db", None)
        if session is not None:
            session.rollback()

    @app.errorhandler(AppError)
    def handle_app_error(err: AppError):
        _mark_rollback_only()
        logger = logging.getLogger(__name__)
        details = dict(err.details or {})
        details.setdefault("request_id", getattr(g, "request_id", None))
        logger.warning(err.message, extra={"error_code": err.error, "details": details})
        return jsonify({"error": err.error, "message": err.message, "details": details}), err.status_code

    @app.errorhandler(NotFound)
    def handle_not_found(_: NotFound):
        err = AppError.not_found("Not found", details={"path": request.path})
        return handle_app_error(err)

    @app.errorhandler(HTTPException)
    def handle_http_exception(exc: HTTPException):
        err = AppError.validation_error(
            exc.description or "Bad request",
            details={"code": exc.code, "path": request.path},
        )
        return handle_app_error(err)

    @app.errorhandler(Exception)
    def handle_unhandled(_: Exception):
        _mark_rollback_only()
        logger = logging.getLogger(__name__)
        details = {"request_id": getattr(g, "request_id", None)}
        logger.exception("Unhandled exception", extra={"error_code": "INTERNAL_ERROR", "details": details})
        return jsonify({"error": "INTERNAL_ERROR", "message": "Unhandled server error", "details": details}), 500

    return app
