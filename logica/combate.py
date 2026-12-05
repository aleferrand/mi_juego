"""Combate equipo contra equipo (3.6).

REGLA DE ORO (2.5): este modulo NO dibuja. Cada cosa que pasa se anota en
`combate.eventos` (una cola, deque) y la pantalla la reproduce de a uno,
como en el ejemplo 17.

Tablero de cada equipo: matriz 3x3
    fila 0 = vanguardia, fila 1 = retaguardia, fila 2 = cartas.
"""
from collections import deque
import random

from .elementos import multiplicador
from . import dano as formula


class AccionInvalida(Exception):
    pass


class FueraDeAlcance(AccionInvalida):
    pass


class CartasLlenas(AccionInvalida):
    pass


# --------------------------------------------------------------------------
class Tablero:
    def __init__(self, nombre="", mano=None):
        self.nombre = nombre
        self.celdas = [[None] * 3 for _ in range(3)]
        self.mano = list(mano or [])   # cartas que tiene un enemigo para usar
        self.protector = None          # tanque que esta protegiendo este turno

    # -- personajes
    def colocar(self, p, fila, col):
        if fila not in (0, 1):
            raise ValueError("Los personajes van en la fila 0 o 1")
        if self.celdas[fila][col] is not None:
            raise ValueError("Casillero ocupado")
        self.celdas[fila][col] = p
        p.fila, p.columna = fila, col

    def quitar(self, p):
        if self.celdas[p.fila][p.columna] is p:
            self.celdas[p.fila][p.columna] = None

    def personajes(self):
        return [p for f in (0, 1) for p in self.celdas[f] if p is not None and p.vivo]

    def luchadores(self):
        return [p for p in self.personajes() if p.clase != "escudero"]

    def escudero(self):
        return next((p for p in self.personajes() if p.clase == "escudero"), None)

    def perdio(self):
        return not self.luchadores() or self.escudero() is None

    def fila_efectiva(self, fila):
        """Si la vanguardia quedo vacia, la retaguardia pasa a contar como fila 0."""
        if fila == 1 and not any(p is not None and p.vivo for p in self.celdas[0]):
            return 0
        return fila

    def vecinos(self, p):
        """Aliados pegados (al lado, adelante o atras) en las filas 0 y 1."""
        res = []
        for df, dc in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            f, c = p.fila + df, p.columna + dc
            if 0 <= f <= 1 and 0 <= c <= 2:
                v = self.celdas[f][c]
                if v is not None and v.vivo:
                    res.append(v)
        return res

    # -- cartas (fila 2)
    def cartas(self):
        return [c for c in self.celdas[2] if c is not None]

    def hueco_carta(self):
        for i, c in enumerate(self.celdas[2]):
            if c is None:
                return i
        return None

    def poner_carta(self, carta):
        i = self.hueco_carta()
        if i is None:
            raise CartasLlenas("La fila de cartas esta llena")
        self.celdas[2][i] = carta

    def quitar_carta(self, carta):
        for i, c in enumerate(self.celdas[2]):
            if c is carta:
                self.celdas[2][i] = None

    def vista_cartas(self):
        """Lo que ve el rival: las trampas boca abajo son solo '?'."""
        return [None if c is None else (c.nombre if c.boca_arriba else "?")
                for c in self.celdas[2]]


