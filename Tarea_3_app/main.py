"""
main.py — Servidor Flask
Agente Seguidor de Líneas · Tarea 3 · Fundamentos de IA

Responsabilidad única: ciclo de vida del servidor, hilos y rutas HTTP.
Toda la lógica del dominio vive en agent.py, game.py, renderer.py y config.py.
"""

import os
import time
import threading

from flask import Flask, render_template, Response, jsonify, request

import config
from game  import Juego
from agent import TablaPercepcionAccion

os.environ.setdefault('SDL_VIDEODRIVER', config.SDL_CONTROLADOR_VIDEO)
os.environ.setdefault('SDL_AUDIODRIVER', config.SDL_CONTROLADOR_AUDIO)


class ServidorSimulacion:
    """
    Encapsula la aplicación Flask, el hilo del agente y todas las rutas HTTP.
    Punto de entrada único del sistema.
    """

    def __init__(self):
        self.aplicacion  = Flask(__name__)
        self.juego       = Juego()
        self._hilo       = None
        self._ejecutando = threading.Event()
        self._registrar_rutas()

    # ── Registro de rutas ────────────────────────────────────────

    def _registrar_rutas(self):
        self.aplicacion.add_url_rule('/',           'inicio',           self.inicio)
        self.aplicacion.add_url_rule('/video_feed', 'transmision_video',self.transmision_video)
        self.aplicacion.add_url_rule('/stats',      'estadisticos',     self.estadisticos)
        self.aplicacion.add_url_rule('/log',        'registro',         self.registro)
        self.aplicacion.add_url_rule('/tabla',      'tabla',            self.tabla)
        self.aplicacion.add_url_rule('/control',    'control',          self.control,
                                     methods=['POST'])

    # ── Hilo del agente ──────────────────────────────────────────

    def _bucle_juego(self):
        """Ejecuta pasos del agente en un hilo de fondo."""
        while self._ejecutando.is_set():
            try:
                self.juego.paso()
            except Exception as error:
                self.juego.lineas_registro.append(f"[ERROR] {error}")
            retardo = float(os.environ.get('RETARDO_PASO', config.RETARDO_POR_DEFECTO))
            time.sleep(retardo)

    def _iniciar(self):
        """Arranca el hilo del agente si no está corriendo."""
        if self._hilo is None or not self._hilo.is_alive():
            self._ejecutando.set()
            self.juego.corriendo = True
            self._hilo = threading.Thread(target=self._bucle_juego, daemon=True)
            self._hilo.start()

    def _detener(self):
        """Pausa el hilo del agente."""
        self._ejecutando.clear()
        self.juego.corriendo = False

    # ── Streaming MJPEG ─────────────────────────────────────────

    def _generar_cuadros(self):
        """Generador de frames JPEG para el stream MJPEG."""
        intervalo = 1 / config.CUADROS_POR_SEGUNDO
        while True:
            yield (
                b'--frame\r\n'
                b'Content-Type: image/jpeg\r\n\r\n'
                + self.juego.renderizar_cuadro()
                + b'\r\n'
            )
            time.sleep(intervalo)

    # ── Rutas HTTP ───────────────────────────────────────────────

    def inicio(self):
        return render_template('index.html')

    def transmision_video(self):
        return Response(
            self._generar_cuadros(),
            mimetype='multipart/x-mixed-replace; boundary=frame',
        )

    def estadisticos(self):
        return jsonify(self.juego.obtener_estadisticos())

    def registro(self):
        return jsonify({'lines': self.juego.obtener_registro()})

    def tabla(self):
        return jsonify(TablaPercepcionAccion.como_filas())

    def control(self):
        accion = request.json.get('action', '')

        if accion == 'start':
            self._iniciar()
            return jsonify({'status': 'running'})

        if accion == 'stop':
            self._detener()
            return jsonify({'status': 'stopped'})

        if accion == 'reset':
            self._detener()
            time.sleep(0.3)
            self.juego.reiniciar()
            return jsonify({'status': 'reset'})

        if accion == 'step':
            self._detener()
            self.juego.paso()
            return jsonify({'status': 'step'})

        if accion == 'speed':
            retardo = float(request.json.get('value', config.RETARDO_POR_DEFECTO))
            os.environ['RETARDO_PASO'] = str(retardo)
            return jsonify({'status': 'ok', 'retardo': retardo})

        return jsonify({'status': 'desconocido'})

    # ── Arranque ─────────────────────────────────────────────────

    def ejecutar(self):
        """Inicia el servidor Flask."""
        self.aplicacion.run(
            host=config.SERVIDOR,
            port=config.PUERTO,
            debug=False,
            threaded=True,
        )


if __name__ == '__main__':
    ServidorSimulacion().ejecutar()
