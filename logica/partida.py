"""La partida (3.1): una PILA de eventos.

Cada cosa que pasa (decision, charla, combate, reclutamiento...) se apila
con sus personajes y su lugar. De abajo hacia arriba es la cronica.

Deshacer = desapilar hasta la ultima decision. Para no tener que escribir
el 'inverso' de cada efecto, el estado (equipo, items, afinidades...) se
RECONSTRUYE volviendo a recorrer los eventos que quedaron. Es la misma
operacion que cargar una partida guardada.
"""
from dataclasses import dataclass, field, asdict

MAX_EQUIPO = 6


class PartidaError(Exception):
    pass


@dataclass
class Evento:
    tipo: str                    # decision, charla, combate, reclutamiento, objeto, mundo, final
    descripcion: str
    personajes: tuple = ()
    lugar: str | None = None
    efecto: dict | None = None   # lo que cambia en el estado (se re-aplica al reconstruir)
    datos: dict = field(default_factory=dict)


class Estado:
    """Todo lo que se puede reconstruir a partir de los eventos."""

    def __init__(self):
        self.equipo = []               # nombres (el Equipo real de 6 lugares lo arma la pantalla)
        self.items = []
        self.afinidades = {}           # (de, hacia) -> cambio acumulado
        self.caminos_abiertos = set()  # frozenset({lugar_a, lugar_b})
        self.cambios_tramos = []       # tramos agregados o eliminados
        self.dias = 0
        self.caminos_recorridos = set()   # caminos que ya se caminaron completos
        self.recogidos = set()            # cofres ya abiertos
        self.derrotados = set()           # enemigos del mapa ya vencidos (no vuelven)

    def aplicar(self, e):
        t = e["tipo"]
        if t == "reclutar":
            nombre, reemplaza = e["nombre"], e.get("reemplaza")
            if nombre in self.equipo:
                return
            if reemplaza:
                self.equipo[self.equipo.index(reemplaza)] = nombre
            elif len(self.equipo) >= MAX_EQUIPO:
                raise PartidaError("El equipo esta lleno: hay que reemplazar a alguien")
            else:
                self.equipo.append(nombre)
        elif t == "dar_item":
            self.items.append(e["nombre"])
        elif t == "derrotar":
            self.derrotados.add(e["id"])
        elif t == "recoger":
            self.items.append(e["nombre"])
            self.recogidos.add(e["id"])
        elif t == "gastar_item":
            if e["nombre"] in self.items:
                self.items.remove(e["nombre"])
        elif t == "abrir_camino":
            self.caminos_abiertos.add(frozenset((e["a"], e["b"])))
        elif t in ("agregar_tramo", "eliminar_tramo"):
            self.cambios_tramos.append(dict(e))
        elif t == "afinidad":
            k = (e["a"], e["b"])
            self.afinidades[k] = self.afinidades.get(k, 0) + e["delta"]
        elif t == "viaje":
            self.dias += e["dias"]
            for a, b in e.get("tramos", []):
                self.caminos_recorridos.add(frozenset((a, b)))
        else:
            raise PartidaError(f"Efecto desconocido: {t}")


# efectos que NO se aplican solos: los resuelve una pantalla (combate o charla)
PENDIENTES = ("combate", "conversacion", "guion")


