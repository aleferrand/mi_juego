"""Pantallas de combate. La logica (logica/) NO dibuja: resuelve cada accion y
anota lo que paso en una cola de eventos; aca se REPRODUCE de a uno (0,6 s),
como en el ejemplo 17.

Tres modalidades, una pantalla para cada una:
  - Duelo 1 vs 1          (CombateDuelo)
  - Equipo contra equipo  (CombateEquipo): matriz 3x3, cartas, turnos
  - Equipo contra jefe    (CombateJefe): cola de prioridad por velocidad
"""
from collections import deque
import pygame

from logica.combate import AccionInvalida
from .base import (Pantalla, Boton, manejar_botones, texto, caja, barra, ANCHO, ALTO, ORO,
                   TENUE, TEXTO, PANEL, PANEL2, BORDE, VERDE, ROJO, AZUL, FONDO, VIOLETA,
                   ELEMENTO)

W, H, G, X0 = 176, 60, 6, 24
RITMO = 0.6


def rect_celda(lado, fila, col):
    """El rival (B) arriba con sus cartas al fondo; el jugador (A) abajo."""
    y = 28 + {2: 0, 1: 1, 0: 2}[fila] * 66 if lado == "B" else 248 + fila * 66
    return pygame.Rect(X0 + col * (W + G), y, W, H)


NOMBRES_HABILIDAD = {"ataque": "attack", "carga": "charge", "sombra": "shadow strike",
                     "estocada": "thrust", "lluvia": "arrow rain", "golpe": "strike",
                     "aliento": "fire breath", "coletazo": "tail sweep"}


def describir(ev):
    t = ev["tipo"]
    if t == "dano":
        hab = NOMBRES_HABILIDAD.get(ev.get("habilidad"), ev.get("habilidad", "attack"))
        return f"{ev['atacante']} hits {ev['blanco']} for {ev['cantidad']} ({hab})"
    if t == "muere":
        return f"{ev['personaje']} is defeated!"
    if t == "cura":
        return f"{ev['mago']} heals {ev['aliado']} (+{ev['cantidad']})"
    if t == "cura_equipo":
        return f"A blessing heals the whole team (+{ev['cantidad']})"
    if t == "objeto":
        return f"{ev['objeto']} used on {ev['aliado']} (+{ev['cantidad']})"
    if t == "magia":
        return f"{ev['mago']} casts {ev['magia']}"
    if t == "trampa":
        return "A trap is set, face down."
    if t == "trampa_disparada":
        return f"Trap! {ev['carta']} springs on {ev['victima']}"
    if t == "espejo":
        return f"Mirror! {ev['magia']} is turned back"
    if t == "proteger":
        return f"{ev['tanque']} guards the row"
    if t == "proteccion":
        return f"{ev['tanque']} takes the hit for {ev['en_lugar_de']}"
    if t == "accion_jefe":
        return {"golpe": f"{ev['jefe']} strikes!", "aliento": f"{ev['jefe']} breathes over a ROW!",
                "coletazo": f"{ev['jefe']} sweeps a COLUMN!"}[ev["accion"]]
    if t == "fase":
        return f"{ev['jefe']} enters phase {ev['fase']}: he is furious!"
    if t == "espera":
        return f"{ev['personaje']} waits."
    return None


def dibujar_ficha(surf, r, f, pv, vivo=True, sel=False, objetivo=False):
    obj = f["obj"]
    col = ELEMENTO.get(f["elemento"], TENUE)
    fondo = PANEL2 if vivo else (24, 26, 38)
    caja(surf, r, fondo, ORO if sel else ROJO if objetivo else BORDE, 8, 3 if sel else 2)
    pygame.draw.rect(surf, col, (r.x + 2, r.y + 6, 6, r.h - 12), border_radius=3)
    nombre = obj.nombre
    texto(surf, nombre, r.x + 14, r.y + 5, 21, TEXTO if vivo else TENUE)
    texto(surf, f"{f['clase']}", r.x + 14, r.y + 22, 17, TENUE)
    barra(surf, (r.x + 14, r.y + r.h - 16, r.w - 26, 9), pv, f["pv_max"],
          VERDE if pv > f["pv_max"] * 0.3 else ROJO)
    texto(surf, f"{pv}/{f['pv_max']}", r.right - 66, r.y + 22, 17, TENUE)
    if vivo and obj.mana_max:
        barra(surf, (r.x + 14, r.y + r.h - 25, r.w - 26, 4), obj.mana, obj.mana_max, AZUL)
    if vivo and getattr(obj, "descanso", 0) > 0:
        texto(surf, f"zz{obj.descanso}", r.right - 42, r.y + 5, 19, ORO)
    if not vivo:
        texto(surf, "KO", r.centerx, r.centery - 8, 26, ROJO, centrado=True)


