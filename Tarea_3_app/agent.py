"""
Agente Seguidor de Líneas — Agente Reflejo Simple
Tarea 3 · Fundamentos de Inteligencia Artificial

Responsabilidad única: toda la lógica del agente.
  - Construcción de la tabla percepción → acción  (TablaPercepcionAccion)
  - Percepción, decisión, ejecución y estadísticos (Agente)

Referencia: Russell & Norvig, Cap. 2 — Figura 2.8 / 2.10
"""

from config import (
    ORIENTACIONES,
    ORIENT_SIMBOLO,
    DELTAS,
    OSCURO,
    CLARO,
    BORDE,
    AVANZAR,
    ROTAR_HORARIO,
    ROTAR_ANTIHORARIO,
    VENTANA_BUCLE,
    UMBRAL_ESTADOS_UNICOS,
)


class TablaPercepcionAccion:
    """
    Construye y expone la tabla de reglas condición-acción del agente reflejo simple.
    Clave : (orientacion, contacto: bool, piso, izq, centro, der)
    Valor : lista de acciones (máximo 2 por regla)

    Sensores del agente (6 percepciones):
      1. Propioceptor      → orientacion (Norte/Este/Sur/Oeste)
      2. Sensor contacto   → contacto    (True/False)
      3. Cámara inferior   → piso        (Oscuro/Claro)
      4. Cámara frontal    → izq, centro, der (Oscuro/Claro/Borde)

    Total de reglas: 4 orientaciones × 2 contacto × 2 piso × 3³ cámaras = 432
    """

    REGLAS: dict = {}
    TOTAL: int = 0

    @classmethod
    def inicializar(cls):
        """Genera las 432 reglas y almacena el total."""
        cls.REGLAS = cls._construir_tabla()
        cls.TOTAL = len(cls.REGLAS)

    @staticmethod
    def _construir_tabla():
        """Itera sobre todas las combinaciones posibles de percepción."""
        tabla = {}
        for orientacion in ORIENTACIONES:
            for piso in [OSCURO, CLARO]:
                for izq in [OSCURO, CLARO, BORDE]:
                    for centro in [OSCURO, CLARO, BORDE]:
                        for der in [OSCURO, CLARO, BORDE]:
                            tabla[(orientacion, True, piso, izq, centro, der)] = [
                                ROTAR_HORARIO
                            ]
                            tabla[(orientacion, False, piso, izq, centro, der)] = (
                                TablaPercepcionAccion._decidir_acciones(
                                    piso, izq, centro, der
                                )
                            )
        return tabla

    @staticmethod
    def _decidir_acciones(piso, izq, centro, der):
        """
        Determina las acciones para una percepción sin contacto activo.

        Prioridad de las cámaras frontales (egocéntricas):
          1. Centro oscuro → avanzar sobre la línea
          2. Izquierda oscura → corregir girando antihorario + avanzar
          3. Derecha oscura   → corregir girando horario   + avanzar
          4. Ninguna cámara ve oscuro:
             - Centro borde (pared al frente) → avanzar → choque detectado
             - Piso oscuro  (aún sobre línea) → avanzar con cautela
             - Piso claro   (perdido, sin pared) → girar horario a buscar

        La orientación forma parte de la clave de percepción pero no altera
        la lógica de decisión: las cámaras son egocéntricas (siempre
        relativas al frente del agente).
        """
        if centro == OSCURO:
            return [AVANZAR]
        if izq == OSCURO:
            return [ROTAR_ANTIHORARIO, AVANZAR]
        if der == OSCURO:
            return [ROTAR_HORARIO, AVANZAR]
        if centro == BORDE or piso == OSCURO:
            return [AVANZAR]
        return [ROTAR_HORARIO]

    @staticmethod
    def descripcion_regla(orientacion, contacto, piso, izq, centro, der):
        """Explica en lenguaje natural por qué se toma la acción."""
        if contacto:
            return f"Choque ({orientacion}) → girar para alejarse del muro"
        base = "Sobre línea" if piso == OSCURO else "Perdido"
        if centro == OSCURO:
            return f"{base} · frente oscuro → avanzar"
        if izq == OSCURO:
            return f"{base} · línea a izquierda → rotar izq + avanzar"
        if der == OSCURO:
            return f"{base} · línea a derecha → rotar der + avanzar"
        if centro == BORDE:
            return f"{base} · pared al frente → avanzar → choque"
        if piso == OSCURO:
            return f"{base} · sin línea al frente → avanzar con cautela"
        return f"{base} · sin línea visible → girar a buscar"

    @classmethod
    def como_filas(cls):
        """Convierte REGLAS en lista de dicts ordenados para la API /tabla."""
        filas = []
        for numero, clave in enumerate(sorted(cls.REGLAS.keys()), start=1):
            orientacion, contacto, piso, izq, centro, der = clave
            filas.append(
                {
                    "num": numero,
                    "orientacion": orientacion,
                    "contacto": "Sí" if contacto else "No",
                    "piso": piso,
                    "izq": izq,
                    "cen": centro,
                    "der": der,
                    "acciones": " + ".join(cls.REGLAS[clave]),
                    "logica": cls.descripcion_regla(
                        orientacion, contacto, piso, izq, centro, der
                    ),
                }
            )
        return filas


