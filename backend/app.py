"""Servidor Flask de MacroDía: rutas que reciben las peticiones del navegador.
Cada ruta comprueba la sesión y los datos, usa bd.py (base de datos) y comidas.py (cálculos),
y responde en JSON. Las protecciones generales están en seguridad.py."""

# ---------------------------------------------------------------
# IMPORTACIONES
# ---------------------------------------------------------------
import os
from datetime import timedelta                   # para decir cuánto dura la sesión
# Flask: crear la app, leer lo que envía el navegador (request), responder en JSON (jsonify),
# guardar quién ha iniciado sesión (session), redirigir (redirect) y el tipo de las respuestas (Response)
from flask import Flask, Response, jsonify, redirect, request, session
# Lee las variables del archivo .env (como la SECRET_KEY)
from dotenv import load_dotenv
# Para saber la IP real y si llegó por HTTPS cuando la app está detrás de un servidor (producción)
from werkzeug.middleware.proxy_fix import ProxyFix
# Tipo de respuesta que devuelve redirect()
from werkzeug.wrappers import Response as RespuestaWerkzeug

# Nuestros módulos. Se usan siempre con su nombre delante (bd.algo, comidas.algo...)
# para que se vea a simple vista de qué archivo viene cada función.
import bd                                        # todo lo que habla con la base de datos
import comidas                                   # cálculos de macros (macros_ingrediente, macros_totales)
import objetivos                                 # cálculo de los objetivos diarios (calcular_objetivo)
import seguridad                                 # protecciones: CSRF, cabeceras, límites de intentos, log


# ---------------------------------------------------------------
# CONFIGURACIÓN
# ---------------------------------------------------------------
# Carpeta en la que está este archivo (MACRODIA/backend)
CARPETA: str = os.path.dirname(os.path.abspath(__file__))

# Ruta al .env, que está en la misma carpeta que app.py
RUTA_ENV: str = os.path.join(CARPETA, ".env")

# Carga las variables del .env (tiene que ir antes de leerlas con os.environ)
load_dotenv(RUTA_ENV)

# Carpeta del frontend (MACRODIA/frontend): sube a MACRODIA con ".." y entra en frontend
CARPETA_FRONTEND: str = os.path.join(CARPETA, "..", "frontend")

# Crea la aplicación de Flask.
# static_folder: Flask sirve también las páginas, el CSS y el JS del frontend.
# static_url_path="": se sirven sin prefijo (frontend/login.html queda en /login.html).
# Así la página y la API están en el mismo sitio y la cookie de sesión funciona sin CORS.
app: Flask = Flask(__name__, static_folder=CARPETA_FRONTEND, static_url_path="")

# La clave secreta sirve para firmar la cookie de sesión. Sin ella, cualquiera podría falsificarla.
# Se lee del .env, que no se sube a Git. Si falta, el servidor no arranca (a propósito).
# Se guarda primero en una variable de tipo str: app.secret_key puede ser str, bytes o None,
# y VS Code marcaría como error hacer len() de algo que podría ser None.
clave_secreta: str = os.environ["SECRET_KEY"]

# Una clave corta se podría adivinar probando: exigimos al menos 32 caracteres.
if len(clave_secreta) < 32:
    raise RuntimeError("SECRET_KEY es demasiado corta: usa al menos 32 caracteres aleatorios")
app.secret_key = clave_secreta

# ENTORNO=produccion en el .env solo si algún día la subes a un servidor de verdad.
# En tu ordenador no hace falta ponerlo.
PRODUCCION: bool = os.environ.get("ENTORNO") == "produccion"

# Modo debug: SOLO si lo pides con FLASK_DEBUG=1 en el .env, y NUNCA en producción
# (el modo debug enseña el código y deja ejecutar Python desde el navegador si hay un error).
DEBUG: bool = os.environ.get("FLASK_DEBUG") == "1" and not PRODUCCION

# --- Cookie de sesión segura ---
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,      # JavaScript no puede leer la cookie (aunque hubiera XSS)
    SESSION_COOKIE_SAMESITE="Lax",     # el navegador no la manda en POST que vengan de otras webs (CSRF)
    SESSION_COOKIE_SECURE=PRODUCCION,  # en producción, la cookie solo viaja por HTTPS
    # La sesión dura 30 días desde la última vez que usas la app: cada petición la renueva,
    # así que solo tendrás que volver a iniciar sesión si pasas 30 días sin abrirla.
    PERMANENT_SESSION_LIFETIME=timedelta(days=30),
    MAX_CONTENT_LENGTH=16 * 1024,      # peticiones de 16 KB como mucho (nuestros JSON ocupan muy poco)
)

# En producción la app estaría detrás de un servidor (Nginx, etc.) que hace el HTTPS.
# ProxyFix lee las cabeceras que ese servidor añade para saber la IP real y si llegó por HTTPS.
if PRODUCCION:
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)  # type: ignore[method-assign]

