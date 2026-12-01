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

    # 3. Intenta borrarla: devuelve False si no existe o es de otro usuario
    if not bd.borrar_comida(comida_id, usuario_id):
        # 404: no existe (no decimos si es de otro usuario, por seguridad)
        return jsonify({"error": "no existe la comida"}), 404

    # 200: borrada correctamente
    return jsonify({"mensaje": "comida borrada"}), 200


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

    # Un plato sin ingredientes no tiene sentido
    if len(ingredientes) < 1:
        return jsonify({"error": "el plato no tiene ingredientes"}), 400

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


@app.route("/ingredientes", methods=["GET"])
def buscar_ingredientes() -> tuple[Response, int]:
    """Buscador de ingredientes: devuelve hasta 10 ingredientes cuyo nombre contiene el texto.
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

    # 3. Busca los ingredientes que contienen ese texto (primero los que empiezan por él)
    resultados: list[dict] = bd.buscar_ingredientes(buscar)

    # 200: todo bien (si no encuentra nada, devuelve la lista vacía)
    return jsonify({"ingredientes": resultados}), 200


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







# Arranca el servidor solo si ejecutas este archivo con python3 app.py
# (tiene que ir siempre al final, después de todas las rutas)
if __name__ == "__main__":
    app.run(debug=True)
