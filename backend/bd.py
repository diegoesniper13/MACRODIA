"""Funciones que hablan con la base de datos (macrodia.db)."""
import sqlite3
import os
# Funciones para crear el hash de una contraseña y para comprobarla después
from werkzeug.security import generate_password_hash, check_password_hash

# Carpeta en la que está este archivo (MACRODIA/backend)
CARPETA: str = os.path.dirname(os.path.abspath(__file__))

# Ruta a la base de datos: sube a MACRODIA con ".." y entra en database
RUTA_BD: str = os.path.join(CARPETA, "..", "database", "macrodia.db")

# Ruta al CSV de ingredientes, construida igual que la de la base de datos
RUTA_CSV: str = os.path.join(CARPETA, "..", "database", "ingredientes.csv")


def conectar() -> sqlite3.Connection:
    """Abre la base de datos y la deja lista para usar.
    Devuelve la conexión: hay que cerrarla con close() al terminar."""
    conexion: sqlite3.Connection = sqlite3.connect(RUTA_BD)
    # Activa las claves foráneas (en SQLite vienen apagadas en cada conexión)
    conexion.execute("PRAGMA foreign_keys = ON")
    # Permite leer las columnas por su nombre: fila["email"]
    conexion.row_factory = sqlite3.Row
    return conexion


def guardar_ingredientes() -> None:
    """Guarda los ingredientes del CSV en la tabla ingredientes.
    Ejecutar solo una vez: la segunda daría error por el UNIQUE del nombre."""
    # Abre la conexión con la base de datos
    conexion: sqlite3.Connection = conectar()

    # Abre el CSV (utf-8 para que lea bien las tildes y la ñ)
    fichero = open(RUTA_CSV, "r", encoding="utf-8")

    # Lee la primera línea (la cabecera) y no la usa, para saltársela
    fichero.readline()

    # Recorre el resto de líneas: cada una es un ingrediente
    for linea in fichero:
        # Quita el salto de línea y separa los valores por las comas
        campos: list[str] = linea.strip().split(",")

        # Guarda cada valor en su variable (los números pasan de texto a float)
        nombre: str = campos[0]
        gramos: float = float(campos[1])
        calorias: float = float(campos[2])
        carbohidratos: float = float(campos[3])
        proteinas: float = float(campos[4])
        grasas: float = float(campos[5])

        # Inserta el ingrediente en la tabla (un ? por cada valor)
        conexion.execute(
            "INSERT INTO ingredientes(nombre,gramos,calorias,carbohidratos,proteinas,grasas) VALUES (?,?,?,?,?,?)",
            (nombre, gramos, calorias, carbohidratos, proteinas, grasas)
        )

    # Guarda todos los cambios de golpe al terminar el bucle
    conexion.commit()

    # Cierra el archivo y la conexión
    fichero.close()
    conexion.close()


def buscar_ingrediente(nombre: str) -> dict | None:
    """Busca un ingrediente por su nombre.
    Devuelve un diccionario con todas sus columnas (id, nombre, gramos,
    calorias, carbohidratos, proteinas y grasas) o None si no existe."""
    conexion: sqlite3.Connection = conectar()

    # Busca el ingrediente por su nombre (la coma hace que sea una tupla)
    fila: sqlite3.Row | None = conexion.execute(
        "SELECT * FROM ingredientes WHERE nombre = ?",
        (nombre,)
    ).fetchone()

    # Ya tenemos los datos, así que cerramos la conexión
    conexion.close()

    # Si fetchone() devuelve None, ese ingrediente no existe
    if fila is None:
        return None

    # Convierte la fila entera en un diccionario (con todas las columnas, id incluido)
    return dict(fila)