# CORS: NO lo activamos. El frontend lo servirá este mismo servidor, así que no hace falta,
# y sin CORS ninguna otra web puede leer las respuestas de nuestra API.


# ---------------------------------------------------------------
# PROTECCIONES QUE SE APLICAN A TODAS LAS PETICIONES
# ---------------------------------------------------------------
@app.before_request
def antes_de_cada_peticion() -> RespuestaWerkzeug | tuple[Response, int] | None:
    """Se ejecuta ANTES de cada ruta. Si devuelve algo, la ruta no llega a ejecutarse."""
    # 1. Forzar HTTPS en producción: si alguien entra por http://, lo mandamos a https://
    if PRODUCCION and not request.is_secure:
        return redirect(request.url.replace("http://", "https://", 1), code=301)

    # 2. Protección CSRF (ver seguridad.py)
    return seguridad.comprobar_csrf()


@app.after_request
def despues_de_cada_peticion(respuesta: Response) -> Response:
    """Se ejecuta DESPUÉS de cada ruta, justo antes de enviar la respuesta: añade las cabeceras de seguridad."""
    return seguridad.poner_cabeceras(respuesta, PRODUCCION)


# Errores en JSON, para que el JavaScript pueda leerlos y no se vea una página de error
@app.errorhandler(413)
def demasiado_grande(error: Exception) -> tuple[Response, int]:
    """La petición supera MAX_CONTENT_LENGTH."""
    seguridad.avisar(f"Petición demasiado grande en {request.path}")
    return jsonify({"error": "Petición demasiado grande"}), 413


@app.errorhandler(404)
def no_encontrado(error: Exception) -> tuple[Response, int]:
    """La dirección no existe."""
    return jsonify({"error": "No encontrado"}), 404


@app.errorhandler(500)
def error_interno(error: Exception) -> tuple[Response, int]:
    """Error inesperado: al usuario no le enseñamos detalles (podrían dar pistas a un atacante);
    los detalles quedan en la terminal."""
    return jsonify({"error": "Error interno del servidor"}), 500


# ---------------------------------------------------------------
# PÁGINA DE INICIO
# ---------------------------------------------------------------
@app.route("/")
def inicio() -> Response:
    """Al abrir la app (http://127.0.0.1:5000/) se muestra frontend/index.html,
    que decide si llevarte al login, al cuestionario o a la pantalla principal."""
    return app.send_static_file("index.html")


# ---------------------------------------------------------------
# USUARIOS
# ---------------------------------------------------------------
@app.route("/login", methods=["POST"])
def login() -> tuple[Response, int]:
    """Inicia sesión. Recibe un JSON con usuario y contrasena, por ejemplo:
    {"usuario": "diego", "contrasena": "12345678"}
    Si son correctos, guarda el id del usuario en la sesión durante 30 días."""
    # Lee el JSON de la petición (silent=True: si no hay JSON, devuelve None en vez de dar error)
    datos: dict | None = request.get_json(silent=True)
    if datos is None:
        # 400: no ha llegado ningún JSON
        return jsonify({"error": "faltan datos"}), 400

    # Saca los datos del JSON; si falta alguna clave, responde con error
    try:
        usuario: str = datos["usuario"]
        contrasena: str = datos["contrasena"]
    except (KeyError, TypeError):
        # 400: la petición está mal hecha
        return jsonify({"error": "faltan datos"}), 400

    # Tienen que ser textos de tamaño razonable
    if not seguridad.es_texto(usuario, 1, 30) or not seguridad.es_texto(contrasena, 1, 128):
        return jsonify({"error": "usuario o contraseña incorrecta"}), 401

    # Límite contra fuerza bruta: 5 fallos en 15 minutos para ese usuario desde esa IP -> bloqueo
    clave_limite: str = f"login:{seguridad.ip_cliente()}:{usuario}"
    if seguridad.esta_bloqueado(clave_limite, seguridad.LOGIN_MAX_FALLOS, seguridad.LOGIN_VENTANA):
        seguridad.avisar(f"Login bloqueado por demasiados fallos (usuario: {usuario})")
        # 429: demasiadas peticiones
        return jsonify({"error": "demasiados intentos fallidos, espera 15 minutos"}), 429

    # Comprueba usuario y contraseña: devuelve el id del usuario o False
    id_usuario: int | bool = bd.iniciar_sesion(usuario, contrasena)
    if not id_usuario:
        seguridad.apuntar_intento(clave_limite)
        seguridad.avisar(f"Login fallido (usuario: {usuario})")      # nunca se guarda la contraseña
        # 401: no autorizado (mismo mensaje si falla el usuario o la contraseña, por seguridad)
        return jsonify({"error": "usuario o contraseña incorrecta"}), 401

    # Todo correcto. Se olvidan los fallos y se vacía la sesión anterior: así nadie puede
    # "colar" una sesión preparada de antemano (ataque de fijación de sesión).
    seguridad.borrar_intentos(clave_limite)
    session.clear()

    # Guarda el id en la sesión (cookie firmada) para recordar quién ha iniciado sesión
    session["usuario_id"] = id_usuario

    # permanent: la sesión dura lo que dice PERMANENT_SESSION_LIFETIME (30 días)
    # en vez de borrarse al cerrar la ventana
    session.permanent = True

    # 200: todo bien
    return jsonify({"mensaje": "sesion iniciada",
                    "id": id_usuario}), 200