class CombateBase(Pantalla):
    def __init__(self, app, combate_id=None, npc=None, enemigo=None, al_terminar=None, escala=None):
        super().__init__(app)
        self.combate_id, self.npc, self.enemigo, self.al_terminar = combate_id, npc, enemigo, al_terminar
        self.escala = escala
        self.modo, self.motor = self.juego.preparar_combate(combate_id, npc, enemigo, escala)
        self.cola, self.log, self.espera = deque(), [], 0.0
        self.mensaje, self.resultado = "", None
        self.pociones_usadas = []
        self.fichas, self.vista = [], {}
        self._snapshot()

    # -- ficha = foto inicial de cada combatiente (la logica quita a los caidos
    #    enseguida, pero la pantalla los muestra caer recien al reproducir el evento)
    def _agregar(self, lado, p, fila, col):
        self.fichas.append(dict(lado=lado, obj=p, clase=p.clase, elemento=p.elemento,
                                pv_max=p.pv_max, fila=fila, col=col))
        self.vista[p.nombre] = p.pv

    def _snapshot(self):
        raise NotImplementedError

    def ficha(self, nombre):
        return next(f for f in self.fichas if f["obj"].nombre == nombre)


    def _pociones_restantes(self):
        """Pociones de la bolsa menos las que ya se gastaron en este combate."""
        usadas = list(self.pociones_usadas)
        res = []
        for it in self.juego.pociones():
            if it.nombre in usadas:
                usadas.remove(it.nombre)
            else:
                res.append(it)
        return res

    def encolar(self):
        while self.motor.eventos:
            self.cola.append(self.motor.eventos.popleft())

    def reproducir(self, ev):
        t = ev["tipo"]
        if t == "dano":
            self.vista[ev["blanco"]] = ev["pv_restante"]
        elif t in ("cura", "objeto"):
            self.vista[ev["aliado"]] = ev["pv_restante"]
        elif t == "cura_equipo":
            self.vista.update(ev["pvs"])
        elif t == "trampa_disparada":
            self.vista[ev["victima"]] = ev["pv_restante"]
        elif t == "muere":
            self.vista[ev["personaje"]] = 0
        s = describir(ev)
        if s:
            self.log.append(s)
            self.log = self.log[-14:]

    def auto(self):
        pass

    def _gano_jugador(self, g):
        raise NotImplementedError

    def actualizar(self, dt):
        if self.resultado:
            return
        if self.cola:
            self.espera -= dt
            if self.espera <= 0:
                self.reproducir(self.cola.popleft())
                self.espera = RITMO
            return
        g = self.motor.ganador()
        if g:
            self.resultado = "victoria" if self._gano_jugador(g) else "derrota"
            return
        self.auto()

    # -- salida
    def _continuar(self):
        self.juego.fin_combate(self.combate_id, True, self.pociones_usadas)
        self.app.pop()
        if self.al_terminar:                 # avisa a quien lo pidio (un camino, una charla)
            self.al_terminar(True)

    def _reintentar(self):
        self.juego.restaurar_equipo()
        self.app.reemplazar(type(self)(self.app, self.combate_id, self.npc, self.enemigo,
                                       self.al_terminar, self.escala))

    def _menu(self):
        from .menu import MenuPrincipal
        self.app.raiz(MenuPrincipal(self.app))

    def _botones_resultado(self):
        if self.resultado == "victoria":
            return [Boton((330, 330, 300, 48), "Continue", self._continuar, pygame.K_RETURN)]
        return [Boton((330, 330, 300, 48), "Try again", self._reintentar, pygame.K_r),
                Boton((330, 392, 300, 48), "Main menu", self._menu, pygame.K_ESCAPE)]

    def _botones(self):
        return []

    def click_ficha(self, f):
        pass

    def manejar(self, ev):
        if self.resultado:
            manejar_botones(self._botones_resultado(), ev)
            return
        if manejar_botones(self._botones(), ev):
            return
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and not self.cola:
            for f in self.fichas:
                if self.vista[f["obj"].nombre] > 0 and self.rect_ficha(f).collidepoint(ev.pos):
                    self.click_ficha(f)
                    return

    def rect_ficha(self, f):
        return rect_celda(f["lado"], f["fila"], f["col"])

    def _dibujar_tablero(self, surf):
        for f in self.fichas:
            dibujar_ficha(surf, self.rect_ficha(f), f, self.vista[f["obj"].nombre],
                          self.vista[f["obj"].nombre] > 0, f is getattr(self, "sel", None),
                          f is getattr(self, "hover", None))

    def dibujar(self, surf):
        surf.fill(FONDO)
        mouse = pygame.mouse.get_pos()
        self.hover = None
        if getattr(self, "accion", None):
            self.hover = next((f for f in self.fichas if self.vista[f["obj"].nombre] > 0
                               and self.rect_ficha(f).collidepoint(mouse)), None)
        self._dibujar_tablero(surf)
        caja(surf, (600, 28, 336, 418), PANEL)
        texto(surf, "Battle log", 616, 36, 24, ORO)
        y = 66
        for linea in self.log[-13:]:
            y = texto(surf, linea, 616, y, 19, TEXTO, ancho=306, espacio=1) + 4
        if self.mensaje:
            texto(surf, self.mensaje, 24, 458, 22, AZUL, ancho=900)
        for b in self._botones():
            b.dibujar(surf, mouse)
        if self.resultado:
            vel = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
            vel.fill((0, 0, 0, 170))
            surf.blit(vel, (0, 0))
            texto(surf, "VICTORY!" if self.resultado == "victoria" else "DEFEAT",
                  ANCHO // 2, 230, 90, VERDE if self.resultado == "victoria" else ROJO,
                  centrado=True)
            for b in self._botones_resultado():
                b.dibujar(surf, mouse)


