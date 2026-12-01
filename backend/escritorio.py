"""MacroDía como app de escritorio.

Arranca el servidor Flask de app.py en segundo plano y abre una ventana propia
(con pywebview) que enseña la app, sin barra de navegador.
Al cerrar la ventana, se para el servidor y termina todo.

Se ejecuta con el Python del venv:   ../venv/bin/python escritorio.py
o desde el icono de MacroDía del menú de aplicaciones (macrodia.desktop).
app.py sigue funcionando igual por separado (python3 app.py) para programar."""

import os
import threading
import time
import urllib.request

import webview                                   # la ventana (pywebview, con el motor Qt)
from werkzeug.serving import BaseWSGIServer, make_server   # el servidor que usa Flask por dentro

import app                                       # tu app de Flask: al importarla se lee el .env y se configura


# Carpeta de este archivo (MACRODIA/backend), para encontrar el logo aunque se arranque desde otro sitio
CARPETA: str = os.path.dirname(os.path.abspath(__file__))
RUTA_ICONO: str = os.path.join(CARPETA, "..", "frontend", "img", "logo.svg")

# Puerto propio de la ventana: distinto del 5000 de app.py, para que puedas tener
# los dos abiertos a la vez (por ejemplo, programando en VS Code y usando la ventana)
HOST: str = "127.0.0.1"
PUERTO: int = 5123
URL: str = f"http://{HOST}:{PUERTO}/"

# Carpeta donde la ventana guarda sus cookies. Sin esto, pywebview las borra al cerrar
# y tendrías que iniciar sesión cada vez (la sesión de 30 días no serviría de nada).
CARPETA_DATOS: str = os.path.expanduser("~/.local/share/macrodia")


def arrancar_servidor() -> BaseWSGIServer:
    """Crea el servidor de Flask y lo pone a funcionar en un hilo aparte.
    Devuelve el servidor, para poder pararlo al cerrar la ventana."""
    # make_server crea el mismo servidor que app.run(), pero así podemos pararlo luego.
    # threaded=True: atiende varias peticiones a la vez (la página pide CSS, JS y datos a la vez)
    servidor: BaseWSGIServer = make_server(HOST, PUERTO, app.app, threaded=True)

    # daemon=True: si el programa termina, este hilo no lo deja colgado
    hilo: threading.Thread = threading.Thread(target=servidor.serve_forever, daemon=True)
    hilo.start()
    return servidor


def esperar_servidor(segundos: float = 10) -> bool:
    """Espera a que el servidor responda, para no abrir la ventana con una página en blanco.
    Devuelve True si responde antes de que pasen los segundos indicados."""
    limite: float = time.time() + segundos
    while time.time() < limite:
        try:
            # Pide la página de inicio; si contesta, el servidor ya está listo
            urllib.request.urlopen(URL, timeout=1)
            return True
        except OSError:
            # Aún no está listo: espera un poco y vuelve a probar
            time.sleep(0.1)
    return False


if __name__ == "__main__":
    # 1. Crea la carpeta de las cookies si no existe (exist_ok: si ya existe, no pasa nada)
    os.makedirs(CARPETA_DATOS, exist_ok=True)

    # 2. Arranca Flask en segundo plano. Si el puerto está ocupado es que ya hay
    #    una ventana de MacroDía abierta (o algo usando ese puerto)
    try:
        servidor: BaseWSGIServer = arrancar_servidor()
    except OSError:
        raise SystemExit(f"El puerto {PUERTO} está ocupado: ¿ya tienes MacroDía abierta?")

    if not esperar_servidor():
        servidor.shutdown()
        raise SystemExit("El servidor de MacroDía no ha arrancado. Prueba con python3 app.py para ver el error.")

    # 3. Crea la ventana. min_size: el CSS está pensado para un mínimo de 900 px de ancho
    webview.create_window("MacroDía", URL, width=1280, height=820, min_size=(900, 640))

    # 4. Abre la ventana. Esta línea se queda esperando hasta que la cierras.
    #    gui="qt": usa el motor Qt (el que instalaste con pywebview[qt])
    #    private_mode=False + storage_path: guarda las cookies para que la sesión dure
    webview.start(gui="qt", private_mode=False, storage_path=CARPETA_DATOS, icon=RUTA_ICONO)

    # 5. Al cerrar la ventana, para el servidor y termina
    servidor.shutdown()