@app.route("/registro", methods=["POST"])
def registro() -> tuple[Response, int]:
    """Crea un usuario nuevo. Recibe un JSON con email, usuario y contrasena, por ejemplo:
    {"email": "diego@email.com", "usuario": "diego", "contrasena": "12345678"}"""
    # Límite: como mucho 10 cuentas nuevas por hora desde la misma IP (evita crear cuentas en masa)
    clave_limite: str = f"registro:{seguridad.ip_cliente()}"
    if seguridad.esta_bloqueado(clave_limite, seguridad.REGISTRO_MAX, seguridad.REGISTRO_VENTANA):
        seguridad.avisar("Registro bloqueado: demasiadas cuentas nuevas desde esta IP")
        # 429: demasiadas peticiones
        return jsonify({"error": "demasiados intentos, prueba más tarde"}), 429

    # Lee el JSON de la petición
    datos: dict | None = request.get_json(silent=True)
    if datos is None:
        # 400: no ha llegado ningún JSON
        return jsonify({"error": "faltan datos"}), 400

    # Saca los datos del JSON; si falta alguna clave, responde con error
    try:
        email: str = datos["email"]
        usuario: str = datos["usuario"]
        contrasena: str = datos["contrasena"]
    except (KeyError, TypeError):
        # 400: la petición está mal hecha
        return jsonify({"error": "faltan datos"}), 400

    # Comprueba el formato de cada dato
    if not seguridad.email_valido(email):
        return jsonify({"error": "el email no es válido"}), 400
    if not seguridad.usuario_valido(usuario):
        return jsonify({"error": "el usuario debe tener de 3 a 30 letras, números, puntos o guiones"}), 400
    # Mínimo 8 caracteres; máximo 128 para no gastar CPU calculando el hash de textos enormes
    if not seguridad.es_texto(contrasena, 8, 128):
        return jsonify({"error": "la contraseña debe tener entre 8 y 128 caracteres"}), 400

    # Cuenta para el límite de registros
    seguridad.apuntar_intento(clave_limite)

    # Intenta guardar el usuario: devuelve True si se crea y False si ya existe
    if not bd.crear_usuario(email, usuario, contrasena):
        # 409: conflicto, el usuario o el email ya están registrados
        return jsonify({"error": "usuario o email ya registrados"}), 409

    # 201: creado correctamente
    return jsonify({"mensaje": "creado"}), 201


@app.route("/logout", methods=["POST"])
def logout() -> tuple[Response, int]:
    """Cierra la sesión del usuario.
    Como todos los POST, hay que enviarlo con JSON (aunque sea vacío: {}), por la protección CSRF."""
    # Borra todo lo que hay en la sesión (el usuario_id), así deja de estar identificado
    session.clear()

    # 200: todo bien
    return jsonify({"mensaje": "sesion eliminada"}), 200