# ================================================================== DUELO
class CombateDuelo(CombateBase):
    def _snapshot(self):
        self._agregar("A", self.motor.heroe, 0, 1)
        self._agregar("B", self.motor.enemigo, 0, 1)
        self.log.append(f"A duel begins: {self.motor.heroe.nombre} vs {self.motor.enemigo.nombre}!")

    def _gano_jugador(self, g):
        return g == "heroe"

    def auto(self):
        if self.motor.turno == "enemigo":
            self.motor.turno_enemigo()
            self.encolar()

    def _hacer(self, fn):
        try:
            fn()
            self.mensaje = ""
            self.encolar()
        except (AccionInvalida, ValueError) as e:
            self.mensaje = str(e)

    def _botones(self):
        m = self.motor
        ok = not self.cola and m.turno == "heroe"
        return [Boton((24, 500, 200, 50), "[A] Attack", lambda: self._hacer(m.atacar_heroe),
                      pygame.K_a, ok),
                Boton((234, 500, 230, 50), "[H] Heal (20 MP)", lambda: self._hacer(m.curar_heroe),
                      pygame.K_h, ok and m.heroe.mana >= 20)]

    def dibujar(self, surf):
        super().dibujar(surf)
        if not self.resultado and not self.cola and self.motor.turno == "heroe":
            texto(surf, "Your turn.", 24, 580, 22, TENUE)


