"""Personajes y clases (3.4): herencia + habilidad polimorfica.

Personaje es la clase base; cada clase de combate la extiende y redefine
`habilidad(combate, lado, blanco)`: la MISMA llamada hace algo distinto
segun la clase (polimorfismo, como en el ejemplo 14).

Los valores son los de referencia de la consigna.
"""


class Personaje:
    clase = "base"
    # pv, atq, defensa, vel, mana, alcance, perdida por fila de mas
    STATS = dict(pv=1, atq=1, defensa=0, vel=1, mana=0, alcance=1, perdida=0.0)
    descanso_tras_actuar = 1   # turnos de equipo que descansa despues de actuar

    def __init__(self, nombre, elemento="fuego", **cambios):
        s = {**self.STATS, **cambios}      # cada personaje puede tener los suyos
        self.nombre = nombre
        self.elemento = elemento
        self.pv_max = self.pv = s["pv"]
        self.atq = s["atq"]
        self.defensa = s["defensa"]
        self.vel = s["vel"]
        self.mana_max = self.mana = s["mana"]
        self.alcance = s["alcance"]
        self.perdida = s["perdida"]
        # estado de combate
        self.fila = None
        self.columna = None
        self.descanso = 0

    @property
    def vivo(self):
        return self.pv > 0

    @property
    def ataca(self):
        """El escudero no ataca (alcance 0)."""
        return self.alcance > 0

    def recibir_dano(self, cantidad):
        self.pv = max(0, self.pv - cantidad)
        return cantidad

    def curar(self, cantidad):
        antes = self.pv
        self.pv = min(self.pv_max, self.pv + cantidad)
        return self.pv - antes

    def habilidad(self, combate, lado, blanco=None):
        raise NotImplementedError(f"{self.clase} no tiene habilidad especial")

    def __repr__(self):
        return f"{self.clase.capitalize()}({self.nombre}, {self.pv}/{self.pv_max} PV)"


class Caballero(Personaje):
    clase = "caballero"
    STATS = dict(pv=80, atq=34, defensa=12, vel=10, mana=0, alcance=1, perdida=0.0)
    descanso_tras_actuar = 2

    def habilidad(self, combate, lado, blanco=None):
        """Carga: ataque x1,5; despues descansa 2 turnos."""
        return combate.usar_ataque(lado, self, blanco, factor=1.5, nombre="carga")


class Tanque(Personaje):
    clase = "tanque"
    STATS = dict(pv=110, atq=24, defensa=20, vel=6, mana=0, alcance=1, perdida=0.0)

    def habilidad(self, combate, lado, blanco=None):
        """Proteger: durante un turno recibe el los ataques a los de su fila."""
        return combate.proteger(lado, self)


class Lancero(Personaje):
    clase = "lancero"
    STATS = dict(pv=75, atq=32, defensa=10, vel=11, mana=0, alcance=2, perdida=0.25)

    def habilidad(self, combate, lado, blanco=None):
        """Estocada: pega al blanco y, con la mitad del dano, al de atras."""
        return combate.estocada(lado, self, blanco)


class Asesino(Personaje):
    clase = "asesino"
    STATS = dict(pv=55, atq=42, defensa=6, vel=16, mana=0, alcance=1, perdida=0.0)
    descanso_tras_actuar = 2

    def habilidad(self, combate, lado, blanco=None):
        """Sombra: ataca a cualquier casillero sin perdida; descansa 2 turnos."""
        return combate.usar_ataque(lado, self, blanco, sin_perdida=True, nombre="sombra")


class Arquero(Personaje):
    clase = "arquero"
    STATS = dict(pv=60, atq=30, defensa=7, vel=14, mana=0, alcance=3, perdida=0.10)

    def habilidad(self, combate, lado, blanco=None):
        """Lluvia de flechas: pega a toda una fila con la mitad del dano."""
        return combate.lluvia(lado, self, blanco)


class Mago(Personaje):
    clase = "mago"
    STATS = dict(pv=50, atq=40, defensa=5, vel=9, mana=100, alcance=3, perdida=0.20)
    descanso_tras_actuar = 2   # haga lo que haga, descansa 2 turnos

    def habilidad(self, combate, lado, blanco=None):
        """Curar: 20 de mana, +25 PV a un aliado (el ataque es el ataque normal)."""
        return combate.curar(lado, self, blanco)


class Escudero(Personaje):
    clase = "escudero"
    STATS = dict(pv=55, atq=0, defensa=10, vel=12, mana=0, alcance=0, perdida=0.0)
    # No ataca: coloca trampas y da objetos desde el Combate.


CLASES = {c.clase: c for c in
          (Caballero, Tanque, Lancero, Asesino, Arquero, Mago, Escudero)}


def crear(clase, nombre, elemento="fuego", **cambios):
    """Fabrica: crear('mago', 'Lyra', 'agua')."""
    return CLASES[clase](nombre, elemento, **cambios)
