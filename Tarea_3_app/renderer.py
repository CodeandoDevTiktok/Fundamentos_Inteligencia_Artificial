"""
Renderizador Pygame — Agente Seguidor de Líneas
Responsabilidad única: convertir el estado del juego en un frame JPEG.
Solo dibuja la cuadrícula y el agente. El panel de estadísticas
se muestra en la interfaz web (panel lateral derecho).
"""

import io
import pygame

from config import (
    CELDA, ORIENT_SIMBOLO, OSCURO, CLARO, BORDE,
    C_FONDO, C_LINEA, C_CLARO,
    C_PARED, C_PARED_RAYA,
    C_AGENTE, C_AGENTE_BORDE,
    C_CAM_OSCURO, C_CAM_CLARO, C_CAM_BORDE,
    C_CUADRICULA, C_CHOQUE,
)


class Renderizador:
    """
    Encapsula la superficie Pygame y las fuentes tipográficas.
    Produce frames JPEG a partir del estado del juego.
    """

    def __init__(self, filas, columnas):
        pygame.init()
        self.filas    = filas
        self.columnas = columnas
        self.ancho    = columnas * CELDA
        self.alto     = filas   * CELDA

        self.superficie = pygame.Surface((self.ancho, self.alto))
        self.fuente_xs  = pygame.font.SysFont('monospace', 10)

    # ── Punto de entrada ─────────────────────────────────────────

    def renderizar(self, cuadricula, agente):
        """Dibuja el estado completo y devuelve bytes JPEG."""
        self.superficie.fill(C_FONDO)
        self._dibujar_cuadricula(self.superficie, cuadricula)
        self._dibujar_agente(self.superficie, agente, cuadricula)

        buffer = io.BytesIO()
        pygame.image.save(self.superficie, buffer, 'JPEG')
        buffer.seek(0)
        return buffer.read()

    # ── Cuadrícula ───────────────────────────────────────────────

    def _dibujar_cuadricula(self, superficie, cuadricula):
        for fila in range(self.filas):
            for col in range(self.columnas):
                es_pared = (fila == 0 or fila == self.filas - 1 or
                            col  == 0 or col  == self.columnas - 1)
                if es_pared:
                    self._dibujar_celda_pared(superficie, fila, col)
                else:
                    color = C_LINEA if cuadricula[fila][col] else C_CLARO
                    pygame.draw.rect(superficie, color,
                                     (col * CELDA, fila * CELDA, CELDA - 1, CELDA - 1))

        for fila in range(self.filas + 1):
            pygame.draw.line(superficie, C_CUADRICULA,
                             (0, fila * CELDA), (self.columnas * CELDA, fila * CELDA))
        for col in range(self.columnas + 1):
            pygame.draw.line(superficie, C_CUADRICULA,
                             (col * CELDA, 0), (col * CELDA, self.alto))

    def _dibujar_celda_pared(self, superficie, fila, col):
        """Dibuja una celda de pared con patrón de rayas horizontales."""
        x = col  * CELDA
        y = fila * CELDA
        w = CELDA - 1
        h = CELDA - 1
        pygame.draw.rect(superficie, C_PARED, (x, y, w, h))
        paso = 5
        for dy in range(paso, h, paso):
            pygame.draw.line(superficie, C_PARED_RAYA,
                             (x, y + dy), (x + w - 1, y + dy), 1)

    # ── Agente y cámaras ─────────────────────────────────────────

    def _dibujar_agente(self, superficie, agente, cuadricula):
        origen_x   = agente.columna * CELDA
        origen_y   = agente.fila    * CELDA
        margen     = int(CELDA * 0.125)
        tam_cuerpo = int(CELDA * 0.75)

        rect_cuerpo = pygame.Rect(origen_x + margen, origen_y + margen,
                                  tam_cuerpo, tam_cuerpo)
        pygame.draw.rect(superficie, C_AGENTE, rect_cuerpo, border_radius=3)

        color_borde = C_CHOQUE if agente.contacto else C_AGENTE_BORDE
        pygame.draw.rect(superficie, color_borde, rect_cuerpo, 2, border_radius=3)

        self._dibujar_flecha_orientacion(superficie, origen_x, origen_y,
                                         agente.orientacion)
        self._dibujar_camaras(superficie, agente, cuadricula)

    def _dibujar_flecha_orientacion(self, superficie, origen_x, origen_y, orientacion):
        cx = origen_x + CELDA // 2
        cy = origen_y + CELDA // 2
        puntos = {
            'Norte': [(cx, cy-7), (cx-5, cy+4), (cx+5, cy+4)],
            'Este':  [(cx+7, cy), (cx-4, cy-5), (cx-4, cy+5)],
            'Sur':   [(cx, cy+7), (cx-5, cy-4), (cx+5, cy-4)],
            'Oeste': [(cx-7, cy), (cx+4, cy-5), (cx+4, cy+5)],
        }
        pygame.draw.polygon(superficie, (255, 255, 255), puntos[orientacion])

    def _dibujar_camaras(self, superficie, agente, cuadricula):
        posiciones     = self._posiciones_camara(agente)
        colores_camara = {OSCURO: C_CAM_OSCURO, CLARO: C_CAM_CLARO, BORDE: C_CAM_BORDE}

        for pos_fila, pos_col in posiciones:
            dentro   = 0 <= pos_fila < self.filas and 0 <= pos_col < self.columnas
            es_pared = dentro and (
                pos_fila == 0 or pos_fila == self.filas - 1 or
                pos_col  == 0 or pos_col  == self.columnas - 1
            )
            if not dentro or es_pared:
                valor = BORDE
            else:
                valor = OSCURO if cuadricula[pos_fila][pos_col] else CLARO
            color = colores_camara[valor]
            if dentro:
                self._dibujar_celda_camara(superficie, pos_fila, pos_col, color)

    def _posiciones_camara(self, agente):
        fila = agente.fila
        col  = agente.columna
        mapa = {
            'Norte': [(fila-1, col-1), (fila-1, col),   (fila-1, col+1)],
            'Este':  [(fila-1, col+1), (fila,   col+1), (fila+1, col+1)],
            'Sur':   [(fila+1, col+1), (fila+1, col),   (fila+1, col-1)],
            'Oeste': [(fila+1, col-1), (fila,   col-1), (fila-1, col-1)],
        }
        return mapa[agente.orientacion]

    def _dibujar_celda_camara(self, superficie, pos_fila, pos_col, color):
        rect_x = pos_col * CELDA + 2
        rect_y = pos_fila * CELDA + 2
        tam    = CELDA - 4
        capa   = pygame.Surface((tam, tam), pygame.SRCALPHA)
        capa.fill((*color, 110))
        superficie.blit(capa, (rect_x, rect_y))
        pygame.draw.rect(superficie, color, (rect_x, rect_y, tam, tam), 2)
