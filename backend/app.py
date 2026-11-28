import os
# Flask: crear la app, leer lo que envía el navegador (request) y responder en JSON (jsonify)
from flask import Flask, request, jsonify, session
# Lee las variables del archivo .env (como la SECRET_KEY)
from dotenv import load_dotenv
# Funciones que hablan con la base de datos (crear_usuario, iniciar_sesion...)
import bd

# Carpeta en la que está este archivo (MACRODIA/backend)
CARPETA = os.path.dirname(os.path.abspath(__file__))

# Ruta al .env, que está en la misma carpeta que app.py
RUTA_ENV = os.path.join(CARPETA, ".env")

# Carga las variables del .env (tiene que ir antes de usar os.getenv)
load_dotenv(RUTA_ENV)

# Crea la aplicación de Flask
app = Flask(__name__)

# Clave secreta con la que Flask firma la cookie de la sesión (se lee del .env)
app.secret_key = os.getenv("SECRET_KEY")

@app.route("/login", methods=["POST"])
def login():
    """Inicia sesión. Recibe un JSON con usuario y contrasena."""
    # Lee el JSON de la petición (silent=True: si no hay JSON, devuelve None en vez de dar error)
    datos = request.get_json(silent=True)

    # Saca los datos del JSON; si no hay JSON o falta alguna clave, responde con error
    try:
        usuario = datos["usuario"]
        contrasena = datos["contrasena"]
    except (TypeError, ValueError, KeyError):
        # 400: la petición está mal hecha
        return jsonify({"error": "faltan datos"}), 400

    # Comprueba usuario y contraseña: devuelve el id del usuario o False
    id_usuario = bd.iniciar_sesion(usuario, contrasena)
    if not id_usuario:
        # 401: no autorizado (no decimos si falla el usuario o la contraseña, por seguridad)
        return jsonify({"error": "usuario o contraseña incorrecta"}), 401

    # Guarda el id en la sesión (cookie firmada) para recordar quién ha iniciado sesión
    session["usuario_id"] = id_usuario

    # 200: todo bien
    return jsonify({"mensaje": "sesion iniciada",
                    "id": id_usuario}), 200


@app.route("/registro", methods=["POST"])
def registro():
    """Crea un usuario nuevo. Recibe un JSON con email, usuario y contrasena."""
    # Lee el JSON de la petición
    datos = request.get_json(silent=True)

    # Saca los datos del JSON; si no hay JSON o falta alguna clave, responde con error
    try:
        email = datos["email"]
        usuario = datos["usuario"]
        contrasena = datos["contrasena"]
    except (TypeError, ValueError, KeyError):
        # 400: la petición está mal hecha
        return jsonify({"error": "faltan datos"}), 400

    # Comprueba la contraseña aquí, así si bd.crear_usuario falla solo puede ser por un repetido
    if len(contrasena) < 8:
        return jsonify({"error": "contraseña demasiado corta"}), 400

    # Intenta guardar el usuario: devuelve True si se crea y False si ya existe
    if not bd.crear_usuario(email, usuario, contrasena):
        # 409: conflicto, el usuario o el email ya están registrados
        return jsonify({"error": "usuario o email ya registrados"}), 409

    # 201: creado correctamente
    return jsonify({"mensaje": "creado"}), 201


@app.route("/logout", methods=["POST"])
def logout():
    """Cierra la sesión del usuario."""
    # Borra todo lo que hay en la sesión (el usuario_id), así deja de estar identificado
    session.clear()

    # 200: todo bien
    return jsonify({"mensaje": "sesion eliminada"}), 200



# Arranca el servidor solo si ejecutas este archivo con python3 app.py
# (tiene que ir siempre al final, después de todas las rutas)
if __name__ == "__main__":
    app.run(debug=True)