# --------------------------------------------------------------------------
class Combate:
    def __init__(self, tablero_a, tablero_b, relaciones=None, rng=None):
        self.lados = {"A": tablero_a, "B": tablero_b}
        self.turno = "A"
        self.num_turno = 1
        self.eventos = deque()
        self.relaciones = relaciones
        self.rng = rng or random.Random()
        self.ultimo_atacante = {"A": None, "B": None}
        self._reiniciar_turno()

    # ------------------------------------------------------------ utilidades
    @staticmethod
    def rival(lado):
        return "B" if lado == "A" else "A"

    def emitir(self, tipo, **datos):
        self.eventos.append({"tipo": tipo, **datos})

    def _reiniciar_turno(self):
        self._ataque_hecho = False
        self._retaguardia_hecha = False
        self._actuaron = set()

    def tirar_dados(self):
        return self.rng.randint(1, 6) + self.rng.randint(1, 6)

    @staticmethod
    def _redondear(x):
        return int(x + 0.5)

    def ganador(self):
        if self.lados["A"].perdio():
            return "B"
        if self.lados["B"].perdio():
            return "A"
        return None

    # --------------------------------------------------------------- reglas
    def distancia(self, lado, atacante, blanco):
        """distancia = fila del atacante + fila del blanco + 1"""
        fa = self.lados[lado].fila_efectiva(atacante.fila)
        fb = self.lados[self.rival(lado)].fila_efectiva(blanco.fila)
        return fa + fb + 1

    def eficacia(self, atacante, distancia):
        return max(0.0, 1 - atacante.perdida * (distancia - 1))

    def defensa(self, lado_def, p):
        """DEF actual: muro de agua (+8) propio y temblor (-4) del rival,
        solo para la vanguardia."""
        propio, rival = self.lados[lado_def], self.lados[self.rival(lado_def)]
        d = p.defensa
        if propio.fila_efectiva(p.fila) == 0:
            d += 8 * sum(1 for c in propio.cartas() if c.efecto == "muro_agua")
            d -= 4 * sum(1 for c in rival.cartas() if c.efecto == "temblor")
        return max(0, d)

    def vinculo(self, lado, p):
        """x1,1 si le tiene >= 50 a algun vecino, x0,9 si <= -50; si hay de
        las dos cosas se anulan."""
        if self.relaciones is None:
            return 1.0
        positivo = negativo = False
        for v in self.lados[lado].vecinos(p):
            a = self.relaciones.afinidad(p.nombre, v.nombre)
            positivo |= a >= 50
            negativo |= a <= -50
        if positivo and not negativo:
            return 1.1
        if negativo and not positivo:
            return 0.9
        return 1.0

    def puede_atacar(self, lado, p):
        """Descanso: no ataca en su siguiente turno, salvo que sea el unico
        que puede atacar."""
        if p.descanso == 0:
            return True
        otros = [q for q in self.lados[lado].personajes()
                 if q is not p and q.ataca and q.descanso == 0]
        return not otros

    def calcular_dano(self, lado, atacante, blanco, dados, factor=1.0, sin_perdida=False):
        dist = self.distancia(lado, atacante, blanco)
        efic = 1.0 if sin_perdida else self.eficacia(atacante, dist)
        return formula.calcular(atacante.atq, atacante.elemento, blanco.elemento,
                                self.defensa(self.rival(lado), blanco), dados,
                                efic, self.vinculo(lado, atacante), factor)

    # ------------------------------------------------------------- validar
    def _validar_turno(self, lado):
        if self.ganador() is not None:
            raise AccionInvalida("El combate ya termino")
        if lado != self.turno:
            raise AccionInvalida(f"No es el turno de {lado}")

    def _validar_ataque(self, lado, atacante):
        self._validar_turno(lado)
        if atacante not in self.lados[lado].personajes():
            raise AccionInvalida("Ese personaje no esta en combate")
        if not atacante.ataca:
            raise AccionInvalida(f"{atacante.clase} no ataca")
        if self._ataque_hecho:
            raise AccionInvalida("Ya hubo un ataque este turno")
        if not self.puede_atacar(lado, atacante):
            raise AccionInvalida(f"{atacante.nombre} esta descansando")

    def _validar_blanco(self, lado, blanco):
        if blanco not in self.lados[self.rival(lado)].personajes():
            raise AccionInvalida("Blanco invalido")

    def _redirigir(self, lado, blanco):
        """Si el tanque rival esta protegiendo y es de la misma fila, el recibe."""
        t = self.lados[self.rival(lado)].protector
        if (t is not None and t.vivo and t is not blanco
                and t.fila == blanco.fila):
            self.emitir("proteccion", tanque=t.nombre, en_lugar_de=blanco.nombre)
            return t
        return blanco

    def _marcar(self, lado, atacante):
        atacante.descanso = atacante.descanso_tras_actuar
        self._actuaron.add(atacante)
        self._ataque_hecho = True
        self.ultimo_atacante[lado] = atacante

    # --------------------------------------------------------------- golpes
    def golpear(self, lado, atacante, blanco, dados, factor=1.0,
                sin_perdida=False, verificar=True, etiqueta="ataque"):
        dist = self.distancia(lado, atacante, blanco)
        if verificar and not sin_perdida and dist > atacante.alcance:
            raise FueraDeAlcance(
                f"{atacante.nombre} alcanza {atacante.alcance}, el blanco esta a {dist}")
        dano = self.calcular_dano(lado, atacante, blanco, dados, factor, sin_perdida)
        blanco.recibir_dano(dano)
        self.emitir("dano", lado=lado, atacante=atacante.nombre, blanco=blanco.nombre,
                    cantidad=dano, distancia=dist, dados=dados, habilidad=etiqueta,
                    pv_restante=blanco.pv)
        if not blanco.vivo:
            self._muerte(self.rival(lado), blanco)
        return dano

    def _muerte(self, lado, p):
        self.lados[lado].quitar(p)
        self.emitir("muere", lado=lado, personaje=p.nombre)

    def usar_ataque(self, lado, atacante, blanco, factor=1.0, sin_perdida=False,
                    nombre="ataque"):
        self._validar_ataque(lado, atacante)
        self._validar_blanco(lado, blanco)
        blanco = self._redirigir(lado, blanco)
        dano = self.golpear(lado, atacante, blanco, self.tirar_dados(), factor,
                            sin_perdida, etiqueta=nombre)
        self._marcar(lado, atacante)
        self._disparar_trampas(lado, atacante, dano)
        return dano

    def atacar(self, lado, atacante, blanco):
        return self.usar_ataque(lado, atacante, blanco)

    def estocada(self, lado, atacante, blanco):
        """Lancero: al blanco y, con la mitad del dano, al que esta detras."""
        self._validar_ataque(lado, atacante)
        self._validar_blanco(lado, blanco)
        blanco = self._redirigir(lado, blanco)
        dados = self.tirar_dados()
        detras = None
        if blanco.fila == 0:
            detras = self.lados[self.rival(lado)].celdas[1][blanco.columna]
        dano = self.golpear(lado, atacante, blanco, dados, etiqueta="estocada")
        if detras is not None and detras.vivo:
            self.golpear(lado, atacante, detras, dados, factor=0.5,
                         verificar=False, etiqueta="estocada")
        self._marcar(lado, atacante)
        self._disparar_trampas(lado, atacante, dano)
        return dano

    def lluvia(self, lado, atacante, blanco):
        """Arquero: toda la fila del blanco, a la mitad del dano."""
        self._validar_ataque(lado, atacante)
        self._validar_blanco(lado, blanco)
        dados = self.tirar_dados()
        fila = list(self.lados[self.rival(lado)].celdas[blanco.fila])
        total, primero = 0, True
        for p in fila:
            if p is not None and p.vivo:
                d = self.golpear(lado, atacante, p, dados, factor=0.5,
                                 verificar=(p is blanco), etiqueta="lluvia")
                total += d
        self._marcar(lado, atacante)
        self._disparar_trampas(lado, atacante, total)
        return total

    def proteger(self, lado, tanque):
        self._validar_ataque(lado, tanque)
        self.lados[lado].protector = tanque
        self._marcar(lado, tanque)
        self.emitir("proteger", lado=lado, tanque=tanque.nombre)

    def curar(self, lado, mago, aliado):
        """Mago: elige curar en lugar de atacar. 20 de mana, +25 PV."""
        self._validar_ataque(lado, mago)
        if aliado not in self.lados[lado].personajes():
            raise AccionInvalida("Hay que curar a un aliado")
        if mago.mana < 20:
            raise AccionInvalida("Maná insuficiente")
        mago.mana -= 20
        cantidad = aliado.curar(25)
        self._marcar(lado, mago)
        self.emitir("cura", lado=lado, mago=mago.nombre, aliado=aliado.nombre,
                    cantidad=cantidad, pv_restante=aliado.pv)
        return cantidad

    # ------------------------------------------------------ retaguardia
    def _validar_retaguardia(self, lado, quien, clase):
        self._validar_turno(lado)
        if quien not in self.lados[lado].personajes() or quien.clase != clase:
            raise AccionInvalida(f"Solo el {clase} puede hacer esto")
        if self._retaguardia_hecha:
            raise AccionInvalida("Ya hubo una accion de retaguardia este turno")

    def lanzar_magia(self, lado, mago, carta):
        self._validar_retaguardia(lado, mago, "mago")
        if carta.tipo != "magia":
            raise AccionInvalida("Eso no es una magia")
        if mago.mana < carta.mana:
            raise AccionInvalida("Maná insuficiente")
        tab, riv = self.lados[lado], self.lados[self.rival(lado)]
        if tab.hueco_carta() is None:
            raise CartasLlenas("No se puede lanzar: la fila de cartas esta llena")
        mago.mana -= carta.mana
        self._retaguardia_hecha = True
        espejo = next((c for c in riv.cartas() if c.efecto == "espejo"), None)
        if espejo is not None:
            riv.quitar_carta(espejo)
            self.emitir("espejo", lado=self.rival(lado), magia=carta.nombre)
            self._aplicar_magia(self.rival(lado), carta, mago)   # rebota
        else:
            carta.restante = carta.duracion
            tab.poner_carta(carta)
            self.emitir("magia", lado=lado, mago=mago.nombre, magia=carta.nombre)
            self._aplicar_magia(lado, carta, mago)

    def _aplicar_magia(self, quien, carta, mago):
        """Aplica la magia como si la hubiera lanzado el equipo `quien`."""
        tab = self.lados[quien]
        riv_lado = self.rival(quien)
        riv = self.lados[riv_lado]
        if carta.efecto in ("llamarada", "tormenta"):
            fila = 0 if carta.efecto == "llamarada" else 1   # la tormenta pega a la retaguardia
            for p in [x for x in riv.celdas[fila] if x is not None and x.vivo]:
                base = mago.atq * 0.5 * multiplicador(carta.elemento, p.elemento)
                d = max(1, self._redondear(base) - self.defensa(riv_lado, p))
                p.recibir_dano(d)
                self.emitir("dano", lado=quien, atacante=mago.nombre, blanco=p.nombre,
                            cantidad=d, habilidad=carta.nombre, pv_restante=p.pv)
                if not p.vivo:
                    self._muerte(riv_lado, p)
        elif carta.efecto == "viento_cola":
            ultimo = self.ultimo_atacante[quien]
            if ultimo is not None:
                ultimo.descanso = 0
        elif carta.efecto == "bendicion":
            for p in tab.personajes():
                p.curar(30)
            self.emitir("cura_equipo", lado=quien, cantidad=30,
                        pvs={p.nombre: p.pv for p in tab.personajes()})
        # muro_agua y temblor actuan mientras la carta siga en el tablero (ver defensa())

    def colocar_trampa(self, lado, escudero, carta):
        self._validar_retaguardia(lado, escudero, "escudero")
        if carta.tipo != "trampa":
            raise AccionInvalida("Eso no es una trampa")
        self.lados[lado].poner_carta(carta)   # lanza CartasLlenas si no hay lugar
        carta.boca_arriba = False
        self._retaguardia_hecha = True
        self.emitir("trampa", lado=lado)      # el rival ve la carta, no cual es

    def dar_objeto(self, lado, escudero, aliado, item):
        self._validar_retaguardia(lado, escudero, "escudero")
        if aliado not in self.lados[lado].personajes():
            raise AccionInvalida("Hay que dar el objeto a un aliado")
        cantidad = aliado.curar(item.curacion)
        self._retaguardia_hecha = True
        self.emitir("objeto", lado=lado, aliado=aliado.nombre, objeto=item.nombre,
                    cantidad=cantidad, pv_restante=aliado.pv)

    def _disparar_trampas(self, lado, atacante, dano):
        """Las trampas del rival se disparan solas al ser atacado."""
        riv_lado = self.rival(lado)
        riv = self.lados[riv_lado]
        for carta in list(riv.cartas()):
            if carta.tipo != "trampa" or not atacante.vivo:
                continue
            if carta.efecto == "contraataque":
                atacante.recibir_dano(max(1, dano // 2))
            elif carta.efecto == "red":
                atacante.descanso = max(atacante.descanso, 2)
            elif carta.efecto == "pozo" and self.lados[lado].fila_efectiva(atacante.fila) == 0:
                atacante.recibir_dano(20)
            else:
                continue
            riv.quitar_carta(carta)
            carta.boca_arriba = True
            self.emitir("trampa_disparada", lado=riv_lado, carta=carta.nombre,
                        victima=atacante.nombre, pv_restante=atacante.pv)
            if not atacante.vivo:
                self._muerte(lado, atacante)

    # --------------------------------------------------------- fin de turno
    def terminar_turno(self, lado):
        if lado != self.turno:                 # se puede cerrar el turno aunque ya haya ganador
            raise AccionInvalida(f"No es el turno de {lado}")
        tab, riv_lado = self.lados[lado], self.rival(lado)
        riv = self.lados[riv_lado]
        for p in tab.personajes():
            if p not in self._actuaron and p.descanso > 0:
                p.descanso -= 1                       # un turno de descanso menos
            if p.clase == "mago":
                p.mana = min(p.mana_max, p.mana + 10)  # el mago recupera 10 por turno
        for c in tab.cartas():                        # las magias instantaneas se liberan
            if c.tipo == "magia" and c.duracion == 0:  # (las trampas esperan boca abajo)
                tab.quitar_carta(c)
        for c in riv.cartas():                        # las que duran, cuentan turnos del rival
            if c.tipo == "magia" and c.duracion > 0:
                c.restante -= 1
                if c.restante <= 0:
                    riv.quitar_carta(c)
        riv.protector = None
        self.emitir("fin_turno", lado=lado)
        g = self.ganador()
        if g is not None:
            self.emitir("fin_combate", ganador=g)
            return
        self.turno = riv_lado
        self.num_turno += 1
        self._reiniciar_turno()

    # ------------------------------------------------------------------ IA
    def turno_ia(self, lado):
        """Regla simple (va en el informe):
        1) si tiene mago con maná y lugar, lanza la primera magia que pueda;
           si no, el escudero coloca la primera trampa que tenga;
        2) ataca el de mayor ATQ que pueda atacar, al blanco de menos PV
           dentro de su alcance."""
        tab, riv = self.lados[lado], self.lados[self.rival(lado)]
        mago = next((p for p in tab.personajes() if p.clase == "mago"), None)
        esc = tab.escudero()
        for tipo, actor, accion in (("magia", mago, self.lanzar_magia),
                                    ("trampa", esc, self.colocar_trampa)):
            if actor is None or self._retaguardia_hecha:
                continue
            for carta in tab.mano:
                if carta.tipo != tipo:
                    continue
                try:
                    accion(lado, actor, carta)
                    tab.mano.remove(carta)
                    break
                except AccionInvalida:
                    continue
        pool = [p for p in tab.personajes() if p.ataca and self.puede_atacar(lado, p)]
        while pool:
            p = max(pool, key=lambda x: x.atq)
            pool.remove(p)
            blancos = [b for b in riv.personajes()
                       if self.distancia(lado, p, b) <= p.alcance]
            if blancos:
                self.atacar(lado, p, min(blancos, key=lambda b: b.pv))
                break
        self.terminar_turno(lado)
