"""HTH Calc - cotizador de renta de autos (Actividad B, PaaS en AWS Elastic Beanstalk).

App independiente del SaaS: sin login, sin base de datos y solo con datos ficticios.
Elastic Beanstalk (plataforma Python) busca el objeto WSGI llamado `application`
dentro de application.py.
"""

import logging
import sys
import time
import uuid

from flask import Flask, g, jsonify, render_template, request

# ---------------------------------------------------------------------------
# Versión visible. Para publicar v2 se cambia este valor y la regla de abajo.
# ---------------------------------------------------------------------------
APP_VERSION = "v2"

# Reglas de negocio ficticias
TARIFA_DIARIA = 2500  # MXN por día
# v2: cada día incluye cierto kilometraje; lo que pase se cobra aparte
KM_INCLUIDOS_POR_DIA = 150
RECARGO_POR_KM = 10  # MXN por km excedido
DIAS_MIN, DIAS_MAX = 1, 30
KM_MAX = 20000

application = Flask(__name__)

# Registros a stdout: Elastic Beanstalk los guarda en /var/log/web.stdout.log
logging.basicConfig(
    stream=sys.stdout,
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
log = logging.getLogger("hth-calc")


@application.before_request
def iniciar_peticion():
    g.request_id = uuid.uuid4().hex[:12]
    g.inicio = time.perf_counter()


@application.after_request
def registrar_peticion(response):
    """Registra identificador, método, ruta y estado. Nunca registra parámetros
    ni encabezados, para no guardar datos de más ni secretos."""
    duracion_ms = (time.perf_counter() - g.get("inicio", time.perf_counter())) * 1000
    log.info(
        "request_id=%s method=%s path=%s status=%s duration_ms=%.1f version=%s",
        g.get("request_id", "-"),
        request.method,
        request.path,
        response.status_code,
        duracion_ms,
        APP_VERSION,
    )
    response.headers["X-Request-ID"] = g.get("request_id", "-")
    return response


def validar(dias_txt, km_txt):
    """Devuelve (dias, km, errores). Valida todo del lado del servidor."""
    errores = []
    dias = km = None

    try:
        dias = int(str(dias_txt).strip())
        if not DIAS_MIN <= dias <= DIAS_MAX:
            errores.append(f"Los días deben estar entre {DIAS_MIN} y {DIAS_MAX}.")
    except (TypeError, ValueError):
        errores.append("Los días deben ser un número entero.")

    try:
        km = float(str(km_txt).strip())
        if km != km or km in (float("inf"), float("-inf")):  # NaN o infinito
            raise ValueError
        if km < 0:
            errores.append("El kilometraje no puede ser negativo.")
        elif km > KM_MAX:
            errores.append(f"El kilometraje no puede pasar de {KM_MAX:,} km.")
    except (TypeError, ValueError):
        errores.append("El kilometraje debe ser un número.")

    return dias, km, errores


def cotizar(dias, km):
    """Regla de negocio de v2: días x tarifa diaria + recargo por km excedido.
    (En v1 era solo días x tarifa diaria.)"""
    base = dias * TARIFA_DIARIA
    km_incluidos = dias * KM_INCLUIDOS_POR_DIA
    km_excedidos = max(0.0, km - km_incluidos)
    recargo = round(km_excedidos * RECARGO_POR_KM, 2)
    return {
        "dias": dias,
        "km": km,
        "tarifa_diaria": TARIFA_DIARIA,
        "subtotal_dias": base,
        "km_incluidos": km_incluidos,
        "km_excedidos": km_excedidos,
        "recargo_por_km": RECARGO_POR_KM,
        "recargo_km": recargo,
        "total": base + recargo,
        "version": APP_VERSION,
    }


@application.route("/", methods=["GET"])
def inicio():
    return render_template("index.html", version=APP_VERSION, tarifa=TARIFA_DIARIA,
                           km_dia=KM_INCLUIDOS_POR_DIA, recargo_km=RECARGO_POR_KM)


@application.route("/cotizar", methods=["POST"])
def cotizar_form():
    dias, km, errores = validar(request.form.get("dias"), request.form.get("km"))
    if errores:
        return (
            render_template(
                "index.html",
                version=APP_VERSION,
                tarifa=TARIFA_DIARIA,
                km_dia=KM_INCLUIDOS_POR_DIA,
                recargo_km=RECARGO_POR_KM,
                errores=errores,
                dias=request.form.get("dias", ""),
                km=request.form.get("km", ""),
            ),
            400,
        )
    resultado = cotizar(dias, km)
    return render_template(
        "index.html",
        version=APP_VERSION,
        tarifa=TARIFA_DIARIA,
        km_dia=KM_INCLUIDOS_POR_DIA,
        recargo_km=RECARGO_POR_KM,
        resultado=resultado,
        dias=dias,
        km=request.form.get("km", ""),
    )


@application.route("/api/cotizar", methods=["GET"])
def cotizar_api():
    """Misma operación en JSON, para pruebas repetibles (ej. 8 días y 1500 km)."""
    dias, km, errores = validar(request.args.get("dias"), request.args.get("km"))
    if errores:
        return jsonify({"errores": errores, "version": APP_VERSION}), 400
    return jsonify(cotizar(dias, km))


@application.route("/health", methods=["GET"])
def health():
    # Responde 200 sin revelar configuración, versión ni datos del servidor.
    return jsonify({"status": "ok"}), 200


@application.errorhandler(404)
def no_encontrado(_e):
    return jsonify({"error": "No encontrado"}), 404


@application.errorhandler(405)
def metodo_no_permitido(_e):
    return jsonify({"error": "Método no permitido"}), 405


@application.errorhandler(500)
def error_interno(_e):
    # Error controlado: no muestra trazas al usuario.
    return jsonify({"error": "Error interno"}), 500


if __name__ == "__main__":
    # Solo para probar en tu PC: python application.py
    application.run(host="127.0.0.1", port=5000, debug=False)