# ================================================================== EQUIPO
class CombateEquipo(CombateBase):
    def _snapshot(self):
        for lado in "AB":
            for p in self.motor.lados[lado].personajes():
                self._agregar(lado, p, p.fila, p.columna)
        self.sel, self.accion, self.hover = None, None, None
        self.log.append("Team battle! You move first. Select a fighter, then an action.")

    def _gano_jugador(self, g):
        return g == "A"

    def auto(self):
        if self.motor.turno == "B":
            self.motor.turno_ia("B")
            self.encolar()

    def _hacer(self, fn, gasto_pocion=None):
        try:
            fn()
            self.mensaje, self.accion = "", None
            if gasto_pocion:
                self.pociones_usadas.append(gasto_pocion)
            self.encolar()
        except (AccionInvalida, ValueError) as e:
            self.mensaje = str(e)

    def click_ficha(self, f):
        m, sel, obj = self.motor, self.sel, f["obj"]
        if f["lado"] == "A" and self.accion in (None, "atacar", "habilidad") :
            self.sel, self.accion = f, None
            self.mensaje = f"{obj.nombre} selected."
            return
        if sel is None:
            return
        actor = sel["obj"]
        if f["lado"] == "B" and self.accion == "atacar":
            self._hacer(lambda: m.atacar("A", actor, obj))
        elif f["lado"] == "B" and self.accion == "habilidad":
            self._hacer(lambda: actor.habilidad(m, "A", obj))
        elif f["lado"] == "A" and self.accion == "curar":
            self._hacer(lambda: m.curar("A", actor, obj))
        elif f["lado"] == "A" and self.accion == "pocion":
            item = self._pociones_restantes()[0]
            self._hacer(lambda: m.dar_objeto("A", actor, obj, item), item.nombre)

    def _pedir(self, accion, mensaje):
        self.accion, self.mensaje = accion, mensaje

    def _pedir_pocion(self):
        esc = self.motor.lados["A"].escudero()
        self.sel = next(f for f in self.fichas if f["obj"] is esc)     # el escudero da el objeto
        self._pedir("pocion", "Potion: choose an ally to heal.")

    def _habilidad(self):
        actor, m = self.sel["obj"], self.motor
        if actor.clase == "tanque":
            self._hacer(lambda: actor.habilidad(m, "A"))
        elif actor.clase == "mago":
            self._pedir("curar", "Heal: choose an ally.")
        else:
            self._pedir("habilidad", "Special ability: choose an enemy.")

    def _jugar_carta(self, carta):
        m, tab = self.motor, self.motor.lados["A"]
        mago = next((p for p in tab.personajes() if p.clase == "mago"), None)
        esc = tab.escudero()

        def hacer():
            if carta.tipo == "magia":
                m.lanzar_magia("A", mago, carta)
            else:
                m.colocar_trampa("A", esc, carta)
            tab.mano.remove(carta)
        self._hacer(hacer)

    def _botones(self):
        m = self.motor
        tab = m.lados["A"]
        ok = not self.cola and m.turno == "A"
        a = self.sel["obj"] if self.sel and self.vista[self.sel["obj"].nombre] > 0 else None
        mago = next((p for p in tab.personajes() if p.clase == "mago"), None)
        esc = tab.escudero()
        pocs = self._pociones_restantes()
        fila1 = [("[A] Attack", lambda: self._pedir("atacar", "Attack: choose an enemy."), pygame.K_a,
                  ok and a is not None and a.ataca),
                 ("[S] Skill", self._habilidad if a else None, pygame.K_s,
                  ok and a is not None and a.ataca),
                 ("[M] Magic", lambda: self._pedir("magia", "Choose a spell."), pygame.K_m,
                  ok and mago is not None),
                 ("[T] Trap", lambda: self._pedir("trampa", "Choose a trap."), pygame.K_t,
                  ok and esc is not None),
                 (f"[P] Potion ({len(pocs)})", self._pedir_pocion,
                  pygame.K_p, ok and esc is not None and bool(pocs)),
                 ("[E] End turn", lambda: self._hacer(lambda: m.terminar_turno("A")), pygame.K_e, ok)]
        bs, x = [], 24
        for etiqueta, fn, tecla, hab in fila1:
            bs.append(Boton((x, 500, 148, 44), etiqueta, fn, tecla, hab))
            x += 154
        if self.accion in ("magia", "trampa") and ok:
            tipo = "magia" if self.accion == "magia" else "trampa"
            x = 24
            for c in [c for c in tab.mano if c.tipo == tipo][:6]:
                coste = f" {c.mana}" if tipo == "magia" else ""
                habil = mago is not None and mago.mana >= c.mana if tipo == "magia" else True
                bs.append(Boton((x, 552, 150, 38), c.nombre + coste,
                                lambda c=c: self._jugar_carta(c), None, habil, PANEL))
                x += 156
        return bs

    def _dibujar_tablero(self, surf):
        super()._dibujar_tablero(surf)
        m = self.motor
        for lado in "AB":
            tab = m.lados[lado]
            vista = tab.vista_cartas() if lado == "B" else [None if c is None else c.nombre
                                                            for c in tab.celdas[2]]
            for col in range(3):
                r = rect_celda(lado, 2, col)
                carta = tab.celdas[2][col]
                caja(surf, r, (24, 26, 40) if carta is None else (60, 40, 80), BORDE if carta is None else VIOLETA)
                if carta is None:
                    texto(surf, "card slot", r.centerx, r.centery - 8, 18, (70, 74, 100), centrado=True)
                else:
                    texto(surf, vista[col], r.centerx, r.centery - 10, 24, ORO, centrado=True)
        texto(surf, "ENEMY", 600 - 70, 4, 18, ROJO)
        texto(surf, "YOUR TEAM", 24, 232, 18, VERDE)
        turno = "your turn" if m.turno == "A" else "enemy turn"
        texto(surf, f"Turn {m.num_turno} - {turno}", 24, 4, 20, TENUE)
        if self.sel:
            texto(surf, f"Selected: {self.sel['obj'].nombre}", 330, 4, 20, ORO)


