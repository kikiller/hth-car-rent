import logging
import os, secrets, uuid
from datetime import date, datetime, timezone
from functools import wraps

import boto3
import psycopg2, psycopg2.extras
from boto3.dynamodb.conditions import Key
from flask import (Flask, request, session, redirect, render_template_string,
                   abort, g)
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from werkzeug.security import check_password_hash
from werkzeug.middleware.proxy_fix import ProxyFix

app = Flask(__name__)
app.secret_key = os.environ["SECRET_KEY"]
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1)
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                  SESSION_COOKIE_SECURE=True)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

limiter = Limiter(get_remote_address, app=app,
                  default_limits=["200 per minute"], storage_uri="memory://")

_tabla = boto3.resource("dynamodb", region_name=os.getenv("AWS_REGION", "us-east-2")
                        ).Table(os.getenv("EVENTS_TABLE", "hth-eventos"))


def connect():
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"), dbname=os.getenv("DB_NAME", "hth"),
        user=os.getenv("DB_USER", "postgres"), password=os.environ["DB_PASSWORD"],
        sslmode=os.getenv("DB_SSLMODE", "prefer"))


def q(sql, params=(), one=False, write=False):
    con = connect()
    try:
        with con, con.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(sql, params)          # siempre parametrizado
            if write and cur.description is None:
                return cur.rowcount
            return cur.fetchone() if one else cur.fetchall()
    finally:
        con.close()


def evento(org, auto_id, tipo, uid, renta_id=None):
    item = {"pk": f"ORG#{org}#AUTO#{auto_id}",   # clave construida en el servidor
            "sk": f"TS#{datetime.now(timezone.utc).isoformat()}#{uuid.uuid4().hex[:8]}",
            "tipo": tipo, "usuario_id": uid}
    if renta_id:
        item["renta_id"] = renta_id
    try:
        _tabla.put_item(Item=item)
    except Exception:
        app.logger.exception("No se pudo registrar el evento")


def auth(*roles):
    def deco(f):
        @wraps(f)
        def w(*a, **k):
            uid = session.get("uid")
            if not uid:
                return redirect("/login")
            # org y rol salen de la BD, nunca del cliente
            u = q("SELECT id, org_id, email, rol FROM usuarios WHERE id=%s", (uid,), one=True)
            if not u:
                session.clear()
                return redirect("/login")
            if roles and u["rol"] not in roles:
                abort(403)
            g.user = u
            if request.method == "POST" and \
               not secrets.compare_digest(request.form.get("csrf", ""), session.get("csrf", "x")):
                abort(400)
            return f(*a, **k)
        return w
    return deco


@app.before_request
def asignar_id():
    g.rid = uuid.uuid4().hex[:12]          # identificador de la solicitud


@app.after_request
def log(r):
    app.logger.info("rid=%s %s %s %s uid=%s ip=%s", g.get("rid"), request.method,
                    request.path, r.status_code, session.get("uid"), request.remote_addr)
    r.headers["X-Request-ID"] = g.get("rid", "")
    return r


@app.errorhandler(500)
def error_interno(e):
    return "Error interno", 500             # sin detalles ni trazas al cliente


