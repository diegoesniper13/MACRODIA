"""Todas las protecciones de MacroDía en un solo sitio, para que app.py siga limpio:
  1. Registro de actividad sospechosa (archivo seguridad.log)
  2. Límite de intentos de inicio de sesión y de registro (contra ataques de fuerza bruta)
  3. Protección CSRF (que otra web no pueda hacer peticiones en tu nombre)
  4. Cabeceras de seguridad (contra XSS, clickjacking, etc.)
  5. Comprobación de los datos que envía el cliente (textos, números, fechas e ids)
Es la misma seguridad que la de la app del ciclo (IZAR), adaptada a MacroDía."""

import logging                                   # para escribir avisos en un archivo
import os
import re                                        # expresiones regulares: para comprobar formatos de texto
import time                                      # para medir los minutos de bloqueo
from datetime import date                        # para comprobar que una fecha existe de verdad
from logging.handlers import RotatingFileHandler # archivo de log que no crece sin límite
from urllib.parse import urlparse                # para leer el dominio de una URL

from flask import Response, jsonify, request


# ---------------------------------------------------------------
# 1. REGISTRO DE ACTIVIDAD SOSPECHOSA
# ---------------------------------------------------------------
# Guarda en backend/seguridad.log cosas como inicios de sesión fallidos o bloqueos.
# NUNCA se guardan contraseñas: solo el usuario, la IP y qué ha pasado.
# RotatingFileHandler: cuando el archivo llega a 1 MB empieza otro (guarda 3 antiguos).
RUTA_LOG: str = os.path.join(os.path.dirname(os.path.abspath(__file__)), "seguridad.log")

registro: logging.Logger = logging.getLogger("macrodia.seguridad")
registro.setLevel(logging.INFO)
if not registro.handlers:                        # evita añadirlo dos veces si Flask recarga el módulo
    manejador: RotatingFileHandler = RotatingFileHandler(
        RUTA_LOG, maxBytes=1_000_000, backupCount=3, encoding="utf-8"
    )
    manejador.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    registro.addHandler(manejador)


def ip_cliente() -> str:
    """Devuelve la IP de quien hace la petición (en producción, detrás de un proxy, la corrige ProxyFix)."""
    return request.remote_addr or "desconocida"


def avisar(mensaje: str) -> None:
    """Escribe un aviso en seguridad.log con la IP delante."""
    registro.warning(f"[{ip_cliente()}] {mensaje}")


# ---------------------------------------------------------------
# 2. LÍMITE DE INTENTOS (contra fuerza bruta)
# ---------------------------------------------------------------
# Si alguien falla la contraseña muchas veces seguidas, se le bloquea un rato.
# Se guarda en memoria: si se reinicia el servidor, los contadores se vacían.
# Es suficiente para una app pequeña; una app grande usaría Redis o similar.
#
# _intentos = { "login:127.0.0.1:diego": [hora1, hora2, ...], ... }
_intentos: dict[str, list[float]] = {}


def _limpiar_antiguos(clave: str, ventana_segundos: int) -> list[float]:
    """Se queda solo con los intentos de esa clave que están dentro de la ventana de tiempo."""
    ahora: float = time.time()
    recientes: list[float] = [t for t in _intentos.get(clave, []) if ahora - t < ventana_segundos]
    _intentos[clave] = recientes
    return recientes


def esta_bloqueado(clave: str, maximo: int, ventana_segundos: int) -> bool:
    """True si esa clave ya ha llegado al máximo de intentos dentro de la ventana."""
    return len(_limpiar_antiguos(clave, ventana_segundos)) >= maximo


def apuntar_intento(clave: str) -> None:
    """Suma un intento (por ejemplo, un login fallido)."""
    _intentos.setdefault(clave, []).append(time.time())


def borrar_intentos(clave: str) -> None:
    """Cuando el login sale bien, se olvidan los fallos anteriores."""
    _intentos.pop(clave, None)


# Límites que usa app.py
LOGIN_MAX_FALLOS: int = 5            # 5 contraseñas mal...
LOGIN_VENTANA: int = 15 * 60         # ...en 15 minutos -> bloqueo durante esos 15 minutos
REGISTRO_MAX: int = 10               # 10 cuentas nuevas...
REGISTRO_VENTANA: int = 60 * 60      # ...por hora desde la misma IP


# ---------------------------------------------------------------
# 3. PROTECCIÓN CSRF
# ---------------------------------------------------------------
# CSRF: una web maliciosa intenta que tu navegador haga una petición a MacroDía
# (por ejemplo, borrar una comida) aprovechando que tienes la sesión abierta.
# Nos protegemos de tres formas a la vez:
#   a) la cookie de sesión es SameSite=Lax (en app.py): el navegador no la manda
#      en peticiones POST que vengan de otras webs;
#   b) solo aceptamos POST con JSON: un formulario HTML de otra web no puede enviar JSON;
#   c) si el navegador indica de qué web viene la petición (cabecera Origin),
#      tiene que ser la nuestra.
def comprobar_csrf() -> tuple[Response, int] | None:
    """Devuelve una respuesta de error si la petición parece CSRF, o None si todo está bien."""
    # Solo afecta a las peticiones que cambian datos
    if request.method not in ("POST", "PUT", "PATCH", "DELETE"):
        return None

    # b) Tiene que ser JSON (por eso todas las peticiones POST del frontend envían JSON, incluso /logout)
    if not request.is_json:
        avisar(f"CSRF: petición {request.method} {request.path} sin JSON")
        return jsonify({"error": "Formato no válido"}), 415     # 415 = "tipo de contenido no admitido"

    # c) Si hay cabecera Origin, su dominio tiene que ser el nuestro
    origen: str | None = request.headers.get("Origin")
    if origen is not None:
        dominio_origen: str = urlparse(origen).netloc
        if dominio_origen != request.host:
            avisar(f"CSRF: origen ajeno {origen} en {request.path}")
            return jsonify({"error": "Origen no permitido"}), 403   # 403 = "prohibido"

    return None                                  # todo bien: la petición sigue su camino


