"""Laberintos para los mapas (sin pygame).

Cada zona y cada tramo de camino es una grilla de celdas. Un laberinto es un GRAFO:
los nodos son las celdas y hay una arista entre dos celdas vecinas cuando entre ellas
hay un pasaje (si no, hay una pared). Se genera con DFS y PILA EXPLICITA (backtracking):

    1. se parte de una celda y se la marca como visitada
    2. mientras haya pila: se mira la celda de arriba; si tiene vecinas sin visitar se
       abre un pasaje a una al azar y se la apila; si no, se desapila (se vuelve atras)

Eso da un laberinto perfecto (un solo camino entre dos celdas cualquiera). Despues
se puede TRENZAR: abrir algunas paredes mas para crear vueltas y caminos alternativos.

Como es el mismo `Grafo` del resto del juego, el BFS y el Dijkstra propios sirven para
comprobar que todo es alcanzable y para encontrar el camino principal.
"""
from .grafo import Grafo

VECINOS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def generar(cols, filas, rng, bloqueadas=frozenset(), trenzado=0.0):
    """Devuelve un Grafo de celdas (columna, fila) con los pasajes abiertos.
    `bloqueadas`: celdas macizas (edificios, rio) que no forman parte del laberinto.
    `trenzado`: probabilidad de abrir cada pared que quedo (0 = laberinto perfecto)."""
    libres = {(c, f) for c in range(cols) for f in range(filas)} - set(bloqueadas)
    g = Grafo(dirigido=False)
    for celda in sorted(libres):
        g.agregar_nodo(celda)
    visitadas = set()
    for inicio in sorted(libres):                  # una region separada por bloques = otro DFS
        if inicio in visitadas:
            continue
        visitadas.add(inicio)
        pila = [inicio]                            # la pila explicita del backtracking
        while pila:
            actual = pila[-1]
            candidatas = [(actual[0] + dc, actual[1] + df) for dc, df in VECINOS
                          if (actual[0] + dc, actual[1] + df) in libres
                          and (actual[0] + dc, actual[1] + df) not in visitadas]
            if candidatas:
                sig = rng.choice(candidatas)
                g.agregar_arista(actual, sig)      # abrir el pasaje
                visitadas.add(sig)
                pila.append(sig)
            else:
                pila.pop()                         # callejon: volver atras
    if trenzado > 0:
        for c in range(cols):
            for f in range(filas):
                for dc, df in ((1, 0), (0, 1)):
                    a, b = (c, f), (c + dc, f + df)
                    if a in libres and b in libres and g.arista(a, b) is None \
                            and rng.random() < trenzado:
                        g.agregar_arista(a, b)
    return g


def muros_de(cols, filas, grafo, celda, grosor, oy=0):
    """Los rectangulos (x, y, ancho, alto) de las paredes: una entre cada par de celdas
    libres vecinas que NO tienen pasaje."""
    res = []
    for c in range(cols):
        for f in range(filas):
            a = (c, f)
            if a not in grafo.ady:
                continue
            for dc, df in ((1, 0), (0, 1)):
                b = (c + dc, f + df)
                if b in grafo.ady and grafo.arista(a, b) is None:
                    if dc:
                        res.append(((c + 1) * celda - grosor // 2, oy + f * celda - grosor // 2,
                                    grosor, celda + grosor))
                    else:
                        res.append((c * celda - grosor // 2, oy + (f + 1) * celda - grosor // 2,
                                    celda + grosor, grosor))
    return res


def callejones(grafo):
    """Celdas con un solo pasaje (los finales de rama)."""
    return sorted(n for n in grafo.nodos() if len(grafo.vecinos(n)) == 1)
