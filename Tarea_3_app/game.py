"""
Juego — Agente Seguidor de Líneas
Responsabilidad única: gestionar el estado del mundo.
  - Generación aleatoria de la cuadrícula
  - Colocación del agente
  - Ciclo de pasos (paso a paso o continuo)
  - Consulta de estadísticos y registro

No contiene lógica de renderizado ni de rutas HTTP.
"""

import random
import threading
from collections import deque

from config import (
    FILAS, COLUMNAS,
    ORIENT_SIMBOLO,
    MAX_LINEAS_REGISTRO, TRIM_LINEAS_REGISTRO,
    OSCURO, CLARO, BORDE,
)
from agent import Agente
from renderer import Renderizador


class Juego:
    """
    Estado central del juego: cuadrícula, agente, registro y bucle de pasos.
    Thread-safe mediante candado interno.
    """

    def __init__(self, filas=FILAS, columnas=COLUMNAS):
        self.filas     = filas
        self.columnas  = columnas
        self._candado  = threading.Lock()
        self._renderizador = Renderizador(filas, columnas)
        self._reiniciar()

    # ── Inicialización ────────────────────────────────────────────

    def _reiniciar(self):
        self.cuadricula          = self._generar_cuadricula()
        self.agente              = self._crear_agente()
        self.lineas_registro     = ['[INIT] Entorno generado. Presiona ▶ Iniciar.']
        self.en_bucle            = False
        self.corriendo           = False
        self._ventana_percepciones = deque(maxlen=30)

    def _generar_cuadricula(self):
        """Genera un laberinto de líneas oscuras de forma aleatoria."""
        cuadricula = [[False] * self.columnas for _ in range(self.filas)]
        for _ in range(random.randint(3, 6)):
            cuadricula = self._trazar_segmento(cuadricula)
        cuadricula = self._aplicar_discontinuidades(cuadricula)
        return cuadricula

    def _trazar_segmento(self, cuadricula):
        """Dibuja un segmento de línea sinuosa en la cuadrícula."""
        ancho   = random.randint(1, 2)
        fila    = random.randint(0, self.filas    - 1)
        columna = random.randint(0, self.columnas - 1)
        pasos   = random.randint(self.columnas, self.columnas * 3)

        for _ in range(pasos):
            for delta_fila in range(ancho):
                for delta_col in range(ancho):
                    nueva_fila = fila    + delta_fila
                    nueva_col  = columna + delta_col
                    if 0 <= nueva_fila < self.filas and 0 <= nueva_col < self.columnas:
                        cuadricula[nueva_fila][nueva_col] = True
            direccion = random.choice([(0, 1), (0, -1), (1, 0), (-1, 0)])
            fila      = max(0, min(self.filas    - 1, fila    + direccion[0]))
            columna   = max(0, min(self.columnas - 1, columna + direccion[1]))
        return cuadricula

    def _aplicar_discontinuidades(self, cuadricula):
        """Elimina aleatoriamente el 7 % de las celdas oscuras."""
        for fila in range(self.filas):
            for col in range(self.columnas):
                if cuadricula[fila][col] and random.random() < 0.07:
                    cuadricula[fila][col] = False
        return cuadricula

    def _crear_agente(self):
        """Coloca el agente en una celda oscura al azar."""
        celdas_oscuras = [
            (fila, col)
            for fila in range(1, self.filas    - 1)
            for col  in range(1, self.columnas - 1)
            if self.cuadricula[fila][col]
        ]
        posicion = random.choice(celdas_oscuras) if celdas_oscuras \
                   else (self.filas // 2, self.columnas // 2)
        orientacion = random.choice(['Norte', 'Este', 'Sur', 'Oeste'])
        return Agente(posicion[0], posicion[1], orientacion)

    # ── Ciclo de juego ────────────────────────────────────────────

    def paso(self):
        """Ejecuta un ciclo percibir → decidir → ejecutar del agente."""
        with self._candado:
            if self.en_bucle:
                return
            percepcion, acciones, registro, en_bucle = self.agente.paso(
                self.cuadricula, self.filas, self.columnas
            )
            self.en_bucle = en_bucle
            self._agregar_al_registro(percepcion, acciones)

            if en_bucle:
                self.lineas_registro.append("⚠ BUCLE INFINITO detectado — agente detenido.")
                self.corriendo = False

    def _agregar_al_registro(self, percepcion, acciones):
        """Agrega una entrada percepción → acción; marca ↺ si la percepción se repite."""
        orientacion, contacto, piso, izq, centro, der = percepcion

        txt_contacto = 'Contacto'    if contacto else 'Sin contacto'
        txt_piso     = 'Oscuro'      if piso     == OSCURO else 'Claro'
        txt_izq      = 'Oscuro'      if izq      == OSCURO else ('Borde' if izq    == BORDE else 'Claro')
        txt_centro   = 'Oscuro'      if centro   == OSCURO else ('Borde' if centro == BORDE else 'Claro')
        txt_der      = 'Oscuro'      if der      == OSCURO else ('Borde' if der    == BORDE else 'Claro')
        txt_acciones = ' + '.join(acciones)

        es_repetida = percepcion in self._ventana_percepciones
        self._ventana_percepciones.append(percepcion)

        prefijo    = '↺' if es_repetida else ' '
        percep_str = (
            f"{prefijo}[{self.agente.num_iteraciones:04d}] "
            f"{orientacion} | {txt_contacto} | {txt_piso} | "
            f"{txt_izq}, {txt_centro}, {txt_der}"
        )
        linea = f"{percep_str} → {txt_acciones}"

        self.lineas_registro.append(linea)
        if len(self.lineas_registro) > MAX_LINEAS_REGISTRO:
            self.lineas_registro = self.lineas_registro[-TRIM_LINEAS_REGISTRO:]

    def reiniciar(self):
        """Reinicia el entorno y el agente con un nuevo mapa."""
        with self._candado:
            self._reiniciar()

    # ── Consultas de estado ───────────────────────────────────────

    def obtener_estadisticos(self):
        """Devuelve dict con estadísticos completos del agente y el entorno."""
        with self._candado:
            estadisticas = self.agente.estadisticos()
            estadisticas['en_bucle']     = self.en_bucle
            estadisticas['en_linea']     = self.cuadricula[self.agente.fila][self.agente.columna]
            estadisticas['campo_visual'] = self._campo_visual()
            return estadisticas

    def obtener_registro(self, cantidad=60):
        """Devuelve las últimas N líneas del registro."""
        return self.lineas_registro[-cantidad:]

    def _campo_visual(self):
        """
        Cuadrícula 3×3 que refleja la percepción del agente.
        Fila 0 = frente (cámaras), Fila 1 = laterales + agente, Fila 2 = trasera.
        """
        fila        = self.agente.fila
        columna     = self.agente.columna
        orientacion = self.agente.orientacion
        posiciones_camara = self._obtener_posiciones_camara(fila, columna, orientacion)
        return self._construir_cuadricula_visual(fila, columna, orientacion, posiciones_camara)

    def _obtener_posiciones_camara(self, fila, columna, orientacion):
        if orientacion == 'Norte':
            return [(fila-1, columna-1), (fila-1, columna), (fila-1, columna+1)]
        elif orientacion == 'Este':
            return [(fila-1, columna+1), (fila,   columna+1), (fila+1, columna+1)]
        elif orientacion == 'Sur':
            return [(fila+1, columna+1), (fila+1, columna), (fila+1, columna-1)]
        else:  # Oeste
            return [(fila+1, columna-1), (fila,   columna-1), (fila-1, columna-1)]

    def _construir_cuadricula_visual(self, fila, columna, orientacion, camaras):
        cam  = camaras
        if orientacion == 'Norte':
            return [
                [self._valor_visual(*cam[0], True),  self._valor_visual(*cam[1], True),  self._valor_visual(*cam[2], True)],
                [self._valor_visual(fila, columna-1), 'agente',                           self._valor_visual(fila, columna+1)],
                [self._valor_visual(fila+1, columna-1), self._valor_visual(fila+1, columna), self._valor_visual(fila+1, columna+1)],
            ]
        elif orientacion == 'Este':
            return [
                [self._valor_visual(fila-1, columna),   self._valor_visual(fila-1, columna+1), self._valor_visual(*cam[0], True)],
                [self._valor_visual(fila,   columna-1),  'agente',                              self._valor_visual(*cam[1], True)],
                [self._valor_visual(fila+1, columna),   self._valor_visual(fila+1, columna+1), self._valor_visual(*cam[2], True)],
            ]
        elif orientacion == 'Sur':
            return [
                [self._valor_visual(fila-1, columna-1), self._valor_visual(fila-1, columna),   self._valor_visual(fila-1, columna+1)],
                [self._valor_visual(fila,   columna+1),  'agente',                              self._valor_visual(fila,   columna-1)],
                [self._valor_visual(*cam[2], True),      self._valor_visual(*cam[1], True),     self._valor_visual(*cam[0], True)],
            ]
        else:  # Oeste
            return [
                [self._valor_visual(*cam[2], True),      self._valor_visual(fila-1, columna),   self._valor_visual(fila-1, columna+1)],
                [self._valor_visual(*cam[1], True),       'agente',                              self._valor_visual(fila,   columna+1)],
                [self._valor_visual(*cam[0], True),      self._valor_visual(fila+1, columna),   self._valor_visual(fila+1, columna+1)],
            ]

    def _valor_visual(self, pos_fila, pos_col, es_camara=False):
        """Devuelve el identificador de celda para el campo visual."""
        fuera = (pos_fila < 0 or pos_fila >= self.filas or
                 pos_col  < 0 or pos_col  >= self.columnas)
        es_pared = (not fuera) and (
            pos_fila == 0 or pos_fila == self.filas - 1 or
            pos_col  == 0 or pos_col  == self.columnas - 1
        )
        if fuera or es_pared:
            return 'cam_borde' if es_camara else 'exterior'
        es_oscuro = self.cuadricula[pos_fila][pos_col]
        if es_camara:
            return 'cam_oscuro' if es_oscuro else 'cam_claro'
        return 'oscuro' if es_oscuro else 'claro'

    # ── Renderizado ───────────────────────────────────────────────

    def renderizar_cuadro(self):
        """Captura el estado actual y devuelve un frame JPEG."""
        with self._candado:
            return self._renderizador.renderizar(self.cuadricula, self.agente)