# ---------------------------------------------------------------
# COMIDAS
# ---------------------------------------------------------------
@app.route("/comidas", methods=["POST"])
def crear_comida() -> tuple[Response, int]:
    """Guarda una comida del usuario que ha iniciado sesión y devuelve sus macros totales.
    Recibe un JSON con fecha, tipo e ingredientes, por ejemplo:
    {"fecha": "2026-11-29", "tipo": "cena",
     "ingredientes": [{"nombre": "arroz blanco crudo", "gramos": 150}]}"""
    # 1. Comprueba que hay sesión: el usuario siempre sale de la sesión, nunca del JSON
    usuario_id: int | None = session.get("usuario_id")
    if usuario_id is None:
        # 401: no ha iniciado sesión
        return jsonify({"error": "inicia sesion antes"}), 401

    # 2. Lee el JSON de la petición
    datos: dict | None = request.get_json(silent=True)
    if datos is None:
        # 400: no ha llegado ningún JSON
        return jsonify({"error": "faltan datos"}), 400

    # Saca la fecha, el tipo y la lista de ingredientes; si falta alguno, responde con error
    try:
        fecha: str = datos["fecha"]
        tipo: str = datos["tipo"]
        ingredientes: list[dict] = datos["ingredientes"]
    except (KeyError, TypeError):
        # 400: falta algún dato
        return jsonify({"error": "faltan datos"}), 400

    # Comprueba el formato de los datos
    if not seguridad.es_fecha(fecha):
        return jsonify({"error": "la fecha debe tener el formato AAAA-MM-DD"}), 400
    if not seguridad.es_texto(tipo, 1, 30):
        return jsonify({"error": "el tipo de comida no es válido"}), 400
    # Tiene que ser una lista con entre 1 y 50 ingredientes
    if not isinstance(ingredientes, list) or len(ingredientes) < 1:
        return jsonify({"error": "la comida no tiene ingredientes"}), 400
    if len(ingredientes) > 50:
        return jsonify({"error": "demasiados ingredientes"}), 400

    # 3. Prepara dos listas a la vez:
    # para_guardar -> tuplas (id, gramos) para bd.crear_comida
    # calculados   -> macros de cada ingrediente para comidas.macros_totales
    para_guardar: list[tuple[int, float]] = []
    calculados: list[dict] = []

    for ingrediente in ingredientes:
        # Saca el nombre y los gramos que envía el navegador; si falta alguno, responde con error
        try:
            nombre: str = ingrediente["nombre"]
            gramos: float = ingrediente["gramos"]
        except (KeyError, TypeError):
            # 400: a algún ingrediente le falta el nombre o los gramos
            return jsonify({"error": "a un ingrediente le falta el nombre o los gramos"}), 400

        # Comprueba que el nombre es un texto y los gramos un número mayor que 0
        if not seguridad.es_texto(nombre, 1, 100) or not seguridad.son_gramos(gramos):
            return jsonify({"error": "datos de un ingrediente no válidos"}), 400

        # Busca el ingrediente en la base de datos (sus valores por 100 g, id incluido)
        macros: dict | None = bd.buscar_ingrediente(nombre)
        if macros is None:
            # 404: ese ingrediente no está en la tabla
            return jsonify({"error": "no existe el ingrediente: " + nombre}), 404

        # Guarda el id y los gramos comidos para la tabla comida_ingredientes
        id_ingrediente: int = macros["id"]
        para_guardar.append((id_ingrediente, gramos))

        # Calcula las macros para los gramos comidos (regla de tres) y las guarda para sumarlas
        calculados.append(comidas.macros_ingrediente(macros, gramos))

    # 4. Guarda la comida con sus ingredientes: devuelve su id o None si falla
    comida_id: int | None = bd.crear_comida(usuario_id, fecha, tipo, para_guardar)
    if comida_id is None:
        # 500: error al guardar en la base de datos
        return jsonify({"error": "no se pudo guardar la comida"}), 500

    # 5. Suma las macros de todos los ingredientes
    macros_totales: dict = comidas.macros_totales(calculados)

    # 201: comida creada, devuelve su id y los totales
    return jsonify({"id": comida_id,
                    "totales": macros_totales}), 201


@app.route("/comidas", methods=["GET"])
def ver_comidas_dia() -> tuple[Response, int]:
    """Contador diario: devuelve las comidas de un día del usuario con sus macros y el total del día.
    La fecha llega en la URL, por ejemplo: GET /comidas?fecha=2026-12-01"""
    # 1. Comprueba que hay sesión: el usuario siempre sale de la sesión
    usuario_id: int | None = session.get("usuario_id")
    if usuario_id is None:
        # 401: no ha iniciado sesión
        return jsonify({"error": "inicia sesion antes"}), 401

    # 2. Lee la fecha de la URL (?fecha=...); si no viene, devuelve None
    fecha: str | None = request.args.get("fecha")
    if fecha is None:
        # 400: falta la fecha
        return jsonify({"error": "falta la fecha"}), 400
    if not seguridad.es_fecha(fecha):
        # 400: la fecha no tiene el formato correcto
        return jsonify({"error": "la fecha debe tener el formato AAAA-MM-DD"}), 400

    # 3. Trae de la base de datos lo comido ese día (una fila por cada ingrediente de cada comida)
    comidas_dia: list[dict] = bd.obtener_comidas_dia(usuario_id, fecha)

    # 4. Agrupa los ingredientes por comida
    comidas_por_id: dict = {}   # {comida_id: [ingredientes calculados]}  -> {1: [tortilla, carne]}
    tipos: dict = {}            # {comida_id: tipo}                       -> {1: "cena"}
    todos: list[dict] = []      # todos los ingredientes del día juntos, para el total

    for fila in comidas_dia:
        # Macros de este ingrediente para los gramos que se comieron (regla de tres)
        comida_calculada: dict = comidas.macros_ingrediente(fila, fila["gramos_comidos"])

        # Si es el primer ingrediente de esta comida, le crea su lista; si no, lo añade a la que ya tiene
        if fila["comida_id"] not in comidas_por_id:
            comidas_por_id[fila["comida_id"]] = [comida_calculada]
        else:
            comidas_por_id[fila["comida_id"]].append(comida_calculada)

        # Apunta el tipo de esa comida (desayuno, cena...) y añade el ingrediente al total del día
        tipos[fila["comida_id"]] = fila["tipo"]
        todos.append(comida_calculada)

    # 5. Una entrada por comida, con su id, su tipo, sus ingredientes y sus totales
    resultado: list[dict] = []
    for comida_id, ingredientes in comidas_por_id.items():
        resultado.append({
            "id": comida_id,
            "tipo": tipos[comida_id],
            "ingredientes": ingredientes,
            "totales": comidas.macros_totales(ingredientes)
        })

    # 6. Total del día: suma de todos los ingredientes (si no hay comidas, sale todo a 0)
    total_dia: dict = comidas.macros_totales(todos)

    # 200: todo bien (no se ha creado nada, solo se consulta)
    return jsonify({"fecha": fecha,
                    "comidas": resultado,
                    "total_dia": total_dia}), 200