def buscar_ingredientes(texto: str) -> list[dict]:
    """Busca ingredientes cuyo nombre contenga el texto (para el buscador del frontend).

    texto: lo que ha escrito el usuario, por ejemplo "po".

    Devuelve una lista de hasta 10 diccionarios con el id, el nombre y los valores
    de referencia de cada ingrediente (gramos, calorias, carbohidratos, proteinas, grasas),
    para que el frontend pueda enseñar sus macros. Primero salen los que empiezan por ese texto (pollo entero, pomelo...)
    y después los que lo contienen en medio (pechuga de pollo...)."""
    conexion: sqlite3.Connection = conectar()

    # LIKE busca texto parecido; % significa "cualquier cosa"
    # "%po%" -> nombres que contienen "po" en cualquier sitio
    # "po%"  -> nombres que empiezan por "po" (se usa para ordenarlos primero)
    contiene: str = "%" + texto + "%"
    empieza: str = texto + "%"

    filas: list[sqlite3.Row] = conexion.execute(
        """
        SELECT id, nombre, gramos, calorias, carbohidratos, proteinas, grasas
        FROM ingredientes
        WHERE nombre LIKE ?
        -- CASE: los que empiezan por el texto valen 0 y el resto 1, así salen primero
        ORDER BY CASE WHEN nombre LIKE ? THEN 0 ELSE 1 END, nombre
        LIMIT 10
        """,
        (contiene, empieza)
    ).fetchall()

    # Ya tenemos los datos, así que cerramos la conexión
    conexion.close()

    # Convierte cada fila en un diccionario (si no encuentra nada, queda una lista vacía)
    return [dict(fila) for fila in filas]


def obtener_todos_ingredientes() -> list[dict]:
    """Devuelve todos los ingredientes de la tabla, ordenados por nombre,
    con sus valores de referencia (normalmente por 100 g).
    Se usa en la página "Ingredientes" para enseñar la tabla completa de macros."""
    conexion: sqlite3.Connection = conectar()

    # Sin WHERE: queremos todas las filas
    filas: list[sqlite3.Row] = conexion.execute(
        """
        SELECT id, nombre, gramos, calorias, carbohidratos, proteinas, grasas
        FROM ingredientes
        ORDER BY nombre
        """
    ).fetchall()

    # Ya tenemos los datos, así que cerramos la conexión
    conexion.close()

    # Convierte cada fila en un diccionario
    return [dict(fila) for fila in filas]


def crear_comida(usuario_id: int, fecha: str, tipo: str,
                 ingredientes: list[tuple[int, float]]) -> int | None:
    """Guarda una comida nueva con todos sus ingredientes.

    usuario_id: id del usuario al que pertenece la comida.
    fecha: fecha de la comida en formato 'AAAA-MM-DD'.
    tipo: desayuno, comida, merienda, cena...
    ingredientes: lista de tuplas (ingrediente_id, gramos comidos),
                  por ejemplo [(1, 150), (50, 200)].

    Devuelve el id de la comida creada, o None si algún id no existe
    (en ese caso no se guarda nada, ni la comida ni sus ingredientes)."""
    conexion: sqlite3.Connection = conectar()
    try:
        # 1. Guarda la comida y se queda con el cursor para saber qué id le ha dado SQLite
        cursor: sqlite3.Cursor = conexion.execute(
            "INSERT INTO comidas(usuario_id,fecha,tipo) VALUES(?,?,?)",
            (usuario_id, fecha, tipo)
        )
        # lastrowid: id de la fila que se acaba de crear (la comida)
        comida_id: int | None = cursor.lastrowid

        # 2. Guarda cada ingrediente de la lista, apuntando a esa comida
        for ingrediente_id, gramos in ingredientes:
            conexion.execute(
                "INSERT INTO comida_ingredientes(comida_id,ingrediente_id,gramos) VALUES(?,?,?)",
                (comida_id, ingrediente_id, gramos)
            )

        # 3. Un solo commit: se guarda la comida con todos sus ingredientes a la vez
        conexion.commit()
        return comida_id
    except sqlite3.IntegrityError:
        # Salta si el usuario o algún ingrediente no existe (FOREIGN KEY).
        # Como no se ha hecho commit, no se guarda nada
        return None
    finally:
        # Se ejecuta siempre, haya error o no
        conexion.close()