# ---------------------------------------------------------------- interfaz
ESTILO_TOP = """<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>HTH Car Rent</title><style>
:root{--bg:#0e0e0e;--card:#1c1c1c;--in:#0b0b0b;--line:#2a2a2a;--txt:#f2f2f2;--mut:#9a9a9a;--acc:#b01222}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--txt);
font:16px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
.wrap{max-width:960px;margin:0 auto;padding:32px 20px 48px}
h1{margin:0 0 4px;font-size:34px;font-weight:800;letter-spacing:-.5px}
h1 .r{color:var(--acc)}
.sub{color:var(--mut);margin:0 0 24px}
h3{margin:0 0 14px;font-size:18px}
.card{background:var(--card);border-radius:16px;padding:22px;margin:0 0 18px}
.top{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin:0 0 18px}
nav a{color:var(--txt);text-decoration:none;margin-left:16px;font-weight:600}
nav a:hover{color:var(--acc)}
.pill{display:inline-block;background:var(--acc);color:#fff;font-weight:700;font-size:13px;
padding:4px 12px;border-radius:999px}
.mut{color:var(--mut)}
label{display:block;font-weight:700;margin:0 0 6px}
input,select{width:100%;background:var(--in);color:var(--txt);border:1px solid var(--line);
border-radius:12px;padding:12px 14px;font-size:16px;margin:0 0 16px}
button{background:var(--acc);color:#fff;border:0;border-radius:12px;padding:12px 18px;
font-size:16px;font-weight:700;cursor:pointer}
button:hover{filter:brightness(1.15)}
.full{width:100%}
.sec{background:transparent;border:1px solid var(--line);color:var(--txt);padding:6px 12px;
font-size:14px;border-radius:10px}
.danger{background:transparent;border:1px solid var(--acc);color:var(--acc);padding:6px 12px;
font-size:14px;border-radius:10px}
table{width:100%;border-collapse:collapse}
th{color:var(--mut);font-size:12px;text-transform:uppercase;letter-spacing:.6px;text-align:left;
padding:8px 10px;border-bottom:1px solid var(--line)}
td{padding:12px 10px;border-bottom:1px solid var(--line);vertical-align:middle}
tr:last-child td{border-bottom:0}
.tw{overflow-x:auto}
.acts form{display:inline-block;margin:0 6px 0 0}
.acts select{width:auto;margin:0 6px 0 0;padding:6px 10px;font-size:14px}
.acts a{color:var(--acc);text-decoration:none;font-weight:600}
.tag{padding:3px 10px;border-radius:999px;font-size:13px;font-weight:600}
.disponible{background:#17361f;color:#6ee08f}
.rentado,.activa{background:#3a1217;color:#ff7d86}
.mantenimiento{background:#3a2e12;color:#ffd166}
.cerrada{background:#262626;color:#9a9a9a}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:0 14px}
.err{color:#ff7d86;margin:12px 0 0}
.foot{text-align:center;color:var(--mut);font-size:14px;margin-top:28px}
</style></head><body><div class="wrap">
<h1><span class="r">HTH</span> Car Rent</h1>
<p class="sub">Renta de superautos · plataforma para varias agencias</p>"""

ESTILO_BOTTOM = """<p class="foot">Datos ficticios · sin datos personales reales</p>
</div></body></html>"""


def page(tpl, **ctx):
    return ESTILO_TOP + render_template_string(tpl, **ctx) + ESTILO_BOTTOM


NAV = """<div class="top"><div><span class="pill">{{ u.rol }}</span>
<span class="mut">&nbsp;{{ u.email }}</span></div>
<nav><a href="/">Autos</a><a href="/rentas">Rentas</a><a href="/logout">Salir</a></nav></div>"""

LOGIN = """<div class="card"><form method="post">
<label>Correo</label><input name="email" type="email" required>
<label>Contraseña</label><input name="password" type="password" required>
<button class="full">Entrar</button></form>
{% if err %}<p class="err">{{ err }}</p>{% endif %}</div>"""

HOME = NAV + """<div class="card"><h3>Autos</h3><div class="tw"><table>
<tr><th>ID</th><th>Marca</th><th>Modelo</th><th>Placa</th><th>Tarifa</th><th>Estado</th><th></th></tr>
{% for a in autos %}<tr><td>{{ a.id }}</td><td>{{ a.marca }}</td><td>{{ a.modelo }}</td>
<td>{{ a.placa }}</td><td>${{ a.tarifa_dia }}</td>
<td><span class="tag {{ a.estado }}">{{ a.estado }}</span></td>
<td class="acts">
{% if u.rol in ('admin','capturista') %}<form method="post" action="/autos/{{ a.id }}/estado">
<input type="hidden" name="csrf" value="{{ csrf }}">
<select name="estado"><option>disponible</option><option>rentado</option><option>mantenimiento</option></select>
<button class="sec">Cambiar</button></form>{% endif %}
{% if u.rol == 'admin' %}<form method="post" action="/autos/{{ a.id }}/borrar">
<input type="hidden" name="csrf" value="{{ csrf }}"><button class="danger">Borrar</button></form>{% endif %}
<a href="/autos/{{ a.id }}/historial">Historial</a></td></tr>
{% else %}<tr><td colspan="7" class="mut">Sin autos todavía.</td></tr>{% endfor %}
</table></div></div>
{% if u.rol in ('admin','capturista') %}<div class="card"><h3>Nuevo auto</h3>
<form method="post" action="/autos"><input type="hidden" name="csrf" value="{{ csrf }}">
<div class="grid"><div><label>Marca</label><input name="marca" required></div>
<div><label>Modelo</label><input name="modelo" required></div>
<div><label>Placa</label><input name="placa" required></div>
<div><label>Tarifa por día</label><input name="tarifa_dia" required></div></div>
<button>Crear auto</button></form></div>{% endif %}"""