@app.route("/eliminar_comida", methods=["POST"])
def eliminar_comida() -> tuple[Response, int]:
    """Borra una comida del usuario que ha iniciado sesión (y todos sus ingredientes).
    Recibe un JSON con el id de la comida, por ejemplo: {"comida_id": 2}"""
    # 1. Comprueba que hay sesión: el usuario siempre sale de la sesión, nunca del JSON
    usuario_id: int | None = session.get("usuario_id")
    if usuario_id is None:
        # 401: no ha iniciado sesión
        return jsonify({"error": "inicia sesion antes"}), 401

    # 2. Lee el JSON de la petición
    datos: dict | None = request.get_json(silent=True)
    if datos is None:
        # 400: no ha llegado ningún JSON
        return jsonify({"error": "faltan datos"}), 400

    # Saca el id de la comida; si no viene, responde con error
    try:
        comida_id: int = datos["comida_id"]
    except (KeyError, TypeError):
        # 400: falta el id de la comida
        return jsonify({"error": "faltan datos"}), 400

    # Tiene que ser un número entero positivo
    if not seguridad.es_id(comida_id):
        return jsonify({"error": "id de comida no válido"}), 400

    # 3. Intenta borrarla: devuelve False si no existe o es de otro usuario
    if not bd.borrar_comida(comida_id, usuario_id):
        # 404: no existe (no decimos si es de otro usuario, por seguridad)
        return jsonify({"error": "no existe la comida"}), 404

    # 200: borrada correctamente
    return jsonify({"mensaje": "comida borrada"}), 200


# ---------------------------------------------------------------
# PLATOS (RECETAS)
# ---------------------------------------------------------------
@app.route("/platos", methods=["POST"])
def crear_plato() -> tuple[Response, int]:
    """Guarda un plato (una receta) del usuario que ha iniciado sesión y devuelve sus macros.
    Recibe un JSON con el nombre del plato y sus ingredientes con los gramos de base, por ejemplo:
    {"nombre": "burrito de pollo",
     "ingredientes": [{"nombre": "tortilla de trigo", "gramos": 30},
                      {"nombre": "pechuga de pollo", "gramos": 60}]}"""
    # 1. Comprueba que hay sesión: el usuario siempre sale de la sesión, nunca del JSON
    usuario_id: int | None = session.get("usuario_id")
    if usuario_id is None:
        # 401: no ha iniciado sesión
        return jsonify({"error": "inicia sesion antes"}), 401

    # 2. Lee el JSON de la petición
    datos: dict | None = request.get_json(silent=True)
    if datos is None:
        # 400: no ha llegado ningún JSON
        return jsonify({"error": "faltan datos"}), 400

    # Saca el nombre del plato y la lista de ingredientes; si falta alguno, responde con error
    try:
        nombre_plato: str = datos["nombre"]
        ingredientes: list[dict] = datos["ingredientes"]
    except (KeyError, TypeError):
        # 400: falta algún dato
        return jsonify({"error": "faltan datos"}), 400

    # Comprueba el formato de los datos
    if not seguridad.es_texto(nombre_plato, 1, 60):
        return jsonify({"error": "el nombre del plato debe tener entre 1 y 60 caracteres"}), 400
    # Tiene que ser una lista con entre 1 y 50 ingredientes
    if not isinstance(ingredientes, list) or len(ingredientes) < 1:
        return jsonify({"error": "el plato no tiene ingredientes"}), 400
    if len(ingredientes) > 50:
        return jsonify({"error": "demasiados ingredientes"}), 400

    # 3. Prepara dos listas a la vez:
    # para_guardar -> tuplas (id, gramos de base) para bd.crear_plato
    # calculados   -> macros de cada ingrediente para comidas.macros_totales
    para_guardar: list[tuple[int, float]] = []
    calculados: list[dict] = []

    for ingrediente in ingredientes:
        # Saca el nombre y los gramos que envía el navegador; si falta alguno, responde con error
        try:
            nombre_ingrediente: str = ingrediente["nombre"]
            gramos: float = ingrediente["gramos"]
        except (KeyError, TypeError):
            # 400: a algún ingrediente le falta el nombre o los gramos
            return jsonify({"error": "a un ingrediente le falta el nombre o los gramos"}), 400

        # Comprueba que el nombre es un texto y los gramos un número mayor que 0
        if not seguridad.es_texto(nombre_ingrediente, 1, 100) or not seguridad.son_gramos(gramos):
            return jsonify({"error": "datos de un ingrediente no válidos"}), 400

        # Busca el ingrediente en la base de datos (sus valores por 100 g, id incluido)
        macros: dict | None = bd.buscar_ingrediente(nombre_ingrediente)
        if macros is None:
            # 404: ese ingrediente no está en la tabla
            return jsonify({"error": "no existe el ingrediente: " + nombre_ingrediente}), 404

        # Guarda el id y los gramos de base para la tabla plato_ingredientes
        id_ingrediente: int = macros["id"]
        para_guardar.append((id_ingrediente, gramos))

        # Calcula las macros de ese ingrediente para los gramos de la receta
        calculados.append(comidas.macros_ingrediente(macros, gramos))

    # 4. Guarda el plato con sus ingredientes: devuelve su id o None si falla
    plato_id: int | None = bd.crear_plato(usuario_id, nombre_plato, para_guardar)
    if plato_id is None:
        # 500: error al guardar en la base de datos
        return jsonify({"error": "no se ha podido crear el plato"}), 500

    # 5. Suma las macros de la receta completa (con sus gramos de base)
    macros_totales: dict = comidas.macros_totales(calculados)

    # 201: plato creado, devuelve su id y las macros de la receta
    return jsonify({"id": plato_id,
                    "totales": macros_totales}), 201


