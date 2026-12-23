
from functools import wraps

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt
from sqlalchemy.exc import IntegrityError

from database import db
from models.mesa import Mesa


mesas_bp = Blueprint("mesas", __name__, url_prefix="/api/mesas")


def administrador_requerido(funcion):
    @wraps(funcion)
    @jwt_required()
    def decorador(*args, **kwargs):
        if get_jwt().get("rol") != "administrador":
            return jsonify({
                "mensaje": "No tienes permisos de administrador"
            }), 403

        return funcion(*args, **kwargs)

    return decorador


@mesas_bp.route("/", methods=["GET"])
@administrador_requerido
def listar_mesas():
    mesas = Mesa.query.order_by(Mesa.numero.asc()).all()

    return jsonify({
        "mesas": [mesa.to_dict() for mesa in mesas]
    }), 200


@mesas_bp.route("/", methods=["POST"])
@administrador_requerido
def crear_mesa():
    datos = request.get_json(silent=True) or {}

    numero = datos.get("numero")
    capacidad = datos.get("capacidad")
    ubicacion = datos.get("ubicacion", "")

    if (
        isinstance(numero, bool)
        or not isinstance(numero, int)
        or numero <= 0
    ):
        return jsonify({"mensaje": "Número de mesa inválido"}), 400

    if (
        isinstance(capacidad, bool)
        or not isinstance(capacidad, int)
        or capacidad <= 0
    ):
        return jsonify({"mensaje": "Capacidad inválida"}), 400

    if not isinstance(ubicacion, str) or not ubicacion.strip():
        return jsonify({"mensaje": "La ubicación es obligatoria"}), 400

    ubicacion = ubicacion.strip()

    if len(ubicacion) > 100:
        return jsonify({"mensaje": "La ubicación es demasiado larga"}), 400

    mesa = Mesa(
        numero=numero,
        capacidad=capacidad,
        ubicacion=ubicacion,
        activa=True
    )

    try:
        db.session.add(mesa)
        db.session.commit()

        return jsonify({
            "mensaje": "Mesa registrada correctamente",
            "mesa": mesa.to_dict()
        }), 201

    except IntegrityError:
        db.session.rollback()
        return jsonify({
            "mensaje": "Ya existe una mesa con ese número"
        }), 409


@mesas_bp.route("/<int:mesa_id>", methods=["PUT"])
@administrador_requerido
def actualizar_mesa(mesa_id):
    mesa = db.session.get(Mesa, mesa_id)

    if not mesa:
        return jsonify({"mensaje": "Mesa no encontrada"}), 404

    datos = request.get_json(silent=True) or {}

    if "numero" in datos:
        numero = datos["numero"]

        if (
            isinstance(numero, bool)
            or not isinstance(numero, int)
            or numero <= 0
        ):
            return jsonify({"mensaje": "Número de mesa inválido"}), 400

        mesa.numero = numero

    if "capacidad" in datos:
        capacidad = datos["capacidad"]

        if (
            isinstance(capacidad, bool)
            or not isinstance(capacidad, int)
            or capacidad <= 0
        ):
            return jsonify({"mensaje": "Capacidad inválida"}), 400

        mesa.capacidad = capacidad

    if "ubicacion" in datos:
        ubicacion = datos["ubicacion"]

        if not isinstance(ubicacion, str) or not ubicacion.strip():
            return jsonify({"mensaje": "Ubicación inválida"}), 400

        if len(ubicacion.strip()) > 100:
            return jsonify({"mensaje": "La ubicación es demasiado larga"}), 400

        mesa.ubicacion = ubicacion.strip()

    try:
        db.session.commit()

        return jsonify({
            "mensaje": "Mesa actualizada correctamente",
            "mesa": mesa.to_dict()
        }), 200

    except IntegrityError:
        db.session.rollback()
        return jsonify({
            "mensaje": "Ya existe una mesa con ese número"
        }), 409


@mesas_bp.route("/<int:mesa_id>/estado", methods=["PATCH"])
@administrador_requerido
def cambiar_estado_mesa(mesa_id):
    mesa = db.session.get(Mesa, mesa_id)

    if not mesa:
        return jsonify({"mensaje": "Mesa no encontrada"}), 404

    datos = request.get_json(silent=True) or {}
    activa = datos.get("activa")

    if not isinstance(activa, bool):
        return jsonify({
            "mensaje": "El campo activa debe ser true o false"
        }), 400

    mesa.activa = activa
    db.session.commit()

    return jsonify({
        "mensaje": "Estado de la mesa actualizado",
        "mesa": mesa.to_dict()
    }), 200
