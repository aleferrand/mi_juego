"""El juego en marcha (sin pygame, sin base de datos).

`Contenido` es lo ESTATICO (historia, mapa, personajes, combates): hoy lo
arma datos/construir.py desde contenido.py, y mas adelante desde la base.
`Juego` junta ese contenido con la `Partida` (la pila de eventos) y fabrica,
a pedido, todo lo demas: el equipo, la bolsa, las relaciones, el mundo y los
combates. Como casi todo se DERIVA del estado de la partida, deshacer y
cargar funcionan solos.
"""
from dataclasses import dataclass, field
import random

from . import cartas as catalogo
from .bolsa import Bolsa
from .camino import Camino, Tramo
from .combate import Combate, Tablero
from .duelo import Duelo
from .equipo import Equipo
from .jefe import CombateJefe
from .mundo import Mundo
from .partida import Partida
from .personajes import crear
from .relaciones import Relaciones


@dataclass
class Contenido:
    historia: object
    lugares: list
    caminos: list
    posiciones: dict
    aliados: dict          # nombre -> dict(clase, elemento)
    enemigos: dict         # nombre -> dict(clase, elemento)
    objetos: dict          # nombre -> Item
    relaciones: list
    conversaciones: dict   # id -> dict(npc, inicial, raiz)
    combates: dict
    jefe: dict
    cartas_jugador: list
    escala_duelo_npc: float = 0.8
    escala_emboscada: float = 0.4
    zonas: dict = field(default_factory=dict)
    merodeadores: dict = field(default_factory=dict)
    guiones: dict = field(default_factory=dict)
    ambientes: dict = field(default_factory=dict)
    enemigo_de_npc: dict = field(default_factory=dict)
    emboscadas: tuple = ("Slime", "Skeleton", "Bog wolf")
    inicio_equipo: tuple = ("Zalzur",)
    capacidad_bolsa: int = 12


FRENTE = ("tanque", "lancero", "asesino", "caballero")


