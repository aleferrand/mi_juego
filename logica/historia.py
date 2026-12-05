"""La historia (3.1): grafo dirigido SIN ciclos, con nodos propios.

Cada Escena es un nodo con texto, lugar, efectos y opciones; cada Opcion
lleva a otra Escena. Las ramas pueden volver a juntarse (a una escena se
llega desde varias), por eso la escena NO sabe de donde vino el jugador:
eso lo sabe la pila de eventos (partida.py).

Los nodos sin opciones son los finales.
"""


class HistoriaInvalida(Exception):
    pass


class Opcion:
    def __init__(self, texto, destino):
        self.texto = texto
        self.destino = destino      # otra Escena


class Escena:
    def __init__(self, id, texto, lugar=None, efectos=None):
        self.id = id
        self.texto = texto
        self.lugar = lugar
        self.efectos = list(efectos or [])   # dicts: {"tipo": "reclutar", ...}
        self.opciones = []

    @property
    def es_final(self):
        return not self.opciones

    def agregar_opcion(self, texto, destino):
        self.opciones.append(Opcion(texto, destino))

    def __repr__(self):
        return f"Escena({self.id})"


class Historia:
    def __init__(self, escenas, inicio_id):
        self.escenas = {e.id: e for e in escenas}
        self.inicio = self.escenas[inicio_id]

    @classmethod
    def desde_datos(cls, datos, inicio_id):
        """datos: lista de dicts {id, texto, lugar, efectos, opciones: [(texto, id_destino)]}.
        Dos pasadas: primero todos los nodos, despues las aristas (asi una
        opcion puede apuntar a un nodo que aparece mas abajo)."""
        escenas = {d["id"]: Escena(d["id"], d["texto"], d.get("lugar"), d.get("efectos"))
                   for d in datos}
        for d in datos:
            for texto, destino_id in d.get("opciones", []):
                if destino_id not in escenas:
                    raise HistoriaInvalida(
                        f"La opcion '{texto}' de {d['id']} apunta a '{destino_id}', que no existe")
                escenas[d["id"]].agregar_opcion(texto, escenas[destino_id])
        return cls(list(escenas.values()), inicio_id)

    # ------------------------------------------------------------ validar
    def tiene_ciclos(self):
        """DFS que marca los nodos 'en curso': si encuentra una arista a un
        nodo en curso, hay un ciclo. O(V + E)."""
        estado = {}   # id -> "en_curso" | "listo"

        def visitar(escena):
            estado[escena.id] = "en_curso"
            for op in escena.opciones:
                d = op.destino
                if estado.get(d.id) == "en_curso":
                    return True
                if d.id not in estado and visitar(d):
                    return True
            estado[escena.id] = "listo"
            return False

        return any(e.id not in estado and visitar(e) for e in self.escenas.values())

    def alcanzables(self):
        """Ids de las escenas a las que se llega desde el inicio (DFS)."""
        vistos = set()

        def visitar(e):
            if e.id in vistos:
                return
            vistos.add(e.id)
            for op in e.opciones:
                visitar(op.destino)

        visitar(self.inicio)
        return vistos

    def inalcanzables(self):
        return [i for i in self.escenas if i not in self.alcanzables()]

    def validar(self):
        problemas = []
        if self.tiene_ciclos():
            problemas.append("la historia tiene ciclos")
        sueltas = self.inalcanzables()
        if sueltas:
            problemas.append(f"escenas inalcanzables: {sueltas}")
        if not self.finales():
            problemas.append("no hay finales")
        if problemas:
            raise HistoriaInvalida("; ".join(problemas))

    # ------------------------------------------------------------ consultas
    def finales(self):
        return [e for e in self.escenas.values() if e.es_final]

    def entradas(self):
        """Cuantas opciones apuntan a cada escena (para ver cuales se juntan)."""
        n = {i: 0 for i in self.escenas}
        for e in self.escenas.values():
            for op in e.opciones:
                n[op.destino.id] += 1
        return n

    # ---------------------------------------------------------- recursion
    def contar_finales(self, escena=None, visitados=None):
        """Finales DISTINTOS alcanzables desde `escena`. Un final al que se
        llega por dos caminos cuenta una sola vez: por eso el conjunto de
        visitados. O(V + E)."""
        escena = escena or self.inicio
        if visitados is None:
            visitados = set()
        if escena.id in visitados:
            return 0
        visitados.add(escena.id)
        if escena.es_final:
            return 1
        return sum(self.contar_finales(op.destino, visitados) for op in escena.opciones)

    def partida_mas_larga(self, escena=None, memo=None):
        """Cantidad maxima de decisiones desde `escena` hasta un final.
        Recursion con memoria: sin memo se recalcularia la misma sub-historia
        una vez por cada camino que llega a ella (exponencial); con memo,
        cada escena se calcula una sola vez. O(V + E)."""
        escena = escena or self.inicio
        if memo is None:
            memo = {}
        if escena.es_final:
            return 0
        if escena.id not in memo:
            memo[escena.id] = 1 + max(self.partida_mas_larga(op.destino, memo)
                                      for op in escena.opciones)
        return memo[escena.id]

    def contar_caminos(self, escena=None, memo=None):
        """Cuantos caminos distintos hay desde `escena` hasta algun final."""
        escena = escena or self.inicio
        if memo is None:
            memo = {}
        if escena.es_final:
            return 1
        if escena.id not in memo:
            memo[escena.id] = sum(self.contar_caminos(op.destino, memo)
                                  for op in escena.opciones)
        return memo[escena.id]