RENTAS = NAV + """<div class="card"><h3>Rentas</h3><div class="tw"><table>
<tr><th>ID</th><th>Auto</th><th>Cliente</th><th>Inicio</th><th>Fin</th><th>Estado</th><th></th></tr>
{% for r in rentas %}<tr><td>{{ r.id }}</td><td>{{ r.marca }} {{ r.modelo }} ({{ r.placa }})</td>
<td>{{ r.cliente_nombre }}</td><td>{{ r.fecha_inicio }}</td><td>{{ r.fecha_fin }}</td>
<td><span class="tag {{ r.estado }}">{{ r.estado }}</span></td>
<td class="acts">{% if u.rol in ('admin','capturista') and r.estado == 'activa' %}
<form method="post" action="/rentas/{{ r.id }}/cerrar">
<input type="hidden" name="csrf" value="{{ csrf }}"><button class="sec">Cerrar</button></form>{% endif %}</td></tr>
{% else %}<tr><td colspan="7" class="mut">Sin rentas todavía.</td></tr>{% endfor %}
</table></div></div>
{% if u.rol in ('admin','capturista') %}<div class="card"><h3>Nueva renta</h3>
<form method="post" action="/rentas"><input type="hidden" name="csrf" value="{{ csrf }}">
<label>Auto disponible</label>
<select name="auto_id">{% for a in disponibles %}
<option value="{{ a.id }}">{{ a.marca }} {{ a.modelo }} ({{ a.placa }})</option>{% endfor %}</select>
<label>Cliente</label><input name="cliente" required>
<div class="grid"><div><label>Inicio</label><input name="inicio" type="date" required></div>
<div><label>Fin</label><input name="fin" type="date" required></div></div>
<button>Crear renta</button></form></div>{% endif %}"""

HIST = NAV + """<div class="card"><h3>Historial del auto {{ aid }}</h3><div class="tw"><table>
<tr><th>Fecha</th><th>Evento</th><th>Usuario</th><th>Renta</th></tr>
{% for e in ev %}<tr><td>{{ e.sk.split('#')[1] }}</td><td>{{ e.tipo }}</td>
<td>{{ e.usuario_id }}</td><td>{{ e.renta_id or '' }}</td></tr>
{% else %}<tr><td colspan="4" class="mut">Sin eventos.</td></tr>{% endfor %}
</table></div></div>"""


# ------------------------------------------------------------------ rutas
@app.route("/login", methods=["GET", "POST"])
@limiter.limit("5 per minute", methods=["POST"])
def login():
    if request.method == "POST":
        u = q("SELECT id, password_hash FROM usuarios WHERE email=%s",
              (request.form.get("email", "")[:200],), one=True)
        if u and check_password_hash(u["password_hash"], request.form.get("password", "")):
            session.clear()
            session["uid"] = u["id"]
            session["csrf"] = secrets.token_hex(16)
            return redirect("/")
        return page(LOGIN, err="Credenciales inválidas"), 401
    return page(LOGIN)


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


@app.route("/")
@auth()
def home():
    autos = q("SELECT * FROM autos WHERE org_id=%s ORDER BY id", (g.user["org_id"],))
    return page(HOME, u=g.user, autos=autos, csrf=session["csrf"])


@app.route("/autos", methods=["POST"])
@auth("admin", "capturista")
def crear_auto():
    f = request.form
    marca, modelo, placa = (f.get(k, "").strip() for k in ("marca", "modelo", "placa"))
    try:
        tarifa = float(f.get("tarifa_dia", ""))
        assert 0 < tarifa <= 1_000_000
        assert all(0 < len(x) <= 50 for x in (marca, modelo, placa))
    except (ValueError, AssertionError):
        return "Entrada inválida", 400
    try:
        q("INSERT INTO autos(org_id,marca,modelo,placa,tarifa_dia) VALUES (%s,%s,%s,%s,%s)",
          (g.user["org_id"], marca, modelo, placa, tarifa), write=True)
    except psycopg2.errors.UniqueViolation:
        return "Placa duplicada", 409
    return redirect("/")


