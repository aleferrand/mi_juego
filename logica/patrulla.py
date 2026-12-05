"""Enemigos que patrullan por NODOS del mapa (sin pygame).

Cada zona tiene una red de puntos de paso (waypoints): un GRAFO no dirigido
(el mismo `Grafo` del mundo) cuyos nodos son puntos libres de obstaculos y cuyas
aristas son los tramos entre puntos vecinos por los que se puede caminar en
linea recta sin chocar. Un enemigo esta siempre en un nodo o yendo hacia el
siguiente: al llegar elige uno de los nodos vecinos (sin volver por donde vino,
si puede) y sigue.

Reutiliza el BFS del grafo para quedarse con la parte conectada mas grande de la
red: asi un enemigo nunca aparece en un rincon aislado.
"""
import math
import random

from .grafo import Grafo


def _choca(x, y, radio, obstaculos):
    for ox, oy, ow, oh in obstaculos:
        if x + radio > ox and x - radio < ox + ow and y + radio > oy and y - radio < oy + oh:
            return True
    return False


def _segmento_libre(a, b, radio, obstaculos, paso=10):
    d = math.dist(a, b)
    n = max(1, int(d / paso))
    return not any(_choca(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n,
                          radio, obstaculos) for i in range(n + 1))


class RedNodos:
    def __init__(self, ancho, alto, obstaculos, paso=100, margen=70, radio=18):
        self.grafo = Grafo(dirigido=False)
        self.pos = {}                                  # nodo -> (x, y)
        self.radio = radio
        xs = list(range(margen, ancho - margen + 1, paso))
        ys = list(range(margen, alto - margen + 1, paso))
        for j, y in enumerate(ys):
            for i, x in enumerate(xs):
                if not _choca(x, y, radio, obstaculos):
                    self.pos[(i, j)] = (x, y)
                    self.grafo.agregar_nodo((i, j))
        for (i, j), p in self.pos.items():
            for di, dj in ((1, 0), (0, 1)):
                v = (i + di, j + dj)
                if v in self.pos and _segmento_libre(p, self.pos[v], radio, obstaculos):
                    self.grafo.agregar_arista((i, j), v, math.dist(p, self.pos[v]))

    def componente_mayor(self):
        """Los nodos de la parte conectada mas grande (BFS desde cada nodo sin visitar)."""
        vistos, mejor = set(), []
        for n in self.grafo.nodos():
            if n in vistos:
                continue
            comp = list(self.grafo.bfs(n))
            vistos.update(comp)
            if len(comp) > len(mejor):
                mejor = comp
        return mejor

    def nodo_cercano(self, punto):
        """El nodo (de la parte conectada) mas cerca de `punto`."""
        comp = self.componente_mayor()
        return min(comp, key=lambda n: math.dist(self.pos[n], punto)) if comp else None

    def nodo_lejos_de(self, punto, minimo, rng):
        """Un nodo (de la parte conectada) a al menos `minimo` px de `punto`."""
        comp = self.componente_mayor()
        lejos = [n for n in comp if math.dist(self.pos[n], punto) >= minimo]
        return rng.choice(lejos or comp) if comp else None


class RedLaberinto(RedNodos):
    """La red de nodos ES el laberinto: un nodo por celda (en su centro) y las aristas son
    los pasajes abiertos. Asi un enemigo recorre el mapa sin atravesar nunca una pared."""

    def __init__(self, grafo, centros, radio=18):
        self.grafo = grafo
        self.pos = {n: centros[n] for n in grafo.nodos()}
        self.radio = radio


class Patrulla:
    def __init__(self, red, nodo_inicio, vel=70.0, rng=None, espera=0.35):
        self.red, self.vel, self.espera = red, vel, espera
        self.rng = rng or random.Random()
        self.nodo, self.previo = nodo_inicio, None
        self.x, self.y = red.pos[nodo_inicio]
        self.objetivo = self._elegir()
        self.pausa = 0.0
        self.dir = 1

    def _elegir(self):
        vecinos = [e.destino for e in self.red.grafo.vecinos(self.nodo)]
        if not vecinos:
            return self.nodo
        return self.rng.choice([v for v in vecinos if v != self.previo] or vecinos)

    def actualizar(self, dt):
        if self.pausa > 0:
            self.pausa -= dt
            return
        if self.objetivo == self.nodo:
            self.objetivo = self._elegir()
            return
        tx, ty = self.red.pos[self.objetivo]
        d = math.hypot(tx - self.x, ty - self.y)
        paso = self.vel * dt
        if tx != self.x:
            self.dir = 1 if tx > self.x else -1
        if d <= paso:                                   # llego al nodo
            self.x, self.y = tx, ty
            self.previo, self.nodo = self.nodo, self.objetivo
            self.objetivo = self._elegir()
            self.pausa = self.espera
        else:
            self.x += (tx - self.x) / d * paso
            self.y += (ty - self.y) / d * paso