@app.route("/platos", methods=["GET"])
def ver_platos() -> tuple[Response, int]:
    """Devuelve los platos del usuario que ha iniciado sesión: su id, su nombre,
    sus ingredientes con los gramos de base y los totales de la receta entera, por ejemplo:
    {"platos": [{"id": 1, "nombre": "bocata de mortadela",
                 "ingredientes": [{"nombre": "pan blanco", "gramos": 80}, ...],
                 "totales": {"gramos": 120, "calorias": 336.4, ...}}]}"""
    # 1. Comprueba que hay sesión
    usuario_id: int | None = session.get("usuario_id")
    if usuario_id is None:
        # 401: no ha iniciado sesión
        return jsonify({"error": "inicia sesion antes"}), 401

    # 2. Pide sus platos a la base de datos (lista vacía si no tiene)
    platos: list[dict] = bd.obtener_platos(usuario_id)

    # 3. A cada plato le añade sus ingredientes y las macros de la receta entera,
    #    para que el frontend pueda enseñar qué lleva y cuánto tiene
    for plato in platos:
        filas: list[dict] = bd.obtener_plato(plato["id"], usuario_id)
        # Macros de cada ingrediente con sus gramos de base
        calculados: list[dict] = [comidas.macros_ingrediente(fila, fila["gramos_base"]) for fila in filas]
        plato["ingredientes"] = [{"nombre": fila["nombre"], "gramos": fila["gramos_base"]} for fila in filas]
        plato["totales"] = comidas.macros_totales(calculados)

    # 200: todo bien
    return jsonify({"platos": platos}), 200


@app.route("/comer_plato", methods=["POST"])
def comer_plato() -> tuple[Response, int]:
    """Registra que el usuario se ha comido un plato guardado, con el peso que se ha comido.
    Reparte ese peso entre los ingredientes del plato y lo guarda como una comida normal.
    Recibe un JSON con el id del plato, los gramos comidos, la fecha y el tipo, por ejemplo:
    {"plato_id": 1, "gramos": 150, "fecha": "2026-12-01", "tipo": "cena"}"""
    # 1. Comprueba que hay sesión: el usuario siempre sale de la sesión, nunca del JSON
    usuario_id: int | None = session.get("usuario_id")
    if usuario_id is None:
        # 401: no ha iniciado sesión
        return jsonify({"error": "inicia sesion antes"}), 401

    # 2. Lee el JSON de la petición
    datos: dict | None = request.get_json(silent=True)
    if datos is None:
        # 400: no ha llegado ningún JSON
        return jsonify({"error": "faltan datos"}), 400

    # Saca los datos del JSON; si falta alguno, responde con error
    try:
        plato_id: int = datos["plato_id"]
        gramos: float = datos["gramos"]
        fecha: str = datos["fecha"]
        tipo: str = datos["tipo"]
    except (KeyError, TypeError):
        # 400: falta algún dato
        return jsonify({"error": "faltan datos"}), 400

    # Comprueba el formato de los datos
    if not seguridad.es_id(plato_id):
        return jsonify({"error": "id de plato no válido"}), 400
    if not seguridad.son_gramos(gramos):
        return jsonify({"error": "los gramos deben ser un número mayor que 0"}), 400
    if not seguridad.es_fecha(fecha):
        return jsonify({"error": "la fecha debe tener el formato AAAA-MM-DD"}), 400
    if not seguridad.es_texto(tipo, 1, 30):
        return jsonify({"error": "el tipo de comida no es válido"}), 400

    # 3. Busca los ingredientes del plato (solo si es del usuario de la sesión)
    plato: list[dict] = bd.obtener_plato(plato_id, usuario_id)
    if len(plato) == 0:
        # 404: el plato no existe o es de otro usuario
        return jsonify({"error": "no existe el plato"}), 404

    # Suma los gramos de base de la receta (con el burrito: 30 + 70 = 100)
    gramos_base: float = 0.0
    for ingrediente in plato:
        gramos_base += ingrediente["gramos_base"]

    # 4. Factor: cuántas veces te comes la receta (150 g de una receta de 100 g -> 1.5)
    factor: float = gramos / gramos_base

    # Prepara dos listas a la vez:
    # para_guardar -> tuplas (id, gramos comidos) para bd.crear_comida
    # calculados   -> macros de cada ingrediente para comidas.macros_totales
    para_guardar: list[tuple[int, float]] = []
    calculados: list[dict] = []

    for ingrediente in plato:
        # Gramos que te has comido de este ingrediente (tortilla: 30 x 1.5 = 45)
        gramos_comidos: float = ingrediente["gramos_base"] * factor
        para_guardar.append((ingrediente["id"], gramos_comidos))

        # Macros de este ingrediente para esos gramos (regla de tres)
        calculados.append(comidas.macros_ingrediente(ingrediente, gramos_comidos))

    # 5. Lo guarda como una comida normal: devuelve su id o None si falla
    comida_id: int | None = bd.crear_comida(usuario_id, fecha, tipo, para_guardar)
    if comida_id is None:
        # 500: error al guardar en la base de datos
        return jsonify({"error": "no se ha podido guardar la comida"}), 500

    # Suma las macros de todos los ingredientes
    macros_totales: dict = comidas.macros_totales(calculados)

    # 201: comida creada, devuelve su id y los totales
    return jsonify({"id": comida_id,
                    "totales": macros_totales}), 201


