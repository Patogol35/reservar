

from flask import Flask, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from sqlalchemy import text

from config import Config
from database import db
from routes.auth import auth_bp
from routes.mesas import mesas_bp

def create_app():

    app = Flask(__name__)

    app.config.from_object(Config)

    CORS(app)

    db.init_app(app)

    JWTManager(app)

    # Registrar rutas
    app.register_blueprint(auth_bp)
app.register_blueprint(mesas_bp)

    @app.route("/", methods=["GET"])
    def inicio():
        return jsonify({
            "mensaje": "Restaurant Reservation System API funcionando",
            "estado": "success"
        }), 200

    @app.route("/api/health", methods=["GET"])
    def health():

        try:
            db.session.execute(text("SELECT 1"))

            return jsonify({
                "mensaje": "API funcionando correctamente",
                "database": "MySQL conectado",
                "estado": "success"
            }), 200

        except Exception:
            app.logger.exception("Error de conexión con MySQL")

            return jsonify({
                "mensaje": "Error de conexión con MySQL",
                "estado": "error"
            }), 500

    return app


app = create_app()


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