@app.route("/autos/<int:aid>/estado", methods=["POST"])
@auth("admin", "capturista")
def estado(aid):
    e = request.form.get("estado")
    if e not in ("disponible", "rentado", "mantenimiento"):
        return "Entrada inválida", 400
    n = q("UPDATE autos SET estado=%s WHERE id=%s AND org_id=%s",
          (e, aid, g.user["org_id"]), write=True)
    if not n:
        abort(404)                      # otra agencia o no existe
    evento(g.user["org_id"], aid, f"estado_{e}", g.user["id"])
    return redirect("/")


@app.route("/autos/<int:aid>/borrar", methods=["POST"])
@auth("admin")
def borrar(aid):
    try:
        n = q("DELETE FROM autos WHERE id=%s AND org_id=%s",
              (aid, g.user["org_id"]), write=True)
    except psycopg2.errors.ForeignKeyViolation:
        return "El auto tiene rentas y no se puede borrar", 409
    if not n:
        abort(404)
    return redirect("/")


@app.route("/autos/<int:aid>/historial")
@auth()
def historial(aid):
    org = g.user["org_id"]
    if not q("SELECT 1 FROM autos WHERE id=%s AND org_id=%s", (aid, org), one=True):
        abort(404)                      # auto de otra agencia: se rechaza antes de tocar DynamoDB
    r = _tabla.query(KeyConditionExpression=Key("pk").eq(f"ORG#{org}#AUTO#{aid}"),
                     ScanIndexForward=False)
    return page(HIST, u=g.user, aid=aid, ev=r["Items"])


@app.route("/rentas")
@auth()
def rentas():
    org = g.user["org_id"]
    r = q("""SELECT r.*, a.marca, a.modelo, a.placa FROM rentas r
             JOIN autos a ON a.id=r.auto_id
             WHERE r.org_id=%s ORDER BY r.id DESC""", (org,))
    d = q("SELECT id,marca,modelo,placa FROM autos WHERE org_id=%s AND estado='disponible'", (org,))
    return page(RENTAS, u=g.user, rentas=r, disponibles=d, csrf=session["csrf"])


@app.route("/rentas", methods=["POST"])
@auth("admin", "capturista")
def crear_renta():
    f, org = request.form, g.user["org_id"]
    try:
        aid = int(f["auto_id"])
        ini, fin = date.fromisoformat(f["inicio"]), date.fromisoformat(f["fin"])
        cli = f["cliente"].strip()
        assert fin >= ini and 0 < len(cli) <= 100
    except (KeyError, ValueError, AssertionError):
        return "Entrada inválida", 400
    con = connect()
    try:
        with con, con.cursor() as cur:
            cur.execute("UPDATE autos SET estado='rentado' "
                        "WHERE id=%s AND org_id=%s AND estado='disponible'", (aid, org))
            if cur.rowcount == 0:
                return "Auto no disponible", 409
            cur.execute("INSERT INTO rentas(org_id,auto_id,cliente_nombre,fecha_inicio,"
                        "fecha_fin,creada_por) VALUES (%s,%s,%s,%s,%s,%s) RETURNING id",
                        (org, aid, cli, ini, fin, g.user["id"]))
            rid = cur.fetchone()[0]
    finally:
        con.close()
    evento(org, aid, "renta_creada", g.user["id"], rid)
    return redirect("/rentas")


@app.route("/rentas/<int:rid>/cerrar", methods=["POST"])
@auth("admin", "capturista")
def cerrar(rid):
    org = g.user["org_id"]
    con = connect()
    try:
        with con, con.cursor() as cur:
            cur.execute("UPDATE rentas SET estado='cerrada' WHERE id=%s AND org_id=%s "
                        "AND estado='activa' RETURNING auto_id", (rid, org))
            row = cur.fetchone()
            if not row:
                abort(404)
            cur.execute("UPDATE autos SET estado='disponible' WHERE id=%s AND org_id=%s",
                        (row[0], org))
    finally:
        con.close()
    evento(org, row[0], "renta_cerrada", g.user["id"], rid)
    return redirect("/rentas")


@app.route("/health")
@limiter.exempt
def health():
    return "ok", 200