# ---------------------------------------------------------------
# INGREDIENTES
# ---------------------------------------------------------------
@app.route("/ingredientes", methods=["GET"])
def buscar_ingredientes() -> tuple[Response, int]:
    """Buscador de ingredientes: devuelve hasta 10 ingredientes cuyo nombre contiene el texto,
    con sus macros de referencia (por 100 g) para que se vean al buscar.
    El texto llega en la URL, por ejemplo: GET /ingredientes?buscar=pollo"""
    # 1. Comprueba que hay sesión
    usuario_id: int | None = session.get("usuario_id")
    if usuario_id is None:
        # 401: no ha iniciado sesión
        return jsonify({"error": "inicia sesion antes"}), 401

    # 2. Lee el texto de la URL (?buscar=...); si no viene, devuelve None
    buscar: str | None = request.args.get("buscar")

    # Si no hay texto (None) o está vacío (""), no busca nada: aún no se ha escrito en el buscador
    if not buscar:
        return jsonify({"ingredientes": []}), 200

    # Un texto demasiado largo no tiene sentido en un buscador
    if len(buscar) > 100:
        return jsonify({"error": "texto de búsqueda demasiado largo"}), 400

    # 3. Busca los ingredientes que contienen ese texto (primero los que empiezan por él)
    resultados: list[dict] = bd.buscar_ingredientes(buscar)

    # 200: todo bien (si no encuentra nada, devuelve la lista vacía)
    return jsonify({"ingredientes": resultados}), 200



@app.route("/ingredientes/todos", methods=["GET"])
def ver_todos_ingredientes() -> tuple[Response, int]:
    """Devuelve todos los ingredientes con sus macros de referencia (por 100 g).
    Lo usa la página "Ingredientes", que filtra la lista en el navegador según escribes."""
    # 1. Comprueba que hay sesión
    usuario_id: int | None = session.get("usuario_id")
    if usuario_id is None:
        # 401: no ha iniciado sesión
        return jsonify({"error": "inicia sesion antes"}), 401

    # 2. Pide todos los ingredientes a la base de datos
    ingredientes: list[dict] = bd.obtener_todos_ingredientes()

    # 200: todo bien
    return jsonify({"ingredientes": ingredientes}), 200

# ---------------------------------------------------------------
# USUARIO Y OBJETIVOS DIARIOS
# ---------------------------------------------------------------
@app.route("/usuario", methods=["GET"])
def ver_usuario() -> tuple[Response, int]:
    """Devuelve los datos del usuario que ha iniciado sesión: nombre, email,
    datos del cuestionario y objetivos diarios. También dice si ya hizo el cuestionario.
    El frontend la usa al abrir cada página para saber si hay sesión."""
    # 1. Comprueba que hay sesión
    usuario_id: int | None = session.get("usuario_id")
    if usuario_id is None:
        # 401: no ha iniciado sesión
        return jsonify({"error": "inicia sesion antes"}), 401

    # 2. Busca sus datos en la base de datos
    usuario: dict | None = bd.obtener_usuario(usuario_id)
    if usuario is None:
        # El usuario de la sesión ya no existe: se cierra la sesión
        session.clear()
        return jsonify({"error": "inicia sesion antes"}), 401

    # Si todavía no tiene peso guardado, es que no ha hecho el cuestionario
    usuario["cuestionario_hecho"] = usuario["peso"] is not None

    # 200: todo bien
    return jsonify(usuario), 200


