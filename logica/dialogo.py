"""Las conversaciones (3.1): un ARBOL.

Cada nodo es lo que dice un personaje; cada arista es una respuesta del
jugador con su cambio de afinidad. A diferencia de la historia, a cada
linea se llega de una sola manera (un solo padre), por eso es un arbol.

Las hojas terminan la charla con un desenlace: reclutar, irse, pasar o
combate. 'reclutar' solo se concreta si la afinidad final es >= 50.
"""

UMBRAL_RECLUTAR = 50
DESENLACES = ("reclutar", "irse", "pasar", "combate")


class DialogoInvalido(Exception):
    pass


class Respuesta:
    def __init__(self, texto, delta, hijo):
        self.texto = texto
        self.delta = delta     # cuanto suma o resta a la afinidad del personaje
        self.hijo = hijo


class NodoDialogo:
    def __init__(self, hablante, texto, respuestas=None, final=None):
        self.hablante = hablante
        self.texto = texto
        self.respuestas = list(respuestas or [])
        self.final = final     # desenlace, solo en las hojas

    @property
    def es_hoja(self):
        return not self.respuestas


def desde_dict(d):
    """Arma el arbol desde datos anidados (asi vendria de la base)."""
    return NodoDialogo(
        d["hablante"], d["texto"],
        [Respuesta(r["texto"], r["delta"], desde_dict(r["hijo"])) for r in d["respuestas"]],
        d.get("final"))


def _limitar(x):
    return max(-100, min(100, x))


# ------------------------------------------------------------------ validar
def validar_arbol(raiz):
    """Cada nodo con un solo padre y sin ciclos: si al recorrer vemos el
    mismo objeto dos veces, no es un arbol. Las hojas necesitan desenlace."""
    vistos = set()

    def visitar(n):
        if id(n) in vistos:
            raise DialogoInvalido(f"'{n.texto}' tiene mas de un padre o forma un ciclo")
        vistos.add(id(n))
        if n.es_hoja and n.final not in DESENLACES:
            raise DialogoInvalido(f"La hoja '{n.texto}' no tiene un desenlace valido")
        for r in n.respuestas:
            visitar(r.hijo)

    visitar(raiz)


# ---------------------------------------------------------------- recursion
def profundidad(nodo):
    """Cantidad de respuestas en el camino mas largo."""
    if nodo.es_hoja:
        return 0
    return 1 + max(profundidad(r.hijo) for r in nodo.respuestas)


def delta_maximo(nodo):
    """El mejor camino: la mayor suma de cambios de afinidad."""
    if nodo.es_hoja:
        return 0
    return max(r.delta + delta_maximo(r.hijo) for r in nodo.respuestas)


def delta_minimo(nodo):
    """El peor camino."""
    if nodo.es_hoja:
        return 0
    return min(r.delta + delta_minimo(r.hijo) for r in nodo.respuestas)


def afinidad_maxima(raiz, inicial):
    return _limitar(inicial + delta_maximo(raiz))


def afinidad_minima(raiz, inicial):
    return _limitar(inicial + delta_minimo(raiz))


def contar_reclutamientos(nodo, afinidad):
    """Cuantas hojas terminan en reclutamiento, arrastrando la afinidad
    acumulada por el camino."""
    if nodo.es_hoja:
        return int(nodo.final == "reclutar" and _limitar(afinidad) >= UMBRAL_RECLUTAR)
    return sum(contar_reclutamientos(r.hijo, afinidad + r.delta) for r in nodo.respuestas)


# ------------------------------------------------------------ en curso
class Conversacion:
    """Una charla en marcha: lleva el nodo actual y la afinidad."""

    def __init__(self, raiz, npc, afinidad_inicial=0):
        validar_arbol(raiz)
        self.raiz = raiz
        self.npc = npc
        self.afinidad_inicial = afinidad_inicial
        self.afinidad = afinidad_inicial
        self.actual = raiz
        self.camino = []        # respuestas elegidas (para el evento de la pila)

    @property
    def terminada(self):
        return self.actual.es_hoja

    def responder(self, indice):
        if self.terminada:
            raise DialogoInvalido("La conversacion ya termino")
        r = self.actual.respuestas[indice]
        self.afinidad = _limitar(self.afinidad + r.delta)
        self.camino.append(r.texto)
        self.actual = r.hijo
        return self.actual

    @property
    def cambio_afinidad(self):
        return self.afinidad - self.afinidad_inicial

    @property
    def resultado(self):
        if not self.terminada:
            return None
        if self.actual.final == "reclutar" and self.afinidad < UMBRAL_RECLUTAR:
            return "irse"          # sin afinidad suficiente no se suma
        return self.actual.final
