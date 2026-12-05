"""Duelo 1 contra 1 (3.6): las primeras peleas, con el caballero (aca, Zalzur) solo.

El orden lo marca la velocidad: cada uno tiene su proximo turno
(proximo += 100 / VEL), igual que el jefe pero con solo dos participantes.
Como el combate por equipos, NO dibuja: anota eventos en una cola.
"""
from collections import deque
import random

from . import dano as formula


class Duelo:
    def __init__(self, heroe, enemigo, rng=None):
        self.heroe, self.enemigo = heroe, enemigo
        self.rng = rng or random.Random()
        self.eventos = deque()
        self.proximo = {"heroe": 100 / heroe.vel, "enemigo": 100 / enemigo.vel}

    @property
    def turno(self):
        """Quien actua ahora: el de menor proximo turno (si empatan, el heroe)."""
        return "heroe" if self.proximo["heroe"] <= self.proximo["enemigo"] else "enemigo"

    def ganador(self):
        if not self.enemigo.vivo:
            return "heroe"
        if not self.heroe.vivo:
            return "enemigo"
        return None

    def _tirar(self):
        return self.rng.randint(1, 6) + self.rng.randint(1, 6)

    def _cerrar(self, quien):
        yo = self.heroe if quien == "heroe" else self.enemigo
        self.proximo[quien] += 100 / yo.vel
        if quien == "heroe" and self.heroe.mana_max:
            self.heroe.mana = min(self.heroe.mana_max, self.heroe.mana + 10)
        if self.ganador():
            self.eventos.append({"tipo": "fin_combate", "ganador": self.ganador()})

    def _golpe(self, atacante, blanco, quien):
        d = formula.calcular(atacante.atq, atacante.elemento, blanco.elemento,
                             blanco.defensa, self._tirar())
        blanco.recibir_dano(d)
        self.eventos.append({"tipo": "dano", "atacante": atacante.nombre,
                             "blanco": blanco.nombre, "cantidad": d,
                             "pv_restante": blanco.pv, "habilidad": "ataque"})
        if not blanco.vivo:
            self.eventos.append({"tipo": "muere", "personaje": blanco.nombre})
        self._cerrar(quien)

    def atacar_heroe(self):
        assert self.turno == "heroe" and not self.ganador()
        self._golpe(self.heroe, self.enemigo, "heroe")

    def curar_heroe(self):
        assert self.turno == "heroe" and not self.ganador()
        if self.heroe.mana < 20:
            raise ValueError("Maná insuficiente")
        self.heroe.mana -= 20
        c = self.heroe.curar(25)
        self.eventos.append({"tipo": "cura", "mago": self.heroe.nombre,
                             "aliado": self.heroe.nombre, "cantidad": c,
                             "pv_restante": self.heroe.pv})
        self._cerrar("heroe")

    def turno_enemigo(self):
        assert self.turno == "enemigo" and not self.ganador()
        self._golpe(self.enemigo, self.heroe, "enemigo")
