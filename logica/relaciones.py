"""Relaciones entre personajes (3.8): grafo DIRIGIDO y ponderado.

afinidad(A -> B) es lo que A siente por B (-100 a 100). No es mutua: son
dos aristas distintas. No es un atributo del personaje porque no es de uno,
es de un par.
"""
from .grafo import Grafo

MIN_AFINIDAD, MAX_AFINIDAD = -100, 100
UMBRAL_VINCULO = 50


def _limitar(valor):
    return max(MIN_AFINIDAD, min(MAX_AFINIDAD, valor))


class Relaciones:
    def __init__(self):
        self.grafo = Grafo(dirigido=True)

    def fijar(self, a, b, afinidad, tipo="amistad"):
        afinidad = _limitar(afinidad)
        e = self.grafo.arista(a, b)
        if e is None:
            self.grafo.agregar_arista(a, b, afinidad, tipo=tipo)
        else:
            e.peso, e.datos["tipo"] = afinidad, tipo

    def afinidad(self, a, b):
        e = self.grafo.arista(a, b)
        return e.peso if e else 0

    def cambiar(self, a, b, delta):
        """Las respuestas de las conversaciones llaman a esto."""
        e = self.grafo.arista(a, b)
        if e is None:
            self.fijar(a, b, delta)
        else:
            e.peso = _limitar(e.peso + delta)

    def subgrafo(self, nombres):
        """Solo las aristas ENTRE los nombres dados (el equipo). Devuelve
        {(a, b): afinidad}. O(k * grado)."""
        conjunto = set(nombres)
        return {(a, e.destino): e.peso
                for a in conjunto
                for e in self.grafo.vecinos(a) if e.destino in conjunto}

    def conocidos(self, desde):
        """BFS por aristas de afinidad positiva: 'amigos de amigos'.
        Es el MISMO bfs del mundo, con otro filtro."""
        saltos = self.grafo.bfs(desde, lambda e: e.peso > 0)
        saltos.pop(desde, None)
        return saltos

    def validar(self):
        """Afinidades fuera de rango: la base no lo controla, lo controlamos aca."""
        return [(a, e.destino, e.peso)
                for a in self.grafo.nodos() for e in self.grafo.vecinos(a)
                if not MIN_AFINIDAD <= e.peso <= MAX_AFINIDAD]