class Juego:
    def __init__(self, contenido, partida=None, rng=None):
        self.c = contenido
        self.rng = rng or random.Random()
        self.partida = partida or Partida.nueva(
            contenido.historia, "Partida", list(contenido.inicio_equipo))
        self._pjs = {}
        self.lugar = self.partida.actual.lugar
        self.criterio_bolsa = "nombre"
        self.combate_actual = None

    # --------------------------------------------------------- estado
    @property
    def estado(self):
        return self.partida.estado

    @property
    def dias(self):
        return self.estado.dias

    def personaje(self, nombre):
        """Un solo objeto Personaje por aliado (conserva PV y maná entre peleas)."""
        if nombre not in self._pjs:
            d = self.c.aliados[nombre]
            self._pjs[nombre] = crear(d["clase"], nombre, d["elemento"])
        return self._pjs[nombre]

    def restaurar_equipo(self):
        for nombre in self.estado.equipo:
            p = self.personaje(nombre)
            p.pv, p.mana, p.descanso, p.fila, p.columna = p.pv_max, p.mana_max, 0, None, None

    def equipo(self):
        e = Equipo("Zalzur's Company", "assets/logos/company.png")
        for nombre in self.estado.equipo:
            e.reclutar(self.personaje(nombre))
        return e

    def relaciones(self):
        """Las afinidades base + todo lo que cambio jugando (viene de la pila)."""
        r = Relaciones()
        for a, b, af, tipo in self.c.relaciones:
            r.fijar(a, b, af, tipo)
        for (a, b), delta in self.estado.afinidades.items():
            r.cambiar(a, b, delta)
        return r

    def bolsa(self, criterio=None):
        b = Bolsa(self.c.capacidad_bolsa)
        for nombre in self.estado.items:
            if nombre in self.c.objetos and b.cantidad() < b.capacidad:
                b.agregar(self.c.objetos[nombre])
        b.ordenar(criterio or self.criterio_bolsa)
        return b

    def pociones(self):
        return [self.c.objetos[n] for n in self.estado.items
                if n in self.c.objetos and self.c.objetos[n].curacion > 0]

    # ---------------------------------------------------------- mundo
    def mundo(self):
        """El mapa tal como esta AHORA: caminos abiertos, tramos agregados o borrados."""
        m = Mundo()
        for nombre, tipo, reto in self.c.lugares:
            m.agregar_lugar(nombre, tipo, reto)
        for a, b, dias, req, bloq, eventos in self.c.caminos:
            lista = Camino()
            for ev in eventos:
                lista.agregar_al_final(Tramo(ev))
            abierto = (frozenset((a, b)) in self.estado.caminos_abiertos
                       or (req is not None and req in self.estado.items))
            m.agregar_camino(a, b, dias, req, bloq and not abierto, lista)
        for cambio in self.estado.cambios_tramos:
            camino = m.camino(cambio["a"], cambio["b"]).datos["tramos"]
            if cambio["tipo"] == "agregar_tramo":
                tras = camino.buscar(cambio.get("despues")) or camino.cola
                camino.insertar_despues(tras, Tramo(cambio["evento"]))
            else:
                t = camino.buscar(cambio["evento"])
                if t is not None:
                    camino.eliminar(t)
        return m

    # Un camino bloqueado por un acertijo se puede ENTRAR: el guardian esta adentro.
    ABIERTO_A_PIE = ("acertijo del guardian",)

    def camino_transitable(self, a, b):
        """(puede, motivo). Los caminos con llave o con una pelea pendiente no se entran."""
        datos = self.mundo().camino(a, b).datos
        if not datos.get("bloqueado") or datos.get("requisito") in self.ABIERTO_A_PIE:
            return True, ""
        return False, f"Blocked: needs {datos.get('requisito')}"

    def viaje_rapido(self, destino):
        """Viaje por el mapa con Dijkstra. Solo por caminos que ya se caminaron."""
        m = self.mundo()
        dias, ruta = m.ruta_mas_corta(self.lugar, destino)
        if dias is None or len(ruta) < 2:
            return None, "There is no open road there."
        for a, b in zip(ruta, ruta[1:]):
            if frozenset((a, b)) not in self.estado.caminos_recorridos:
                return None, f"You have not walked the road {a} - {b} yet."
        self.partida.registrar_viaje(ruta, dias)
        self.lugar = destino
        return dias, f"Fast travel: {' > '.join(ruta)} ({dias} days)."

    def objetivo(self):
        """Hacia donde seguir la historia: (lugar, ruta, dias) o None si ya esta ahi."""
        destino = self.partida.actual.lugar
        if destino is None or destino == self.lugar:
            return None
        m = self.mundo()
        dias, ruta = m.ruta_mas_corta(self.lugar, destino)
        if dias is None:
            dias, ruta = m.grafo.dijkstra(self.lugar, destino)
        return destino, ruta, dias

    def viajar_a(self, destino):
        """Viaje de la historia. Dijkstra por caminos abiertos; si no hay, se
        fuerza el paso (menor ruta ignorando bloqueos) y esos caminos quedan
        abiertos. Devuelve (dias, ruta, forzado) o None si ya esta ahi."""
        if destino == self.lugar:
            return None
        m = self.mundo()
        dias, ruta = m.ruta_mas_corta(self.lugar, destino)
        forzado = False
        if dias is None:
            dias, ruta = m.grafo.dijkstra(self.lugar, destino)   # ignora bloqueos
            forzado = True
            for a, b in zip(ruta, ruta[1:]):
                if m.camino(a, b).datos.get("bloqueado"):
                    self.partida.abrir_camino(a, b)
        self.partida.registrar_viaje(ruta, dias, forzado)
        self.lugar = destino
        return dias, ruta, forzado

    # ---------------------------------------------------------- historia
    def escena_visitada(self, id_escena):
        """Si la escena de la historia ya se jugo (o es donde esta el grupo ahora)."""
        p = self.partida
        return p.actual.id == id_escena or any(
            e.tipo == "decision" and id_escena in (e.datos.get("desde"), e.datos.get("hacia"))
            for e in p.pila)

    def fase_aldea(self, lugar):
        """Que se ve en Artonia: nada hasta la escena del ataque; despues, el combate en curso
        (None / "ataque" / "despues")."""
        if lugar != "Artonia" or not self.guion_visto("artonia_ataque"):
            return None
        pendiente = any(p["tipo"] == "combate" and p["id"] == "orcos_artonia"
                        for p in self.partida.pendientes)
        return "ataque" if pendiente else "despues"

    def guion_visto(self, id_guion):
        return any(e.tipo == "escena" and e.datos.get("id") == id_guion for e in self.partida.pila)

    def puede_deshacer(self):
        """Deshacer esta limitado: solo en una ciudad o con el Cristal de vision."""
        return self.partida.puede_deshacer() and (
            self.lugar in ("Artonia", "Puerto Salobre")
            or "Cristal de vision" in self.estado.items)

    def deshacer(self):
        self.partida.deshacer()
        self.lugar = self.partida.actual.lugar
        self.restaurar_equipo()

    def sincronizar_lugar(self):
        self.lugar = self.partida.actual.lugar or self.lugar

    # ----------------------------------------------------------- combates
    def _enemigo(self, nombre, stats=None, escala=1.0, origen=None):
        d = (origen or self.c.enemigos)[nombre]
        s = dict(stats or {})
        if escala != 1.0:
            from .personajes import CLASES
            base = CLASES[d["clase"]].STATS
            for k in ("pv", "atq", "defensa"):
                s.setdefault(k, int(base[k] * escala))
        return crear(d["clase"], nombre, d["elemento"], **s)

    def formacion_auto(self, nombres):
        """Formacion tipica: el frente con los mas duros, la retaguardia con
        arquero, escudero y mago (el escudero siempre atras)."""
        pjs = [self.personaje(n) for n in nombres]
        delante = [p for p in pjs if p.clase in FRENTE][:3]
        resto = [p for p in pjs if p not in delante]
        while len(resto) > 3:
            extra = next(p for p in resto if p.clase != "escudero")
            resto.remove(extra)
            delante.append(extra)
        tab = Tablero("Zalzur's Company")
        for p, col in zip(sorted(delante, key=lambda x: FRENTE.index(x.clase)
                                 if x.clase in FRENTE else 9), (1, 0, 2)):
            tab.colocar(p, 0, col)
        escudero = [p for p in resto if p.clase == "escudero"]
        otros = [p for p in resto if p.clase != "escudero"]
        for p in escudero:
            tab.colocar(p, 1, 1)
        for p, col in zip(otros, (0, 2, 1)):
            tab.colocar(p, 1, col)
        tab.mano = [getattr(catalogo, n)() for n in self.c.cartas_jugador]
        return tab

    def modo_de(self, combate_id=None, npc=None, enemigo=None):
        """La modalidad que le toca a este combate. El jefe solo es 'jefe' si hay equipo."""
        if npc is not None or enemigo is not None:
            return "duelo"
        d = self.c.combates[combate_id]
        if d["modo"] == "jefe" and len(self.estado.equipo) < d.get("minimo_equipo", 4):
            return "duelo"
        return d["modo"]

    def preparar_combate(self, combate_id=None, npc=None, enemigo=None, escala=None):
        """Devuelve (modo, motor). `npc`: pelea que sale de una conversacion;
        `enemigo`: un enemigo del mapa (un merodeador o una emboscada), con su `escala`."""
        self.restaurar_equipo()
        rel = self.relaciones()
        if enemigo is not None:
            return "duelo", Duelo(self.personaje("Zalzur"),
                                  self._enemigo(enemigo, escala=escala or self.c.escala_emboscada), self.rng)
        if npc is not None and npc not in self.c.aliados:
            return "duelo", Duelo(self.personaje("Zalzur"),
                                  self._enemigo(self.c.enemigo_de_npc.get(npc, "Orc assassin"),
                                                escala=self.c.escala_duelo_npc), self.rng)
        if npc is not None:
            heroe = self.personaje("Zalzur")
            enemigo = self._enemigo(npc, escala=self.c.escala_duelo_npc, origen=self.c.aliados)
            enemigo.nombre = npc
            return "duelo", Duelo(heroe, enemigo, self.rng)
        d = self.c.combates[combate_id]
        if d["modo"] == "duelo":
            return "duelo", Duelo(self.personaje("Zalzur"),
                                  self._enemigo(d["enemigo"], d.get("stats")), self.rng)
        if self.modo_de(combate_id) == "duelo":              # el jefe, sin companeros: duelo contra un Broot mas debil
            j = self.c.jefe
            broot = crear(j["clase"], j["nombre"], j["elemento"], **d["solo"])
            return "duelo", Duelo(self.personaje("Zalzur"), broot, self.rng)
        tab = self.formacion_auto(self.estado.equipo)
        if d["modo"] == "equipo":
            rival = Tablero("Orc Warband", mano=[getattr(catalogo, n)() for n in d["mano"]])
            for nombre, (f, c) in d["formacion"].items():
                rival.colocar(self._enemigo(nombre, escala=d["escala"]), f, c)
            return "equipo", Combate(tab, rival, rel, self.rng)
        j = self.c.jefe
        jefe = crear(j["clase"], j["nombre"], j["elemento"], pv=j["pv"], atq=j["atq"],
                     defensa=j["defensa"], vel=j["vel"])
        return "jefe", CombateJefe(tab, jefe, self.rng, rel)

    def fin_combate(self, combate_id, victoria, pociones_usadas=()):
        for nombre in pociones_usadas:
            self.partida.gastar_item(nombre)
        if combate_id is not None and any(p.get("id") == combate_id and p["tipo"] == "combate"
                                          for p in self.partida.pendientes):
            self.partida.resolver_combate(combate_id, victoria)
        self.restaurar_equipo()
