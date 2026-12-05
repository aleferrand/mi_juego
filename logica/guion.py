"""Escenas guionadas (cutscenes) sin pygame: una LINEA DE TIEMPO de pasos.

Un guion es una lista de pasos que se ejecutan uno despues del otro. Cada paso puede
mover a un actor, hacer que hable, narrar, esperar, cambiar su estado (caminar, pelear,
caer...) o pedirle algo a la pantalla ("accion"). Un paso `paralelo` ejecuta varios a la
vez. La pantalla solo DIBUJA lo que el reproductor va dejando en los actores: como en
el combate, la logica no dibuja.

    ("mover", id, x, y, seg)           el actor camina en linea recta hasta (x, y)
    ("decir", id, texto, seg)          globo de dialogo (se puede pasar con una tecla)
    ("narrar", texto, seg)             cuadro de narracion abajo
    ("esperar", seg)
    ("estado", id, estado, contra)     idle / camina / pelea (contra otro actor) / cae / huye
    ("aparecer", id, x, y) / ("desaparecer", id)
    ("accion", nombre)                 le avisa a la pantalla (ej. "avanzar_historia")
    ("sacudir", seg)                   temblor de pantalla
    ("paralelo", [pasos...])           todos a la vez; termina cuando termina el ultimo
"""
import math

ESTADOS = ("idle", "camina", "pelea", "cae", "huye")


class ActorGuion:
    def __init__(self, id, tipo, x, y, estado="idle", contra=None, visible=True):
        self.id, self.tipo = id, tipo
        self.x, self.y = float(x), float(y)
        self.estado, self.contra, self.visible = estado, contra, visible
        self.dir = 1
        self.fase = (hash(id) % 628) / 100.0       # para que no peleen todos al mismo ritmo

    def __repr__(self):
        return f"{self.id}@({self.x:.0f},{self.y:.0f}) {self.estado}"


class _Paso:
    """Un paso en curso (o por empezar)."""

    def __init__(self, spec):
        self.spec = spec
        self.t = 0.0
        self.origen = None
        self.iniciado = False
        self.hecho = False
        self.sobra = 0.0
        self.hijos = [_Paso(s) for s in spec[1]] if spec[0] == "paralelo" else []


def duracion_paso(spec):
    """Cuanto dura un paso si nadie aprieta nada."""
    tipo = spec[0]
    if tipo == "mover":
        return spec[4]
    if tipo == "decir":
        return spec[3]
    if tipo == "narrar":
        return spec[2]
    if tipo == "esperar":
        return spec[1]
    if tipo == "paralelo":
        return max((duracion_paso(s) for s in spec[1]), default=0.0)
    return 0.0


def duracion(pasos):
    return sum(duracion_paso(p) for p in pasos)


class Reproductor:
    def __init__(self, actores, pasos):
        """actores: lista de dicts con id, tipo, x, y (y opcionalmente estado, contra, visible)."""
        self.actores = {a["id"]: ActorGuion(**a) for a in actores}
        self.pendientes = [_Paso(p) for p in pasos]
        self.actual = None
        self.linea = None              # (actor, texto) que se esta diciendo
        self.narracion = None
        self.acciones = []             # lo que se le pidio a la pantalla, en orden
        self.sacudida = 0.0
        self.t = 0.0
        self._pasar = False

    @property
    def terminado(self):
        return self.actual is None and not self.pendientes

    # ------------------------------------------------------------ tiempo
    def actualizar(self, dt):
        self.t += dt
        self.sacudida = max(0.0, self.sacudida - dt)
        for a in self.actores.values():
            a.fase += dt
        restante = dt
        while True:
            if self.actual is None:
                if not self.pendientes:
                    return
                self.actual = self.pendientes.pop(0)
            sobra = self._avanzar(self.actual, restante)
            if sobra is None:                    # el paso sigue
                return
            self.actual = None                   # termino: el tiempo que sobro sigue con el proximo
            restante = sobra

    def avanzar_dialogo(self):
        """El jugador aprieta una tecla: la linea o narracion actual termina ya."""
        self._pasar = True

    def saltar(self):
        """Termina todo de golpe: los actores quedan en su posicion final y se emiten TODAS
        las acciones pendientes (saltear la escena no se salta lo importante)."""
        pasos = ([self.actual] if self.actual is not None else []) + self.pendientes
        self.actual, self.pendientes = None, []
        for p in pasos:
            self._finalizar(p)
        self.linea = self.narracion = None
        self.sacudida = 0.0

    # ------------------------------------------------------------- pasos
    def _iniciar(self, p):
        p.iniciado = True
        spec = p.spec
        tipo = spec[0]
        if tipo == "paralelo":
            for h in p.hijos:
                self._iniciar(h)
        elif tipo == "mover":
            a = self.actores[spec[1]]
            p.origen = (a.x, a.y)
            a.estado = "camina"
            if spec[2] != a.x:
                a.dir = 1 if spec[2] > a.x else -1
        elif tipo == "decir":
            self.linea = (spec[1], spec[2])
            self._pasar = False
        elif tipo == "narrar":
            self.narracion = spec[1]
            self._pasar = False
        elif tipo == "estado":
            a = self.actores[spec[1]]
            a.estado = spec[2]
            a.contra = spec[3] if len(spec) > 3 else None
        elif tipo == "aparecer":
            a = self.actores[spec[1]]
            a.x, a.y, a.visible = float(spec[2]), float(spec[3]), True
        elif tipo == "desaparecer":
            self.actores[spec[1]].visible = False
        elif tipo == "accion":
            self.acciones.append(spec[1])
        elif tipo == "sacudir":
            self.sacudida = spec[1]

    def _avanzar(self, p, dt):
        """Avanza un paso. Devuelve None si sigue, o el tiempo que sobro si termino."""
        if not p.iniciado:
            self._iniciar(p)
        spec, tipo = p.spec, p.spec[0]
        if tipo == "paralelo":
            for h in p.hijos:
                if not h.hecho:
                    s = self._avanzar(h, dt)
                    if s is not None:
                        h.hecho, h.sobra = True, s
            if all(h.hecho for h in p.hijos):
                return min((h.sobra for h in p.hijos), default=dt)
            return None
        dur = duracion_paso(spec)
        if dur <= 0:
            return dt                            # los pasos instantaneos terminan al iniciarse
        p.t += dt
        if tipo == "mover":
            a = self.actores[spec[1]]
            f = min(1.0, p.t / dur)
            a.x = p.origen[0] + (spec[2] - p.origen[0]) * f
            a.y = p.origen[1] + (spec[3] - p.origen[1]) * f
        if p.t >= dur or (tipo in ("decir", "narrar") and self._pasar):
            sobra = max(0.0, p.t - dur)
            self._cerrar(p)
            return sobra
        return None

    def _cerrar(self, p):
        tipo = p.spec[0]
        if tipo == "mover":
            a = self.actores[p.spec[1]]
            a.x, a.y, a.estado = float(p.spec[2]), float(p.spec[3]), "idle"
        elif tipo == "decir":
            self.linea = None
        elif tipo == "narrar":
            self.narracion = None
        self._pasar = False

    def _finalizar(self, p):
        """Para saltear: asegurar el efecto final de un paso, haya empezado o no."""
        if not p.iniciado:
            self._iniciar(p)
        if p.spec[0] == "paralelo":
            for h in p.hijos:
                self._finalizar(h)
        elif p.spec[0] in ("mover", "decir", "narrar"):
            self._cerrar(p)
