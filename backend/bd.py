import sqlite3
import os

# Carpeta en la que está este archivo (MACRODIA/backend)
CARPETA = os.path.dirname(os.path.abspath(__file__))

# Ruta a la base de datos: sube a MACRODIA con ".." y entra en database
RUTA_BD = os.path.join(CARPETA, "..", "database", "macrodia.db")

# Ruta al CSV de ingredientes, construida igual que la de la base de datos
RUTA_CSV = os.path.join(CARPETA, "..", "database", "ingredientes.csv")


def guardar_ingredientes():
    """Guarda los ingredientes del CSV en la tabla ingredientes.
    Ejecutar solo una vez: la segunda daría error por el UNIQUE del nombre."""
    # Abre la conexión con la base de datos
    conexion = sqlite3.connect(RUTA_BD)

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