@app.route("/objetivos", methods=["POST"])
def calcular_objetivos() -> tuple[Response, int]:
    """Guarda los datos del cuestionario y calcula los objetivos diarios con ellos.
    Recibe un JSON como este:
    {"peso": 70, "altura": 175, "edad": 25, "sexo": "hombre",
     "actividad": "moderado", "objetivo": "mantener"}
    Devuelve los objetivos calculados (calorias, proteinas, carbohidratos y grasas)."""
    # 1. Comprueba que hay sesión
    usuario_id: int | None = session.get("usuario_id")
    if usuario_id is None:
        # 401: no ha iniciado sesión
        return jsonify({"error": "inicia sesion antes"}), 401

    # 2. Lee el JSON de la petición
    datos: dict | None = request.get_json(silent=True)
    if datos is None:
        # 400: no ha llegado ningún JSON
        return jsonify({"error": "faltan datos"}), 400

    # Saca los 6 datos; si falta alguno, responde con error
    try:
        peso: float = datos["peso"]
        altura: float = datos["altura"]
        edad: int = datos["edad"]
        sexo: str = datos["sexo"]
        actividad: str = datos["actividad"]
        objetivo: str = datos["objetivo"]
    except (KeyError, TypeError):
        # 400: falta algún dato
        return jsonify({"error": "faltan datos"}), 400

    # 3. Comprueba que cada dato tiene sentido (para no calcular con valores absurdos)
    if not seguridad.es_numero(peso, 30, 300):
        return jsonify({"error": "el peso debe estar entre 30 y 300 kg"}), 400
    if not seguridad.es_numero(altura, 120, 230):
        return jsonify({"error": "la altura debe estar entre 120 y 230 cm"}), 400
    if not seguridad.es_entero(edad, 14, 100):
        return jsonify({"error": "la edad debe estar entre 14 y 100 años"}), 400
    if sexo not in seguridad.SEXOS:
        return jsonify({"error": "sexo no válido"}), 400
    if actividad not in seguridad.ACTIVIDADES:
        return jsonify({"error": "nivel de actividad no válido"}), 400
    if objetivo not in seguridad.OBJETIVOS:
        return jsonify({"error": "objetivo no válido"}), 400

    # 4. Calcula los objetivos con la fórmula de objetivos.py
    resultado: dict = objetivos.calcular_objetivo(peso, altura, edad, sexo, actividad, objetivo)

    # 5. Guarda los datos y los objetivos en la tabla usuarios
    bd.guardar_datos_objetivos(usuario_id, peso, altura, edad, sexo, actividad, objetivo, resultado)

    # 200: todo bien, devuelve los objetivos calculados
    return jsonify({"objetivos": resultado}), 200


@app.route("/objetivos/manual", methods=["POST"])
def objetivos_manual() -> tuple[Response, int]:
    """Guarda unos objetivos diarios escritos a mano (sin calcularlos). Recibe un JSON como este:
    {"calorias": 2300, "proteinas": 150, "carbohidratos": 260, "grasas": 70}"""
    # 1. Comprueba que hay sesión
    usuario_id: int | None = session.get("usuario_id")
    if usuario_id is None:
        # 401: no ha iniciado sesión
        return jsonify({"error": "inicia sesion antes"}), 401

    # 2. Lee el JSON de la petición
    datos: dict | None = request.get_json(silent=True)
    if datos is None:
        # 400: no ha llegado ningún JSON
        return jsonify({"error": "faltan datos"}), 400

    # Saca los 4 objetivos; si falta alguno, responde con error
    try:
        calorias: int = datos["calorias"]
        proteinas: int = datos["proteinas"]
        carbohidratos: int = datos["carbohidratos"]
        grasas: int = datos["grasas"]
    except (KeyError, TypeError):
        # 400: falta algún dato
        return jsonify({"error": "faltan datos"}), 400

    # 3. Tienen que ser números enteros razonables
    if not seguridad.es_entero(calorias, 800, 8000):
        return jsonify({"error": "las calorías deben estar entre 800 y 8000"}), 400
    for valor in (proteinas, carbohidratos, grasas):
        if not seguridad.es_entero(valor, 0, 1000):
            return jsonify({"error": "las macros deben estar entre 0 y 1000 g"}), 400

    # 4. Guarda los objetivos
    bd.guardar_objetivos_manual(usuario_id, calorias, proteinas, carbohidratos, grasas)

    # 200: todo bien
    return jsonify({"mensaje": "objetivos guardados"}), 200


# ---------------------------------------------------------------
# ARRANQUE
# ---------------------------------------------------------------
# Arranca el servidor solo si ejecutas este archivo con python3 app.py
# (tiene que ir siempre al final, después de todas las rutas).
# host="127.0.0.1": solo se puede entrar desde tu propio ordenador, no desde otros de tu red.
if __name__ == "__main__":
    app.run(host="127.0.0.1", debug=DEBUG)
