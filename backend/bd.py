import sqlite3
import os
# Funciones para crear el hash de una contraseña y para comprobarla después
from werkzeug.security import generate_password_hash, check_password_hash

# Carpeta en la que está este archivo (MACRODIA/backend)
CARPETA = os.path.dirname(os.path.abspath(__file__))

# Ruta a la base de datos: sube a MACRODIA con ".." y entra en database
RUTA_BD = os.path.join(CARPETA, "..", "database", "macrodia.db")

# Ruta al CSV de ingredientes, construida igual que la de la base de datos
RUTA_CSV = os.path.join(CARPETA, "..", "database", "ingredientes.csv")


def conectar():
    """Abre la base de datos y la deja lista para usar."""
    conexion = sqlite3.connect(RUTA_BD)
    # Activa las claves foráneas (en SQLite vienen apagadas en cada conexión)
    conexion.execute("PRAGMA foreign_keys = ON")
    # Permite leer las columnas por su nombre: fila["email"]
    conexion.row_factory = sqlite3.Row
    return conexion


def guardar_ingredientes():
    """Guarda los ingredientes del CSV en la tabla ingredientes.
    Ejecutar solo una vez: la segunda daría error por el UNIQUE del nombre."""
    # Abre la conexión con la base de datos
    conexion = conectar()

    # Abre el CSV (utf-8 para que lea bien las tildes y la ñ)
    fichero = open(RUTA_CSV, "r", encoding="utf-8")

    # Lee la primera línea (la cabecera) y no la usa, para saltársela
    fichero.readline()

    # Recorre el resto de líneas: cada una es un ingrediente
    for linea in fichero:
        # Quita el salto de línea y separa los valores por las comas
        campos = linea.strip().split(",")

        # Guarda cada valor en su variable (los números pasan de texto a float)
        nombre = campos[0]
        gramos = float(campos[1])
        calorias = float(campos[2])
        carbohidratos = float(campos[3])
        proteinas = float(campos[4])
        grasas = float(campos[5])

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


def crear_usuario(email, usuario, contrasena):
    """Crea un usuario nuevo con la contraseña cifrada.
    Devuelve True si se crea y False si la contraseña es corta
    o si el email o el nombre de usuario ya existen."""
    # Comprueba la contraseña antes de conectar, para no dejar la conexión abierta
    if len(contrasena) < 8:
        return False

    # Convierte la contraseña en un hash (lo único que se guarda)
    contrasena_hash = generate_password_hash(contrasena)

    conexion = conectar()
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


def iniciar_sesion(usuario, contrasena):
    """Comprueba el usuario y la contraseña.
    Devuelve el id del usuario si son correctos y False si no
    (porque el usuario no existe o la contraseña no coincide)."""
    conexion = conectar()

    # Busca al usuario por su nombre (la coma hace que sea una tupla)
    fila = conexion.execute(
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