TablaPercepcionAccion.inicializar()


# ─────────────────────────────────────────────────────────────────
# Clase Agente
# ─────────────────────────────────────────────────────────────────


class Agente:
    """
    Agente reflejo simple seguidor de líneas.
    Implementa el ciclo: percibir → decidir → ejecutar.
    """

    def __init__(self, fila, columna, orientacion="Norte"):
        self.fila = fila
        self.columna = columna
        self.orientacion = orientacion
        self.contacto = False
        self.posicion_inicial = (fila, columna)

        self.num_iteraciones = 0
        self.num_avances = 0
        self.num_rotaciones = 0
        self.num_choques = 0
        self.pasos_en_linea = 0
        self.pasos_totales = 0
        self.veces_retornado = 0
        self._en_inicio_previo = True  # empieza ahí; no cuenta como retorno

        self.reglas_usadas = set()
        self.historial_estados = []

    # ── Percepción ────────────────────────────────────────────────

    def percibir(self, cuadricula, filas, columnas):
        """Devuelve tupla (orientacion, contacto, piso, izq, centro, der)."""
        piso = OSCURO if cuadricula[self.fila][self.columna] else CLARO
        izq, centro, der = self._celdas_al_frente(cuadricula, filas, columnas)
        return (self.orientacion, self.contacto, piso, izq, centro, der)

    def _celdas_al_frente(self, cuadricula, filas, columnas):
        """Devuelve los valores (izq, centro, der) de las celdas frontales."""
        posiciones = self._posiciones_frontales()
        return tuple(
            self._valor_celda(pf, pc, cuadricula, filas, columnas)
            for pf, pc in posiciones
        )

    def _posiciones_frontales(self):
        """Devuelve las posiciones (fila, col) de izq, centro y der según orientación."""
        fila = self.fila
        col = self.columna
        mapa = {
            "Norte": [(fila - 1, col - 1), (fila - 1, col), (fila - 1, col + 1)],
            "Este": [(fila - 1, col + 1), (fila, col + 1), (fila + 1, col + 1)],
            "Sur": [(fila + 1, col + 1), (fila + 1, col), (fila + 1, col - 1)],
            "Oeste": [(fila + 1, col - 1), (fila, col - 1), (fila - 1, col - 1)],
        }
        return mapa[self.orientacion]

    def _valor_celda(self, pos_fila, pos_col, cuadricula, filas, columnas):
        """Devuelve el estado de una celda según su posición."""
        fuera = pos_fila < 0 or pos_fila >= filas or pos_col < 0 or pos_col >= columnas
        es_pared = (not fuera) and (
            pos_fila == 0
            or pos_fila == filas - 1
            or pos_col == 0
            or pos_col == columnas - 1
        )
        if fuera or es_pared:
            return BORDE
        return OSCURO if cuadricula[pos_fila][pos_col] else CLARO

    # ── Decisión ─────────────────────────────────────────────────

    def decidir(self, percepcion):
        """Consulta la tabla y devuelve la lista de acciones."""
        acciones = TablaPercepcionAccion.REGLAS.get(percepcion, [AVANZAR])
        self.reglas_usadas.add(percepcion)
        return acciones

    # ── Ejecución ─────────────────────────────────────────────────

    def ejecutar(self, acciones, cuadricula, filas, columnas):
        """Ejecuta la lista de acciones y devuelve el registro textual."""
        registro = []
        for accion in acciones:
            if accion == AVANZAR:
                registro += self._ejecutar_avance(cuadricula, filas, columnas)
            elif accion == ROTAR_HORARIO:
                registro += self._ejecutar_rotacion(sentido=+1)
            elif accion == ROTAR_ANTIHORARIO:
                registro += self._ejecutar_rotacion(sentido=-1)
        return registro

    def _ejecutar_avance(self, cuadricula, filas, columnas):
        delta_fila, delta_col = DELTAS[self.orientacion]
        nueva_fila = self.fila + delta_fila
        nueva_col = self.columna + delta_col
        dentro = 0 <= nueva_fila < filas and 0 <= nueva_col < columnas
        es_pared = dentro and (
            nueva_fila == 0
            or nueva_fila == filas - 1
            or nueva_col == 0
            or nueva_col == columnas - 1
        )
        if dentro and not es_pared:
            self.fila = nueva_fila
            self.columna = nueva_col
            self.contacto = False
            self.num_avances += 1
            return [f"Avanzar → ({nueva_fila},{nueva_col})"]
        self.contacto = True
        self.num_choques += 1
        return ["¡Choque con pared!"]

    def _ejecutar_rotacion(self, sentido):
        indice = ORIENTACIONES.index(self.orientacion)
        self.orientacion = ORIENTACIONES[(indice + sentido) % 4]
        self.num_rotaciones += 1
        self.contacto = False
        simbolo = "+90" if sentido == +1 else "-90"
        return [f"Rotar{simbolo} → {self.orientacion}"]

    # ── Paso completo ─────────────────────────────────────────────

    def paso(self, cuadricula, filas, columnas):
        """
        Ciclo completo: percibir → decidir → ejecutar.
        Devuelve (percepcion, acciones, registro, en_bucle).
        """
        self.num_iteraciones += 1
        percepcion = self.percibir(cuadricula, filas, columnas)
        acciones = self.decidir(percepcion)
        registro = self.ejecutar(acciones, cuadricula, filas, columnas)

        self._actualizar_tiempo_en_linea(cuadricula)
        en_bucle = self._detectar_bucle()

        return percepcion, acciones, registro, en_bucle

    def _actualizar_tiempo_en_linea(self, cuadricula):
        if cuadricula[self.fila][self.columna]:
            self.pasos_en_linea += 1
        self.pasos_totales += 1
        self._actualizar_retornos()

    def _actualizar_retornos(self):
        """Cuenta cada nueva visita a la posición inicial (no pasos consecutivos)."""
        en_inicio_ahora = (self.fila, self.columna) == self.posicion_inicial
        if en_inicio_ahora and not self._en_inicio_previo:
            self.veces_retornado += 1
        self._en_inicio_previo = en_inicio_ahora

    def _detectar_bucle(self):
        """Detecta si el agente lleva demasiado tiempo repitiendo estados."""
        estado = (self.fila, self.columna, self.orientacion, self.contacto)
        self.historial_estados.append(estado)
        ventana = self.historial_estados[-VENTANA_BUCLE:]
        return (
            len(ventana) == VENTANA_BUCLE and len(set(ventana)) < UMBRAL_ESTADOS_UNICOS
        )

    # ── Estadísticos ─────────────────────────────────────────────

    def estadisticos(self):
        """Devuelve dict con todos los indicadores de desempeño."""
        desempeno = (
            self.pasos_en_linea / self.pasos_totales * 100
            if self.pasos_totales > 0
            else 0
        )
        return {
            "num_iteraciones": self.num_iteraciones,
            "num_avances": self.num_avances,
            "num_rotaciones": self.num_rotaciones,
            "num_choques": self.num_choques,
            "reglas_usadas": len(self.reglas_usadas),
            "total_reglas": TablaPercepcionAccion.TOTAL,
            "desempeno_pct": round(desempeno, 2),
            "tiempo_en_linea": self.pasos_en_linea,
            "veces_retornado": self.veces_retornado,
            "pos_actual": (self.fila, self.columna),
            "pos_inicial": self.posicion_inicial,
            "orientacion": self.orientacion,
            "simbolo": ORIENT_SIMBOLO[self.orientacion],
            "contacto": self.contacto,
        }