# ---------------------------------------------------------------
# 4. CABECERAS DE SEGURIDAD
# ---------------------------------------------------------------
# Se añaden a TODAS las respuestas. Le dicen al navegador cómo protegerse.
#
# Content-Security-Policy (CSP): de dónde puede cargar cosas la página.
#   - scripts y todo lo demás: solo de nuestro propio servidor ('self')
#   - estilos y fuentes: los nuestros y los de Google Fonts
#   Así, aunque alguien consiguiera colar un <script> en la página (XSS), el navegador no lo ejecutaría.
CSP: str = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self' https://fonts.googleapis.com; "
    "font-src 'self' https://fonts.gstatic.com; "
    "img-src 'self' data:; "
    "connect-src 'self'; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "form-action 'self'; "
    "frame-ancestors 'none'"
)


def poner_cabeceras(respuesta: Response, produccion: bool) -> Response:
    """Añade las cabeceras de seguridad a una respuesta y la devuelve."""
    respuesta.headers["Content-Security-Policy"] = CSP
    respuesta.headers["X-Content-Type-Options"] = "nosniff"        # no "adivinar" el tipo de archivo
    respuesta.headers["X-Frame-Options"] = "DENY"                  # nadie puede meter MacroDía dentro de un iframe
    respuesta.headers["Referrer-Policy"] = "same-origin"           # no contar a otras webs de dónde vienes
    respuesta.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"

    # Las respuestas de la API (JSON) tienen datos personales: que nadie las guarde en caché
    if respuesta.mimetype == "application/json":
        respuesta.headers["Cache-Control"] = "no-store"

    # HSTS: "a partir de ahora, entra siempre por HTTPS". Solo en producción, que es
    # donde hay HTTPS (en tu ordenador, con http://127.0.0.1, no tendría sentido).
    if produccion:
        respuesta.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return respuesta


# ---------------------------------------------------------------
# 5. COMPROBACIÓN DE LOS DATOS QUE ENVÍA EL CLIENTE
# ---------------------------------------------------------------
# Nunca hay que fiarse de lo que llega del navegador: se comprueba el tipo y el tamaño.
# Así se evitan errores 500 y textos enormes o raros en la base de datos.

# Nombre de usuario: de 3 a 30 letras, números, punto, guion o guion bajo.
FORMATO_USUARIO: re.Pattern = re.compile(r"[A-Za-z0-9._-]{3,30}")

# Email: algo@algo.algo, sin espacios (una comprobación sencilla, no perfecta)
FORMATO_EMAIL: re.Pattern = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")

# Fecha: AAAA-MM-DD
FORMATO_FECHA: re.Pattern = re.compile(r"\d{4}-\d{2}-\d{2}")


def es_texto(valor: object, minimo: int, maximo: int) -> bool:
    """True si es un texto (str) con una longitud entre minimo y maximo."""
    return isinstance(valor, str) and minimo <= len(valor) <= maximo


def usuario_valido(usuario: object) -> bool:
    """True si el nombre de usuario tiene el formato permitido."""
    return isinstance(usuario, str) and FORMATO_USUARIO.fullmatch(usuario) is not None


def email_valido(email: object) -> bool:
    """True si parece un email y no es demasiado largo (254 es el máximo de un email)."""
    return es_texto(email, 3, 254) and FORMATO_EMAIL.fullmatch(str(email)) is not None


def es_fecha(valor: object) -> bool:
    """True si es un texto con formato AAAA-MM-DD y además es un día que existe (no 2026-02-31)."""
    if not isinstance(valor, str) or FORMATO_FECHA.fullmatch(valor) is None:
        return False
    try:
        date.fromisoformat(valor)                # da ValueError si el día no existe
        return True
    except ValueError:
        return False


def es_id(valor: object) -> bool:
    """True si es un número entero positivo (los ids de la base de datos).
    bool se excluye porque en Python True cuenta como 1."""
    return isinstance(valor, int) and not isinstance(valor, bool) and valor > 0


def son_gramos(valor: object) -> bool:
    """True si es un número (entero o decimal) mayor que 0 y razonable (hasta 10 kg)."""
    return (isinstance(valor, (int, float)) and not isinstance(valor, bool)
            and 0 < valor <= 10000)


def es_numero(valor: object, minimo: float, maximo: float) -> bool:
    """True si es un número (entero o decimal) entre minimo y maximo, ambos incluidos."""
    return (isinstance(valor, (int, float)) and not isinstance(valor, bool)
            and minimo <= valor <= maximo)


def es_entero(valor: object, minimo: int, maximo: int) -> bool:
    """True si es un número entero entre minimo y maximo, ambos incluidos."""
    return (isinstance(valor, int) and not isinstance(valor, bool)
            and minimo <= valor <= maximo)


# Valores permitidos en el cuestionario (los mismos que entiende objetivos.calcular_objetivo)
SEXOS: tuple[str, ...] = ("hombre", "mujer")
ACTIVIDADES: tuple[str, ...] = ("sedentario", "ligero", "moderado", "alto")
OBJETIVOS: tuple[str, ...] = ("bajar", "mantener", "subir")