class Partida:
    def __init__(self, historia, nombre="Partida"):
        self.historia = historia
        self.nombre = nombre
        self.pila = []                  # list usada como pila: append = apilar, pop = desapilar
        self.estado = Estado()
        self.actual = historia.inicio
        self.pendientes = []
        self.finales_vistos = set()     # "descubriste 2 de 4 finales"

    @classmethod
    def nueva(cls, historia, nombre="Partida", equipo_inicial=()):
        p = cls(historia, nombre)
        for nombre_pj in equipo_inicial:
            p._aplicar_y_apilar({"tipo": "reclutar", "nombre": nombre_pj},
                                "reclutamiento", f"{nombre_pj} empieza la aventura", None)
        p._entrar(historia.inicio)
        return p

    # ------------------------------------------------------------ pila
    def _apilar(self, tipo, descripcion, lugar=None, efecto=None, **datos):
        self.pila.append(Evento(tipo, descripcion, tuple(self.estado.equipo),
                                lugar, efecto, datos))

    def _aplicar_y_apilar(self, efecto, tipo, descripcion, lugar, **datos):
        self.estado.aplicar(efecto)          # si falla, no se apila nada
        self._apilar(tipo, descripcion, lugar, efecto, **datos)

    def cronica(self):
        """De abajo (el inicio) hacia arriba (donde esta el jugador)."""
        return list(self.pila)

    def cima(self):
        return self.pila[-1] if self.pila else None

    # ------------------------------------------------------------ avanzar
    def _entrar(self, escena):
        self.actual = escena
        for ef in escena.efectos:
            if ef["tipo"] in PENDIENTES:
                self.pendientes.append(ef)
                continue
            tipo = {"reclutar": "reclutamiento", "dar_item": "objeto"}.get(ef["tipo"], "mundo")
            self._aplicar_y_apilar(ef, tipo, f"{escena.id}: {ef['tipo']}", escena.lugar)
        if escena.es_final:
            self.finales_vistos.add(escena.id)
            self._apilar("final", f"Final: {escena.id}", escena.lugar)

    def elegir(self, indice):
        if self.pendientes:
            raise PartidaError("Primero hay que resolver el combate o la charla pendiente")
        if self.actual.es_final:
            raise PartidaError("La historia termino")
        op = self.actual.opciones[indice]
        self._apilar("decision", op.texto, self.actual.lugar,
                     desde=self.actual.id, hacia=op.destino.id, opcion=indice)
        self._entrar(op.destino)

    def registrar_viaje(self, ruta, dias, forzado=False):
        """Viajar suma dias al contador de la partida (y queda en la cronica)."""
        pares = [[a, b] for a, b in zip(ruta, ruta[1:])]
        self._aplicar_y_apilar({"tipo": "viaje", "dias": dias, "tramos": pares}, "viaje",
                               f"Viaje: {' > '.join(ruta)} ({dias} dias)", ruta[-1],
                               ruta=list(ruta), forzado=forzado)

    def abrir_camino(self, a, b):
        self._aplicar_y_apilar({"tipo": "abrir_camino", "a": a, "b": b}, "mundo",
                               f"Camino abierto: {a} - {b}", a)

    def dar_item(self, nombre, lugar=None):
        self._aplicar_y_apilar({"tipo": "dar_item", "nombre": nombre}, "objeto",
                               f"Se obtuvo: {nombre}", lugar or self.actual.lugar)

    def derrotar(self, id_enemigo, nombre, lugar=None):
        """Un enemigo que merodeaba por el mapa fue vencido: no vuelve a aparecer."""
        self._aplicar_y_apilar({"tipo": "derrotar", "id": id_enemigo}, "combate",
                               f"Combate: derrotaste a {nombre}", lugar or self.actual.lugar,
                               id=id_enemigo, victoria=True)

    def recoger(self, id_cofre, nombre, lugar=None):
        """Abrir un cofre: el objeto va a la bolsa y el cofre no vuelve a dar nada."""
        self._aplicar_y_apilar({"tipo": "recoger", "id": id_cofre, "nombre": nombre}, "objeto",
                               f"Cofre: {nombre}", lugar or self.actual.lugar)

    def eliminar_tramo(self, a, b, evento):
        """Un obstaculo superado desaparece del camino (borrar del medio de la lista)."""
        self._aplicar_y_apilar({"tipo": "eliminar_tramo", "a": a, "b": b, "evento": evento},
                               "mundo", f"Superado en el camino {a} - {b}: {evento}", a)

    def gastar_item(self, nombre):
        self._aplicar_y_apilar({"tipo": "gastar_item", "nombre": nombre}, "objeto",
                               f"Se uso: {nombre}", self.actual.lugar)

    def resolver_guion(self, guion_id):
        """La escena guionada ya se vio: queda en la cronica y no se repite."""
        ef = next((p for p in self.pendientes if p["tipo"] == "guion" and p["id"] == guion_id), None)
        if ef is None:
            raise PartidaError(f"No hay una escena pendiente '{guion_id}'")
        self.pendientes.remove(ef)
        self._apilar("escena", f"Escena: {guion_id}", self.actual.lugar, id=guion_id)

    def resolver_combate(self, combate_id, victoria=True):
        ef = next((p for p in self.pendientes
                   if p["tipo"] == "combate" and p["id"] == combate_id), None)
        if ef is None:
            raise PartidaError(f"No hay un combate pendiente '{combate_id}'")
        self.pendientes.remove(ef)
        self._apilar("combate", f"Combate {combate_id}: {'victoria' if victoria else 'derrota'}",
                     self.actual.lugar, id=combate_id, victoria=victoria)

    def resolver_charla(self, conv_id, npc, cambio_afinidad, resultado, reemplaza=None):
        """Apila la charla y, si corresponde, el reclutamiento. Si el equipo
        esta lleno hay que pasar `reemplaza` (el que se va)."""
        if (resultado == "reclutar" and npc not in self.estado.equipo
                and len(self.estado.equipo) >= MAX_EQUIPO and not reemplaza):
            raise PartidaError("El equipo esta lleno: reemplazar a alguien o rechazar")
        ef = next((p for p in self.pendientes
                   if p["tipo"] == "conversacion" and p["id"] == conv_id), None)
        if ef is not None:
            self.pendientes.remove(ef)
        self._aplicar_y_apilar({"tipo": "afinidad", "a": npc, "b": "Zalzur",
                                "delta": cambio_afinidad},
                               "charla", f"Charla con {npc}: {resultado}",
                               self.actual.lugar, id=conv_id, resultado=resultado)
        if resultado == "reclutar":
            ef = {"tipo": "reclutar", "nombre": npc}
            if reemplaza:
                ef["reemplaza"] = reemplaza
            self._aplicar_y_apilar(ef, "reclutamiento", f"{npc} se suma al equipo",
                                   self.actual.lugar)

    # ------------------------------------------------------------ deshacer
    def puede_deshacer(self):
        return any(e.tipo == "decision" for e in self.pila)

    def deshacer(self):
        """Desapila hasta la decision anterior (incluida) y vuelve a la escena
        donde el jugador estaba. Los eventos que quedaron arriba se deshacen."""
        if not self.puede_deshacer():
            raise PartidaError("No hay decisiones para deshacer")
        while True:
            ev = self.pila.pop()
            if ev.tipo == "decision":
                break
        self.actual = self.historia.escenas[ev.datos["desde"]]
        self.pendientes = []
        self._reconstruir()
        return self.actual

    def _reconstruir(self):
        """Estado nuevo + volver a recorrer los eventos desde el inicio."""
        self.estado = Estado()
        for ev in self.pila:
            if ev.efecto is not None:
                self.estado.aplicar(ev.efecto)

    # ------------------------------------------------------- guardar/cargar
    def a_dict(self):
        """Lo que se guarda en la base (3.9)."""
        return {"nombre": self.nombre, "actual": self.actual.id,
                "eventos": [asdict(e) for e in self.pila],
                "pendientes": list(self.pendientes),
                "finales_vistos": sorted(self.finales_vistos)}

    @classmethod
    def cargar(cls, historia, d):
        """Cargar es reconstruir: se recorren los eventos desde el inicio."""
        p = cls(historia, d["nombre"])
        for e in d["eventos"]:
            e = dict(e)
            e["personajes"] = tuple(e["personajes"])
            p.pila.append(Evento(**e))
        p.actual = historia.escenas[d["actual"]]
        p.pendientes = list(d["pendientes"])
        p.finales_vistos = set(d["finales_vistos"])
        p._reconstruir()
        return p
