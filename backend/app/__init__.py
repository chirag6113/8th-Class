"""SmartHealth AI backend."""
import logging
from datetime import datetime, timezone
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory
from pymongo.errors import PyMongoError
from werkzeug.exceptions import HTTPException

from .config import load_config
from .content import ContentStore, seed_database
from .db import connect, ensure_indexes

DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"


def create_app(overrides=None, db=None):
    app = Flask(__name__, static_folder=None)
    app.config.update(load_config())
    app.config.update(overrides or {})
    app.json.sort_keys = False

    app.db = db if db is not None else connect(app.config["MONGO_URI"], app.config["MONGO_DB"])
    ensure_indexes(app.db)
    seed_database(app.db)
    app.content = ContentStore(app.db)

    from .routes import admin, auth, health, public
    for module in (auth, public, health, admin):
        app.register_blueprint(module.bp, url_prefix="/api" + module.PREFIX)

    @app.before_request
    def require_same_site_header():
        # Browsers cannot add this header across sites, so it blocks forged requests.
        if request.path.startswith("/api/") and request.method not in ("GET", "HEAD", "OPTIONS"):
            if request.headers.get("X-Requested-With") != "SmartHealth":
                return jsonify(error="bad_request"), 400

    @app.after_request
    def security_headers(resp):
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        resp.headers["Permissions-Policy"] = "geolocation=(self), microphone=(self), camera=()"
        resp.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data: https://*.tile.openstreetmap.org; style-src 'self' 'unsafe-inline'; font-src 'self' data:; "
            "connect-src 'self' https://overpass-api.de https://overpass.kumi.systems https://nominatim.openstreetmap.org; frame-ancestors 'none'; base-uri 'self'; form-action 'self'")
        if request.path.startswith("/api/"):
            resp.headers["Cache-Control"] = "no-store"
        return resp

    @app.errorhandler(HTTPException)
    def http_error(e):
        codes = {404: "not_found", 405: "not_found", 413: "file_too_large"}
        return jsonify(error=codes.get(e.code, "bad_request")), e.code

    @app.errorhandler(Exception)
    def server_error(e):
        # Log what failed and where, never the request body: it may hold health details.
        logging.exception("Unhandled error on %s", request.path)
        if not isinstance(e, PyMongoError):
            try:
                app.db.events.insert_one({"path": request.path, "kind": type(e).__name__, "at": datetime.now(timezone.utc)})
            except PyMongoError:
                pass
        return jsonify(error="database_down" if isinstance(e, PyMongoError) else "server_error"), 503 if isinstance(e, PyMongoError) else 500

    @app.get("/", defaults={"path": ""})
    @app.get("/<path:path>")
    def frontend(path):
        if path.startswith("api/"):
            return jsonify(error="not_found"), 404
        if path and (DIST / path).is_file():
            return send_from_directory(DIST, path)
        if (DIST / "index.html").is_file():
            return send_from_directory(DIST, "index.html")
        return "The website has not been built yet. Run: cd frontend && npm install && npm run build", 503

    return app
