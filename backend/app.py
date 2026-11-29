"""Servidor Flask de MacroDía: rutas que reciben las peticiones del navegador."""
import os
# Flask: crear la app, leer lo que envía el navegador (request), responder en JSON (jsonify),
# guardar quién ha iniciado sesión (session) y el tipo de las respuestas (Response)
from flask import Flask, Response, request, jsonify, session
# Lee las variables del archivo .env (como la SECRET_KEY)
from dotenv import load_dotenv
# Funciones que hablan con la base de datos (crear_usuario, iniciar_sesion...)
import bd
# Cálculos de macros (macros_ingrediente, macros_totales)
import comidas

# Carpeta en la que está este archivo (MACRODIA/backend)
CARPETA: str = os.path.dirname(os.path.abspath(__file__))

# Ruta al .env, que está en la misma carpeta que app.py
RUTA_ENV: str = os.path.join(CARPETA, ".env")

# Carga las variables del .env (tiene que ir antes de usar os.getenv)
load_dotenv(RUTA_ENV)

# Crea la aplicación de Flask
app: Flask = Flask(__name__)

# Clave secreta con la que Flask firma la cookie de la sesión (se lee del .env)
app.secret_key = os.getenv("SECRET_KEY")


@app.route("/login", methods=["POST"])
def login() -> tuple[Response, int]:
    """Inicia sesión. Recibe un JSON con usuario y contrasena.
    Si son correctos, guarda el id del usuario en la sesión."""
    # Lee el JSON de la petición (silent=True: si no hay JSON, devuelve None en vez de dar error)
    datos: dict | None = request.get_json(silent=True)

    # Si no ha llegado ningún JSON, responde con error
    if datos is None:
        # 400: la petición está mal hecha
        return jsonify({"error": "faltan datos"}), 400

    # Saca los datos del JSON; si falta alguna clave, responde con error
    try:
        usuario: str = datos["usuario"]
        contrasena: str = datos["contrasena"]
    except (TypeError, ValueError, KeyError):
        # 400: la petición está mal hecha
        return jsonify({"error": "faltan datos"}), 400

    # Comprueba usuario y contraseña: devuelve el id del usuario o False
    id_usuario: int | bool = bd.iniciar_sesion(usuario, contrasena)
    if not id_usuario:
        # 401: no autorizado (no decimos si falla el usuario o la contraseña, por seguridad)
        return jsonify({"error": "usuario o contraseña incorrecta"}), 401

    # Guarda el id en la sesión (cookie firmada) para recordar quién ha iniciado sesión
    session["usuario_id"] = id_usuario

    # 200: todo bien
    return jsonify({"mensaje": "sesion iniciada",
                    "id": id_usuario}), 200


@app.route("/registro", methods=["POST"])
def registro() -> tuple[Response, int]:
    """Crea un usuario nuevo. Recibe un JSON con email, usuario y contrasena."""
    # Lee el JSON de la petición
    datos: dict | None = request.get_json(silent=True)

    # Si no ha llegado ningún JSON, responde con error
    if datos is None:
        # 400: la petición está mal hecha
        return jsonify({"error": "faltan datos"}), 400

    # Saca los datos del JSON; si falta alguna clave, responde con error
    try:
        email: str = datos["email"]
        usuario: str = datos["usuario"]
        contrasena: str = datos["contrasena"]
    except (TypeError, ValueError, KeyError):
        # 400: la petición está mal hecha
        return jsonify({"error": "faltan datos"}), 400

    # Comprueba la contraseña aquí, así si bd.crear_usuario falla solo puede ser por un repetido
    if len(contrasena) < 8:
        # 400: la contraseña no cumple el mínimo
        return jsonify({"error": "contraseña demasiado corta"}), 400

    # Intenta guardar el usuario: devuelve True si se crea y False si ya existe
    if not bd.crear_usuario(email, usuario, contrasena):
        # 409: conflicto, el usuario o el email ya están registrados
        return jsonify({"error": "usuario o email ya registrados"}), 409

    # 201: creado correctamente
    return jsonify({"mensaje": "creado"}), 201


@app.route("/logout", methods=["POST"])
def logout() -> tuple[Response, int]:
    """Cierra la sesión del usuario."""
    # Borra todo lo que hay en la sesión (el usuario_id), así deja de estar identificado
    session.clear()

    # 200: todo bien
    return jsonify({"mensaje": "sesion eliminada"}), 200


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

    # Una comida sin ingredientes no tiene sentido
    if len(ingredientes) < 1:
        return jsonify({"error": "la comida no tiene ingredientes"}), 400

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


# Arranca el servidor solo si ejecutas este archivo con python3 app.py
# (tiene que ir siempre al final, después de todas las rutas)
if __name__ == "__main__":
    app.run(debug=True)
