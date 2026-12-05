"""Combate contra el jefe (3.7): COLA DE PRIORIDAD (heapq).

Todo el equipo contra una criatura mucho mas fuerte. No se turnan los
equipos: cada combatiente tiene su proximo turno y actua el menor; despues
vuelve a entrar con proximo = ahora + 100 / VEL. Los rapidos actuan mas
seguido. Aca NO hay descanso: la velocidad ya decide cada cuanto se actua.

La tupla del heap es (proximo, contador, combatiente): el contador evita
que heapq compare dos Personajes si empatan en el tiempo (daria error).

El jefe es una maquina de estados con dos fases (al bajar del 50 % de vida
cambia el patron y pega mas fuerte) y tiene ataques de AREA sobre la matriz:
el aliento (toda una fila) y el coletazo (toda una columna).
"""
from collections import deque
import heapq
from itertools import count
import random

from . import dano as formula
from .combate import AccionInvalida, FueraDeAlcance

PATRON = {1: ("golpe", "golpe", "aliento"),
          2: ("golpe", "coletazo", "aliento")}


class CombateJefe:
    def __init__(self, tablero, jefe, rng=None, relaciones=None):
        self.tablero, self.jefe = tablero, jefe
        self.rng = rng or random.Random()
        self.relaciones = relaciones
        self.eventos = deque()
        self._desempate = count()
        self.heap = []
        self.ahora = 0.0
        self.actual = None
        self.fase = 1
        self.turnos_jefe = 0
        for c in tablero.personajes() + [jefe]:
            self._programar(c, 100 / c.vel)

    # ---------------------------------------------------------- la cola
    def _programar(self, combatiente, cuando):
        heapq.heappush(self.heap, (cuando, next(self._desempate), combatiente))

    def siguiente(self):
        """Saca al que le toca (el menor proximo turno). O(log n)."""
        while self.heap:
            t, _, c = heapq.heappop(self.heap)
            if c.vivo:                      # los caidos se descartan al salir
                self.ahora, self.actual = t, c
                return c
        return None

    def terminar(self):
        """El que actuo vuelve a la cola con proximo = ahora + 100 / VEL."""
        c = self.actual
        if c is not None and c.vivo:
            self._programar(c, self.ahora + 100 / c.vel)
        self.actual = None
        g = self.ganador()
        if g:
            self.eventos.append({"tipo": "fin_combate", "ganador": g})

    def orden_proximo(self, n=6):
        """Los proximos n turnos (solo para mostrar; no toca el heap)."""
        return [(round(t, 1), c) for t, _, c in heapq.nsmallest(n + 4, self.heap) if c.vivo][:n]

    def ganador(self):
        if not self.jefe.vivo:
            return "jugadores"
        if self.tablero.perdio():
            return "jefe"
        return None

    # ------------------------------------------------------ utilidades
    def _tirar(self):
        return self.rng.randint(1, 6) + self.rng.randint(1, 6)

    def _vinculo(self, p):
        if self.relaciones is None:
            return 1.0
        pos = neg = False
        for v in self.tablero.vecinos(p):
            a = self.relaciones.afinidad(p.nombre, v.nombre)
            pos |= a >= 50
            neg |= a <= -50
        return 1.1 if pos and not neg else 0.9 if neg and not pos else 1.0

    def _evento_dano(self, atacante, blanco, d, habilidad):
        self.eventos.append({"tipo": "dano", "atacante": atacante.nombre,
                             "blanco": blanco.nombre, "cantidad": d,
                             "pv_restante": blanco.pv, "habilidad": habilidad})
        if not blanco.vivo:
            if blanco is not self.jefe:
                self.tablero.quitar(blanco)
            self.eventos.append({"tipo": "muere", "personaje": blanco.nombre})

    # --------------------------------------------- acciones de los jugadores
    def _validar(self, p):
        if self.actual is not p:
            raise AccionInvalida("No es su turno")

    def atacar(self, p):
        self._validar(p)
        if not p.ataca:
            raise AccionInvalida(f"{p.clase} no ataca")
        dist = self.tablero.fila_efectiva(p.fila) + 1     # el jefe cuenta como fila 0
        if dist > p.alcance:
            raise FueraDeAlcance(f"{p.nombre} no llega (distancia {dist})")
        efic = max(0.0, 1 - p.perdida * (dist - 1))
        d = formula.calcular(p.atq, p.elemento, self.jefe.elemento, self.jefe.defensa,
                             self._tirar(), efic, self._vinculo(p))
        self.jefe.recibir_dano(d)
        self._evento_dano(p, self.jefe, d, "ataque")
        self.terminar()
        return d

    def curar(self, mago, aliado):
        self._validar(mago)
        if mago.clase != "mago" or mago.mana < 20:
            raise AccionInvalida("Solo un mago con 20 de maná puede curar")
        mago.mana -= 20
        c = aliado.curar(25)
        self.eventos.append({"tipo": "cura", "mago": mago.nombre, "aliado": aliado.nombre,
                             "cantidad": c, "pv_restante": aliado.pv})
        mago.mana = min(mago.mana_max, mago.mana + 10)
        self.terminar()
        return c

    def dar_objeto(self, escudero, aliado, item):
        self._validar(escudero)
        if escudero.clase != "escudero":
            raise AccionInvalida("Solo el escudero da objetos")
        c = aliado.curar(item.curacion)
        self.eventos.append({"tipo": "objeto", "aliado": aliado.nombre,
                             "objeto": item.nombre, "cantidad": c,
                             "pv_restante": aliado.pv})
        self.terminar()
        return c

    def esperar(self, p):
        self._validar(p)
        self.eventos.append({"tipo": "espera", "personaje": p.nombre})
        self.terminar()

    # ------------------------------------------------------------ el jefe
    def _fase_actual(self):
        return 2 if self.jefe.pv <= self.jefe.pv_max / 2 else 1

    def turno_jefe(self):
        """Maquina de estados: el patron depende de la fase."""
        self._validar(self.jefe)
        if self._fase_actual() != self.fase:
            self.fase = self._fase_actual()
            self.eventos.append({"tipo": "fase", "fase": self.fase, "jefe": self.jefe.nombre})
        accion = PATRON[self.fase][self.turnos_jefe % 3]
        self.turnos_jefe += 1
        factor_fase = 1.25 if self.fase == 2 else 1.0
        vivos = self.tablero.personajes()
        if accion == "golpe":
            blancos, factor = [self.rng.choice(vivos)], 1.0
        elif accion == "aliento":                   # AREA: toda una fila (la mas poblada)
            fila = max((0, 1), key=lambda f: sum(1 for p in vivos if p.fila == f))
            blancos, factor = [p for p in vivos if p.fila == fila], 0.5
        else:                                       # coletazo: toda una columna
            col = max(range(3), key=lambda c: sum(1 for p in vivos if p.columna == c))
            blancos, factor = [p for p in vivos if p.columna == col], 0.75
        self.eventos.append({"tipo": "accion_jefe", "accion": accion, "jefe": self.jefe.nombre})
        dados = self._tirar()
        for p in blancos:
            d = formula.calcular(self.jefe.atq, self.jefe.elemento, p.elemento,
                                 p.defensa, dados, factor=factor * factor_fase)
            p.recibir_dano(d)
            self._evento_dano(self.jefe, p, d, accion)
        self.terminar()
