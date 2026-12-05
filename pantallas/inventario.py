"""Equipo, relaciones y bolsa del escudero, en tres solapas."""
import math
import pygame

from .base import (Pantalla, Boton, manejar_botones, texto, caja, barra, ANCHO, ORO, TENUE, TEXTO,
                   PANEL, PANEL2, BORDE, VERDE, ROJO, AZUL, FONDO, ELEMENTO)


class PantallaInventario(Pantalla):
    def __init__(self, app):
        super().__init__(app)
        self.solapa = "equipo"
        self.busqueda = ""
        self.resultado = None          # indice encontrado por busqueda binaria (o -1)

    def _atras(self):
        self.app.pop()

    def _ordenar(self, criterio):
        self.juego.criterio_bolsa = criterio
        self.resultado = None

    def _buscar(self):
        if self.busqueda:
            self.resultado = self.juego.bolsa("nombre").buscar_prefijo(self.busqueda)
            self.juego.criterio_bolsa = "nombre"

    def _botones(self):
        bs = [Boton((24 + i * 150, 58, 140, 34), n, lambda s=s: setattr(self, "solapa", s), k)
              for i, (n, s, k) in enumerate((("[1] Party", "equipo", pygame.K_1),
                                             ("[2] Relations", "relaciones", pygame.K_2),
                                             ("[3] Bag", "bolsa", pygame.K_3)))]
        bs.append(Boton((790, 58, 146, 34), "[Esc] Back", self._atras, pygame.K_ESCAPE))
        if self.solapa == "bolsa":
            for i, c in enumerate(("nombre", "tipo", "rareza")):
                bs.append(Boton((24 + i * 150, 560, 140, 38), f"Sort: {c}",
                                lambda c=c: self._ordenar(c), None,
                                color=(70, 80, 130) if self.juego.criterio_bolsa == c else PANEL2))
        return bs

    def manejar(self, ev):
        if manejar_botones(self._botones(), ev):
            return
        if self.solapa == "bolsa" and ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_RETURN:
                self._buscar()
            elif ev.key == pygame.K_BACKSPACE:
                self.busqueda = self.busqueda[:-1]
            elif ev.unicode and ev.unicode.isprintable() and not ev.unicode.isdigit():
                self.busqueda += ev.unicode

    # ------------------------------------------------------------ solapas
    def _equipo(self, surf):
        e = self.juego.equipo()
        texto(surf, f"{e.nombre}   ({e.cantidad()}/6)", 24, 108, 28, ORO)
        for i, p in enumerate(e.lista()):
            r = pygame.Rect(24, 148 + i * 62, 910, 56)
            caja(surf, r, PANEL)
            pygame.draw.rect(surf, ELEMENTO[p.elemento], (r.x + 3, r.y + 6, 7, r.h - 12), border_radius=3)
            texto(surf, p.nombre, r.x + 22, r.y + 8, 28, TEXTO)
            texto(surf, f"{p.clase} - {p.elemento}", r.x + 22, r.y + 33, 20, TENUE)
            texto(surf, f"HP {p.pv_max}   ATK {p.atq}   DEF {p.defensa}   SPD {p.vel}   range {p.alcance}"
                        + (f"   MP {p.mana_max}" if p.mana_max else ""), 300, r.y + 18, 22, TEXTO)
            rol = self.juego.c.aliados[p.nombre].get("rol", "")
            texto(surf, rol.split("[")[0].strip(), 300, r.y + 38, 17, TENUE)

    def _relaciones(self, surf):
        j = self.juego
        e = j.equipo()
        nombres = [p.nombre for p in e.lista()]
        rel = j.relaciones()
        sub = rel.subgrafo(nombres)                       # solo las aristas entre los del equipo
        cx, cy, R = 470, 330, 175
        pos = {n: (cx + R * math.cos(2 * math.pi * i / len(nombres) - math.pi / 2),
                   cy + R * 0.85 * math.sin(2 * math.pi * i / len(nombres) - math.pi / 2))
               for i, n in enumerate(nombres)}
        for (a, b), af in sub.items():
            (x1, y1), (x2, y2) = pos[a], pos[b]
            dx, dy = x2 - x1, y2 - y1
            d = math.hypot(dx, dy) or 1
            nx, ny = -dy / d * 9, dx / d * 9               # desplazar: ida y vuelta no se pisan
            p1, p2 = (x1 + nx + dx * .16, y1 + ny + dy * .16), (x2 + nx - dx * .16, y2 + ny - dy * .16)
            col = VERDE if af > 0 else ROJO if af < 0 else TENUE
            pygame.draw.line(surf, col, p1, p2, 2 + abs(af) // 40)
            ang = math.atan2(p2[1] - p1[1], p2[0] - p1[0])
            for s in (-0.45, 0.45):
                pygame.draw.line(surf, col, p2, (p2[0] - 12 * math.cos(ang + s), p2[1] - 12 * math.sin(ang + s)), 2)
            texto(surf, f"{af:+d}", p1[0] + (p2[0] - p1[0]) * .35 - 12, p1[1] + (p2[1] - p1[1]) * .35 - 9,
                  19, col)
        for n, (x, y) in pos.items():
            r = pygame.Rect(0, 0, 92, 34)
            r.center = (x, y)
            caja(surf, r, PANEL2, ELEMENTO[j.personaje(n).elemento], 8, 3)
            texto(surf, n, x, y - 8, 22, TEXTO, centrado=True)
        texto(surf, "Arrow A -> B: how A feels about B (-100..100). Not always mutual.", 24, 104, 20, TENUE)
        conocidos = rel.conocidos("Zalzur")                # BFS por afinidad positiva
        txt = ", ".join(f"{n} ({s})" for n, s in conocidos.items()) or "nobody yet"
        texto(surf, f"Friends of friends (BFS from Zalzur): {txt}", 24, 592, 19, TENUE, ancho=900)

    def _bolsa(self, surf):
        j = self.juego
        b = j.bolsa()
        texto(surf, f"Squire's bag   {b.cantidad()}/{b.capacidad}      sorted by {b.ordenada_por}",
              24, 104, 26, ORO)
        for i, it in enumerate(b.casilleros):
            r = pygame.Rect(24 + (i % 4) * 232, 146 + (i // 4) * 124, 222, 114)
            marcado = self.resultado is not None and self.resultado == i
            caja(surf, r, PANEL if it else (22, 24, 38), ORO if marcado else BORDE, 8, 3 if marcado else 2)
            if it:
                texto(surf, it.nombre, r.x + 12, r.y + 10, 24, TEXTO, ancho=198)
                texto(surf, f"{it.tipo}\n{it.rareza}" + ("\nKEY ITEM" if it.clave else "")
                      + (f"\nheals {it.curacion}" if it.curacion else ""), r.x + 12, r.y + 40, 19,
                      ORO if it.clave else TENUE)
            else:
                texto(surf, "empty", r.centerx, r.centery - 8, 20, (70, 74, 100), centrado=True)
        texto(surf, "Binary search by name:", 500, 568, 20, TENUE)
        caja(surf, (700, 558, 236, 38), (12, 14, 22))
        texto(surf, self.busqueda + "|", 710, 568, 22, TEXTO)
        if self.resultado is not None:
            msg = "not found" if self.resultado == -1 else f"found in slot {self.resultado + 1}"
            texto(surf, msg, 500, 592, 22, VERDE if self.resultado != -1 else ROJO)

    def dibujar(self, surf):
        surf.fill(FONDO)
        caja(surf, (0, 0, ANCHO, 48), PANEL, None, 0)
        texto(surf, "Party & bag", 24, 12, 32, ORO)
        mouse = pygame.mouse.get_pos()
        {"equipo": self._equipo, "relaciones": self._relaciones, "bolsa": self._bolsa}[self.solapa](surf)
        for b in self._botones():
            b.dibujar(surf, mouse)
