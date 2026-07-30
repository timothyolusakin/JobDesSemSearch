from __future__ import annotations
import os
from flask import Flask
from interfaces.web.controllers import web_bp


def create_app() -> Flask:
    """Flask application factory."""
    template_dir = os.path.join(os.path.dirname(__file__), "templates")
    static_dir = os.path.join(os.path.dirname(__file__), "static")

    app = Flask(
        __name__,
        template_folder=template_dir,
        static_folder=static_dir
    )

    app.register_blueprint(web_bp)
    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8285))
    app.run(host="0.0.0.0", port=port, debug=False)