def crear_plato(usuario_id: int, nombre: str,
                ingredientes: list[tuple[int, float]]) -> int | None:
    """Guarda un plato nuevo (una receta) con todos sus ingredientes.

    usuario_id: id del usuario al que pertenece el plato.
    nombre: nombre del plato, por ejemplo "burrito de carne".
    ingredientes: lista de tuplas (ingrediente_id, gramos de base de la receta),
                  por ejemplo [(28, 30), (59, 70)].

    Devuelve el id del plato creado, o None si algún id no existe
    (en ese caso no se guarda nada, ni el plato ni sus ingredientes)."""
    conexion: sqlite3.Connection = conectar()
    try:
        # 1. Guarda el plato y se queda con el cursor para saber qué id le ha dado SQLite
        cursor: sqlite3.Cursor = conexion.execute(
            "INSERT INTO platos(usuario_id,nombre) VALUES(?,?)",
            (usuario_id, nombre)
        )
        # lastrowid: id de la fila que se acaba de crear (el plato)
        plato_id: int | None = cursor.lastrowid

        # 2. Guarda cada ingrediente de la receta con sus gramos de base, apuntando a ese plato
        for ingrediente_id, gramos in ingredientes:
            conexion.execute(
                "INSERT INTO plato_ingredientes(plato_id,ingrediente_id,gramos) VALUES(?,?,?)",
                (plato_id, ingrediente_id, gramos)
            )

        # 3. Un solo commit: se guarda el plato con todos sus ingredientes a la vez
        conexion.commit()
        return plato_id
    except sqlite3.IntegrityError:
        # Salta si el usuario o algún ingrediente no existe (FOREIGN KEY).
        # Como no se ha hecho commit, no se guarda nada
        return None
    finally:
        # Se ejecuta siempre, haya error o no
        conexion.close()


def obtener_plato(plato_id: int, usuario_id: int) -> list[dict]:
    """Devuelve los ingredientes de un plato del usuario, con sus valores y sus gramos de base.

    plato_id: id del plato (tabla platos).
    usuario_id: id del usuario de la sesión (solo puede ver sus propios platos).

    Devuelve una lista de diccionarios, uno por ingrediente, con:
    id, nombre, gramos (de referencia, normalmente 100), calorias,
    carbohidratos, proteinas, grasas (por esos gramos de referencia)
    y gramos_base (los gramos de ese ingrediente en la receta).
    Si el plato no existe o no es de ese usuario, devuelve una lista vacía."""
    conexion: sqlite3.Connection = conectar()

    # Une las tres tablas:
    # - plato_ingredientes: qué ingredientes lleva el plato y cuántos gramos (de base)
    # - ingredientes: el nombre y los valores de cada ingrediente
    # - platos: para comprobar que el plato es del usuario de la sesión
    # Las dos tablas tienen una columna "gramos", así que la de la receta se renombra con AS
    filas: list[sqlite3.Row] = conexion.execute(
        """
        SELECT ingredientes.id,
               ingredientes.nombre,
               ingredientes.gramos,
               ingredientes.calorias,
               ingredientes.carbohidratos,
               ingredientes.proteinas,
               ingredientes.grasas,
               plato_ingredientes.gramos AS gramos_base
        FROM plato_ingredientes
        JOIN ingredientes ON plato_ingredientes.ingrediente_id = ingredientes.id
        JOIN platos ON plato_ingredientes.plato_id = platos.id
        WHERE platos.id = ? AND platos.usuario_id = ?
        """,
        (plato_id, usuario_id)
    ).fetchall()

    # Ya tenemos los datos, así que cerramos la conexión
    conexion.close()

    # Convierte cada fila en un diccionario (si no hay filas, queda una lista vacía)
    return [dict(fila) for fila in filas]