# ================================================================== JEFE
class CombateJefe(CombateBase):
    def _snapshot(self):
        m = self.motor
        for p in m.tablero.personajes():
            self._agregar("A", p, p.fila, p.columna)
        self._agregar("B", m.jefe, 0, 1)
        self.sel, self.accion, self.hover = None, None, None
        self.log.append(f"{m.jefe.nombre} blocks your way! Speed decides who acts.")

    def rect_ficha(self, f):
        if f["lado"] == "B":
            return pygame.Rect(24, 28, 558, 96)
        return super().rect_ficha(f)

    def _gano_jugador(self, g):
        return g == "jugadores"

    def auto(self):
        m = self.motor
        if m.actual is None:
            m.siguiente()
        if m.actual is m.jefe:
            m.turno_jefe()
            self.encolar()

    def _hacer(self, fn, pocion=None):
        try:
            fn()
            self.mensaje, self.accion = "", None
            if pocion:
                self.pociones_usadas.append(pocion)
            self.encolar()
        except (AccionInvalida, ValueError) as e:
            self.mensaje = str(e)

    def click_ficha(self, f):
        m, actor = self.motor, self.motor.actual
        if f["lado"] != "A" or actor is None:
            return
        if self.accion == "curar":
            self._hacer(lambda: m.curar(actor, f["obj"]))
        elif self.accion == "pocion":
            item = self._pociones_restantes()[0]
            self._hacer(lambda: m.dar_objeto(actor, f["obj"], item), item.nombre)

    def _botones(self):
        m, actor = self.motor, self.motor.actual
        ok = not self.cola and actor is not None and actor is not m.jefe
        pocs = len(self._pociones_restantes())
        return [Boton((24, 500, 140, 44), "[A] Attack", lambda: self._hacer(lambda: m.atacar(actor)),
                      pygame.K_a, ok and actor.ataca),
                Boton((172, 500, 140, 44), "[H] Heal",
                      lambda: setattr(self, "accion", "curar") or setattr(self, "mensaje", "Heal: choose an ally."),
                      pygame.K_h, ok and actor.clase == "mago" and actor.mana >= 20),
                Boton((320, 500, 190, 44), f"[P] Potion ({pocs})",
                      lambda: setattr(self, "accion", "pocion") or setattr(self, "mensaje", "Potion: choose an ally."),
                      pygame.K_p, ok and actor.clase == "escudero" and pocs > 0),
                Boton((518, 500, 120, 44), "[W] Wait", lambda: self._hacer(lambda: m.esperar(actor)),
                      pygame.K_w, ok)]

    def _dibujar_tablero(self, surf):
        m = self.motor
        self.sel = next((f for f in self.fichas if f["obj"] is m.actual), None)   # resalta al que actua
        super()._dibujar_tablero(surf)
        texto(surf, f"Phase {m.fase}", 490, 64, 24, ORO if m.fase == 1 else ROJO)
        texto(surf, "Turn order (priority queue):", 24, 132, 20, TENUE)
        x = 24
        for t, c in m.orden_proximo(7):
            texto(surf, c.nombre, x, 154, 20, ROJO if c is m.jefe else TEXTO)
            x += fuente_ancho(c.nombre) + 10
        if m.actual is not None:
            texto(surf, f"Acting now: {m.actual.nombre}", 24, 190, 26, ORO)
        texto(surf, "YOUR TEAM", 24, 232, 18, VERDE)


def fuente_ancho(s):
    from .base import fuente
    return fuente(20).size(s)[0] + 6


def abrir_combate(app, combate_id=None, npc=None, enemigo=None, al_terminar=None, escala=None):
    """Elige la pantalla segun la modalidad del combate."""
    modo = app.juego.modo_de(combate_id, npc, enemigo)
    clase = {"duelo": CombateDuelo, "equipo": CombateEquipo, "jefe": CombateJefe}[modo]
    return clase(app, combate_id, npc, enemigo, al_terminar, escala)
