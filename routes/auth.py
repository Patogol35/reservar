
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import (
    create_access_token,
    jwt_required,
    get_jwt_identity
)
from sqlalchemy.exc import IntegrityError

from database import db
from models.usuario import Usuario
from models.cliente import Cliente

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.route("/registro", methods=["POST"])
def registro():
    datos = request.get_json(silent=True) or {}

    nombre = datos.get("nombre", "").strip()
    email = datos.get("email", "").strip().lower()
    password = datos.get("password", "")
    telefono = datos.get("telefono", "").strip()

    if not all([nombre, email, password, telefono]):
        return jsonify({"mensaje": "Todos los campos son obligatorios"}), 400

    if len(password) < 8:
        return jsonify({"mensaje": "La contraseña debe tener al menos 8 caracteres"}), 400

    if len(nombre) > 100 or len(email) > 150:
        return jsonify({"mensaje": "Nombre o correo demasiado largo"}), 400

    if len(telefono) > 20:
        return jsonify({"mensaje": "El teléfono es demasiado largo"}), 400

    if Usuario.query.filter_by(email=email).first():
        return jsonify({"mensaje": "El correo ya está registrado"}), 409

    usuario = Usuario(nombre=nombre, email=email, rol="cliente")
    usuario.establecer_password(password)

    try:
        db.session.add(usuario)
        db.session.flush()

        cliente = Cliente(
            usuario_id=usuario.id,
            telefono=telefono
        )

        db.session.add(cliente)
        db.session.commit()

        return jsonify({
            "mensaje": "Cliente registrado correctamente",
            "usuario": usuario.to_dict()
        }), 201

    except IntegrityError:
        db.session.rollback()
        return jsonify({
            "mensaje": "No se pudo registrar el cliente"
        }), 409

    except Exception:
        db.session.rollback()
        current_app.logger.exception("Error al registrar cliente")
        return jsonify({
            "mensaje": "Error interno al registrar el cliente"
        }), 500


@auth_bp.route("/login", methods=["POST"])
def login():
    datos = request.get_json(silent=True) or {}

    email = datos.get("email", "").strip().lower()
    password = datos.get("password", "")

    if not email or not password:
        return jsonify({"mensaje": "Correo y contraseña son obligatorios"}), 400

    usuario = Usuario.query.filter_by(email=email).first()

    if not usuario or not usuario.verificar_password(password):
        return jsonify({"mensaje": "Credenciales incorrectas"}), 401

    if not usuario.activo:
        return jsonify({"mensaje": "La cuenta está desactivada"}), 403

    token = create_access_token(
        identity=str(usuario.id),
        additional_claims={"rol": usuario.rol}
    )

    return jsonify({
        "mensaje": "Inicio de sesión exitoso",
        "access_token": token,
        "usuario": usuario.to_dict()
    }), 200


@auth_bp.route("/perfil", methods=["GET"])
@jwt_required()
def perfil():
    usuario_id = int(get_jwt_identity())

    usuario = db.session.get(Usuario, usuario_id)

    if not usuario or not usuario.activo:
        return jsonify({"mensaje": "Usuario no encontrado o inactivo"}), 404

    return jsonify({
        "usuario": usuario.to_dict()
    }), 200