def obtener_comidas_dia(usuario_id: int, fecha: str) -> list[dict]:
    """Devuelve todo lo que ha comido un usuario en un día, ingrediente a ingrediente.

    usuario_id: id del usuario de la sesión.
    fecha: día que se quiere ver, en formato 'AAAA-MM-DD'.

    Devuelve una lista de diccionarios, uno por cada ingrediente de cada comida, con:
    comida_id, tipo (de la comida), id, nombre, gramos (de referencia),
    calorias, carbohidratos, proteinas, grasas (por esos gramos de referencia)
    y gramos_comidos (lo que se comió de ese ingrediente).
    Si ese día no hay comidas, devuelve una lista vacía."""
    conexion: sqlite3.Connection = conectar()

    # Une las tres tablas:
    # - comida_ingredientes: qué ingredientes lleva cada comida y cuántos gramos se comieron
    # - ingredientes: el nombre y los valores de cada ingrediente
    # - comidas: para filtrar por usuario y fecha, y saber el id y el tipo de cada comida
    # Hay dos columnas "id" y dos "gramos", así que se renombran con AS
    filas: list[sqlite3.Row] = conexion.execute(
        """
        SELECT comidas.id AS comida_id,
               comidas.tipo,
               ingredientes.id,
               ingredientes.nombre,
               ingredientes.gramos,
               ingredientes.calorias,
               ingredientes.carbohidratos,
               ingredientes.proteinas,
               ingredientes.grasas,
               comida_ingredientes.gramos AS gramos_comidos
        FROM comida_ingredientes
        JOIN ingredientes ON comida_ingredientes.ingrediente_id = ingredientes.id
        JOIN comidas ON comida_ingredientes.comida_id = comidas.id
        WHERE comidas.usuario_id = ? AND comidas.fecha = ?
        ORDER BY comidas.id
        """,
        (usuario_id, fecha)
    ).fetchall()

    # Ya tenemos los datos, así que cerramos la conexión
    conexion.close()

    # Convierte cada fila en un diccionario (si no hay filas, queda una lista vacía)
    return [dict(fila) for fila in filas]


def borrar_comida(comida_id: int, usuario_id: int) -> bool:
    """Borra una comida del usuario junto con todos sus ingredientes.

    comida_id: id de la comida que se quiere borrar (tabla comidas).
    usuario_id: id del usuario de la sesión (solo puede borrar sus propias comidas).

    Devuelve True si se ha borrado y False si la comida no existe o es de otro usuario."""
    conexion: sqlite3.Connection = conectar()

    # 1. Comprueba que la comida existe y es de este usuario
    comida: sqlite3.Row | None = conexion.execute(
        "SELECT id FROM comidas WHERE id = ? AND usuario_id = ?",
        (comida_id, usuario_id)
    ).fetchone()

    # Si no la encuentra, no borra nada
    if comida is None:
        conexion.close()
        return False

    # 2. Borra primero sus ingredientes: apuntan a la comida con su FOREIGN KEY,
    # así que si se borrara antes la comida, SQLite daría error
    conexion.execute(
        "DELETE FROM comida_ingredientes WHERE comida_id = ?",
        (comida_id,)
    )

    # 3. Después borra la comida
    conexion.execute(
        "DELETE FROM comidas WHERE id = ?",
        (comida_id,)
    )

    # Un solo commit: se borran la comida y sus ingredientes a la vez
    conexion.commit()
    conexion.close()
    return True


def obtener_platos(usuario_id: int) -> list[dict]:
    """Devuelve la lista de platos (recetas) de un usuario, ordenados por nombre.

    usuario_id: id del usuario de la sesión.

    Devuelve una lista de diccionarios con el id y el nombre de cada plato, por ejemplo:
    [{"id": 1, "nombre": "burrito de carne"}, {"id": 2, "nombre": "burrito de pollo"}]
    Si no tiene platos, devuelve una lista vacía."""
    conexion: sqlite3.Connection = conectar()

    # Busca los platos del usuario; ORDER BY va siempre después del WHERE
    filas: list[sqlite3.Row] = conexion.execute(
        "SELECT id, nombre FROM platos WHERE usuario_id = ? ORDER BY nombre",
        (usuario_id,)
    ).fetchall()

    # Ya tenemos los datos, así que cerramos la conexión
    conexion.close()

    # Convierte cada fila en un diccionario (si no hay platos, queda una lista vacía)
    return [dict(fila) for fila in filas]
    


def obtener_usuario(usuario_id: int) -> dict | None:
    """Devuelve los datos de un usuario (sin la contraseña): su nombre, su email,
    los datos del cuestionario (peso, altura, edad, sexo, actividad, objetivo)
    y sus objetivos diarios. Devuelve None si el usuario no existe."""
    conexion: sqlite3.Connection = conectar()

    # Busca al usuario por su id; nunca se pide la columna hash_contrasena
    fila: sqlite3.Row | None = conexion.execute(
        """
        SELECT nombre_usuario, email, peso, altura, edad, sexo, actividad, objetivo,
               objetivo_calorias, objetivo_proteinas, objetivo_carbohidratos, objetivo_grasas
        FROM usuarios
        WHERE id = ?
        """,
        (usuario_id,)
    ).fetchone()

    # Ya tenemos los datos, así que cerramos la conexión
    conexion.close()

    # Si fetchone() devuelve None, ese usuario no existe
    if fila is None:
        return None
    return dict(fila)


