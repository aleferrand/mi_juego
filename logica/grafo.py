"""Grafo con lista de adyacencia: un diccionario de listas (3.2 y 3.8).

Sirve para el mundo (no dirigido, peso = dias) y para las relaciones
(dirigido, peso = afinidad). BFS y Dijkstra estan escritos a mano: no se
usa networkx ni nada que resuelva el algoritmo.

Por que lista de adyacencia y no matriz: el mundo tiene pocos caminos
comparados con los pares posibles de lugares (grafo ralo). La lista ocupa
O(V + E) y recorrer los vecinos de un nodo cuesta O(grado); la matriz
ocuparia O(V^2) y recorrer vecinos seria O(V).
"""
from collections import deque
import heapq
from itertools import count


class Arista:
    """Una arista saliente. `datos` guarda lo propio de cada uso
    (requisito, bloqueado, tipo de relacion...)."""

    def __init__(self, destino, peso=1, **datos):
        self.destino = destino
        self.peso = peso
        self.datos = datos

    def __repr__(self):
        return f"Arista(->{self.destino}, {self.peso}, {self.datos})"


class Grafo:
    def __init__(self, dirigido=False):
        self.dirigido = dirigido
        self.ady = {}  # nodo -> [Arista, ...]

    def agregar_nodo(self, nodo):
        self.ady.setdefault(nodo, [])

    def agregar_arista(self, a, b, peso=1, **datos):
        """O(1). En un grafo no dirigido se guardan las dos direcciones
        (cada una con su propio dict de datos, copiado)."""
        self.agregar_nodo(a)
        self.agregar_nodo(b)
        self.ady[a].append(Arista(b, peso, **datos))
        if not self.dirigido:
            self.ady[b].append(Arista(a, peso, **datos))

    def arista(self, a, b):
        """La arista a -> b, o None. O(grado de a)."""
        for e in self.ady.get(a, []):
            if e.destino == b:
                return e
        return None

    def vecinos(self, nodo):
        return self.ady.get(nodo, [])

    def nodos(self):
        return list(self.ady)

    # ---------------------------------------------------------------- BFS
    def bfs(self, inicio, puede_cruzar=None):
        """Que nodos se alcanzan desde `inicio`. O(V + E).

        puede_cruzar(arista) -> bool permite ignorar aristas (por ejemplo
        los caminos bloqueados, o las afinidades negativas).
        Devuelve {nodo: saltos}, en orden de descubrimiento.
        """
        if inicio not in self.ady:
            return {}
        saltos = {inicio: 0}
        cola = deque([inicio])
        while cola:
            actual = cola.popleft()
            for e in self.ady[actual]:
                if puede_cruzar is not None and not puede_cruzar(e):
                    continue
                if e.destino not in saltos:
                    saltos[e.destino] = saltos[actual] + 1
                    cola.append(e.destino)
        return saltos

    # ----------------------------------------------------------- Dijkstra
    def dijkstra(self, inicio, destino, puede_cruzar=None):
        """Ruta de menor peso total. O((V + E) log V) con heap.

        Devuelve (costo, [nodos de la ruta]) o (None, []) si no hay camino.
        Los pesos tienen que ser >= 0 (aca son dias de viaje).
        """
        if inicio not in self.ady or destino not in self.ady:
            return None, []
        dist = {inicio: 0}
        previo = {}
        desempate = count()  # evita comparar nodos si hay empate de distancia
        heap = [(0, next(desempate), inicio)]
        listo = set()
        while heap:
            d, _, actual = heapq.heappop(heap)
            if actual in listo:
                continue
            listo.add(actual)
            if actual == destino:
                break
            for e in self.ady[actual]:
                if puede_cruzar is not None and not puede_cruzar(e):
                    continue
                nueva = d + e.peso
                if e.destino not in dist or nueva < dist[e.destino]:
                    dist[e.destino] = nueva
                    previo[e.destino] = actual
                    heapq.heappush(heap, (nueva, next(desempate), e.destino))
        if destino not in listo:
            return None, []
        ruta = [destino]
        while ruta[-1] != inicio:
            ruta.append(previo[ruta[-1]])
        ruta.reverse()
        return dist[destino], ruta
