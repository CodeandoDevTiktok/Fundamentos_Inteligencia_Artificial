"""
Configuración central — Agente Seguidor de Líneas
Tarea 3 · Fundamentos de Inteligencia Artificial

Único punto de verdad para todas las constantes del sistema.
Ningún otro módulo define valores mágicos: todo parte de aquí.
"""

# ── Pygame headless (sin pantalla física) ────────────────────────
SDL_CONTROLADOR_VIDEO = "dummy"
SDL_CONTROLADOR_AUDIO = "dummy"

# ── Dimensiones de la cuadrícula ─────────────────────────────────
FILAS = 18
COLUMNAS = 22
CELDA = 30  # píxeles por celda

# ── Temporización ────────────────────────────────────────────────
RETARDO_POR_DEFECTO = 0.25  # segundos entre pasos del agente
CUADROS_POR_SEGUNDO = 25  # FPS del stream MJPEG

# ── Servidor Flask ───────────────────────────────────────────────
SERVIDOR = "0.0.0.0"
PUERTO = 5000

# ── Dominio del agente ───────────────────────────────────────────
ORIENTACIONES = ["Norte", "Este", "Sur", "Oeste"]
ORIENT_SIMBOLO = {"Norte": "▲", "Este": "►", "Sur": "▼", "Oeste": "◄"}
DELTAS = {"Norte": (-1, 0), "Este": (0, 1), "Sur": (1, 0), "Oeste": (0, -1)}

OSCURO = "Oscuro"
CLARO = "Claro"
BORDE = "Borde"

AVANZAR = "Avanzar"
ROTAR_HORARIO = "Rotar-90"
ROTAR_ANTIHORARIO = "Rotar+90"

# ── Detección de bucle infinito ──────────────────────────────────
VENTANA_BUCLE = 50  # últimos N estados a analizar
UMBRAL_ESTADOS_UNICOS = 5  # si hay menos de N únicos → bucle

# ── Log del agente ───────────────────────────────────────────────
MAX_LINEAS_REGISTRO = 200  # máximo de líneas antes de podar
TRIM_LINEAS_REGISTRO = 150  # cuántas conservar tras la poda

# ── Paleta de colores Pygame (RGB) ───────────────────────────────
C_FONDO = (13, 17, 23)
C_PARED = (38, 42, 52)  # fondo de celda pared (borde del mapa)
C_PARED_RAYA = (65, 72, 90)  # color de las rayas diagonales
C_LINEA = (40, 40, 40)
C_CLARO = (210, 210, 195)
C_AGENTE = (30, 120, 200)
C_AGENTE_BORDE = (10, 60, 140)
C_CAM_OSCURO = (180, 120, 0)
C_CAM_CLARO = (120, 180, 120)
C_CAM_BORDE = (180, 40, 60)
C_CUADRICULA = (50, 55, 70)
C_PANEL = (22, 26, 42)
C_TITULO = (255, 209, 80)
C_VALOR = (80, 210, 150)
C_CHOQUE = (239, 71, 111)
C_BIEN = (6, 214, 160)
C_TENUE = (120, 130, 150)

# ── Propiedades REAS del ambiente (texto estático) ───────────────
REAS = [
    ("Observable", "Parcial"),
    ("Determinsta", "Sí"),
    ("Episódico", "No (secuenc.)"),
    ("Dinámico", "No (estático)"),
    ("Discreto", "Sí"),
]