def guardar_datos_objetivos(usuario_id: int, peso: float, altura: float, edad: int,
                            sexo: str, actividad: str, objetivo: str,
                            objetivos: dict) -> None:
    """Guarda los datos del cuestionario de un usuario y sus objetivos calculados.
    objetivos: el diccionario que devuelve objetivos.calcular_objetivo
    (con calorias, proteinas, carbohidratos y grasas)."""
    conexion: sqlite3.Connection = conectar()

    # UPDATE cambia las columnas de una fila que ya existe (la del usuario).
    # Sin el WHERE se cambiarían TODOS los usuarios
    conexion.execute(
        """
        UPDATE usuarios
        SET peso = ?, altura = ?, edad = ?, sexo = ?, actividad = ?, objetivo = ?,
            objetivo_calorias = ?, objetivo_proteinas = ?,
            objetivo_carbohidratos = ?, objetivo_grasas = ?
        WHERE id = ?
        """,
        (peso, altura, edad, sexo, actividad, objetivo,
         objetivos["calorias"], objetivos["proteinas"],
         objetivos["carbohidratos"], objetivos["grasas"],
         usuario_id)
    )

    # Guarda el cambio y cierra
    conexion.commit()
    conexion.close()


def guardar_objetivos_manual(usuario_id: int, calorias: int, proteinas: int,
                             carbohidratos: int, grasas: int) -> None:
    """Guarda unos objetivos diarios escritos a mano por el usuario (sin calcularlos)."""
    conexion: sqlite3.Connection = conectar()

    # Cambia solo las 4 columnas de los objetivos de ese usuario
    conexion.execute(
        """
        UPDATE usuarios
        SET objetivo_calorias = ?, objetivo_proteinas = ?,
            objetivo_carbohidratos = ?, objetivo_grasas = ?
        WHERE id = ?
        """,
        (calorias, proteinas, carbohidratos, grasas, usuario_id)
    )

    # Guarda el cambio y cierra
    conexion.commit()
    conexion.close()


def crear_usuario(email: str, usuario: str, contrasena: str) -> bool:
    """Crea un usuario nuevo con la contraseña cifrada.
    Devuelve True si se crea y False si el email o el nombre de usuario ya existen.
    La longitud de la contraseña se comprueba antes, en la ruta /registro de app.py."""
    # Convierte la contraseña en un hash (lo único que se guarda)
    contrasena_hash: str = generate_password_hash(contrasena)

    conexion: sqlite3.Connection = conectar()
    try:
        # Guarda el usuario (un ? por cada valor, en el orden de las columnas)
        conexion.execute(
            "INSERT INTO usuarios(email,nombre_usuario,hash_contrasena) VALUES(?,?,?)",
            (email, usuario, contrasena_hash)
        )
        conexion.commit()
        return True
    except sqlite3.IntegrityError:
        # Salta si el email o el nombre de usuario ya están registrados (UNIQUE)
        return False
    finally:
        # Se ejecuta siempre, haya error o no, así la conexión nunca se queda abierta
        conexion.close()


def iniciar_sesion(usuario: str, contrasena: str) -> int | bool:
    """Comprueba el usuario y la contraseña.
    Devuelve el id del usuario (int) si son correctos y False si no
    (porque el usuario no existe o la contraseña no coincide)."""
    conexion: sqlite3.Connection = conectar()

    # Busca al usuario por su nombre (la coma hace que sea una tupla)
    fila: sqlite3.Row | None = conexion.execute(
        "SELECT * FROM usuarios WHERE nombre_usuario = ?",
        (usuario,)
    ).fetchone()

    # Ya tenemos los datos, así que cerramos la conexión
    conexion.close()

    # Si fetchone() devuelve None, ese usuario no existe
    if fila is None:
        return False

    # Compara la contraseña escrita con el hash guardado
    if check_password_hash(fila["hash_contrasena"], contrasena):
        # Contraseña correcta: devuelve el id para guardarlo en la sesión
        return fila["id"]

    # Contraseña incorrecta
    return False
