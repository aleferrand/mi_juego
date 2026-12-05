"""El mundo (3.2): lugares y caminos sobre un Grafo no dirigido.

Cada camino tiene dias (peso), un requisito para cruzarlo, si esta
bloqueado, y su lista doblemente enlazada de tramos.
"""
from .grafo import Grafo
from .camino import Camino


class Mundo:
    def __init__(self):
        self.grafo = Grafo(dirigido=False)
        self.lugares = {}  # nombre -> {"tipo": ..., "reto": ...}

    def agregar_lugar(self, nombre, tipo="ciudad", reto=None):
        self.lugares[nombre] = {"tipo": tipo, "reto": reto}
        self.grafo.agregar_nodo(nombre)

    def agregar_camino(self, a, b, dias, requisito=None, bloqueado=False, tramos=None):
        """Un camino A-B. Las dos puntas comparten la MISMA lista de tramos
        (es un solo camino fisico), por eso la agregamos ya armada."""
        camino = tramos if tramos is not None else Camino()
        self.grafo.agregar_arista(a, b, dias, requisito=requisito,
                                  bloqueado=bloqueado, tramos=camino, origen=a)
        # agregar_arista copio los datos: compartimos el MISMO objeto de estado
        e1, e2 = self.grafo.arista(a, b), self.grafo.arista(b, a)
        e2.datos = e1.datos  # un solo dict de estado para ambas direcciones
        return camino

    def camino(self, a, b):
        return self.grafo.arista(a, b)

    def desbloquear(self, a, b):
        self.grafo.arista(a, b).datos["bloqueado"] = False

    @staticmethod
    def _libre(arista):
        return not arista.datos.get("bloqueado", False)

    def alcanzables(self, desde):
        """BFS: a que lugares puedo llegar por caminos desbloqueados."""
        return self.grafo.bfs(desde, self._libre)

    def ruta_mas_corta(self, desde, hasta):
        """Dijkstra por caminos desbloqueados: (dias, [lugares])."""
        return self.grafo.dijkstra(desde, hasta, self._libre)
