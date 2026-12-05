"""La pantalla del mapa (3.2): el mundo es un grafo ponderado.

- Aro VERDE: lugares a los que se puede llegar por caminos abiertos (BFS propio).
- Linea AZUL gruesa: la ruta de menos dias hasta el lugar elegido (Dijkstra propio).
- Linea roja punteada: camino bloqueado (con su requisito).
- El panel lista los TRAMOS de cada camino de la ruta (lista doblemente enlazada),
  recorridos hacia adelante o hacia atras segun el sentido del viaje.
"""
import math
import pygame

from .base import (Pantalla, Boton, manejar_botones, texto, caja, ANCHO, ALTO, ORO, TENUE, TEXTO,
                   PANEL, BORDE, VERDE, ROJO, AZUL, VIOLETA, FONDO)

AREA = pygame.Rect(16, 56, 660, 570)


class PantallaMapa(Pantalla):
    def __init__(self, app):
        super().__init__(app)
        j = self.juego
        self.mundo = j.mundo()
        self.pos = {n: (AREA.x + fx * (AREA.w - 40) + 20, AREA.y + fy * (AREA.h - 40) + 20)
                    for n, (fx, fy) in j.c.posiciones.items()}
        self.alcanzables = self.mundo.alcanzables(j.lugar)         # BFS
        self.sel = None
        self.ruta, self.dias, self.forzada = [], None, []
        self.aviso = ""

    def _elegir(self, nombre):
        self.sel = nombre
        self.aviso = ""
        self.dias, self.ruta = self.mundo.ruta_mas_corta(self.juego.lugar, nombre)   # Dijkstra
        self.forzada = []
        if self.dias is None:                    # no hay camino abierto: ¿que lo bloquea?
            d, r = self.mundo.grafo.dijkstra(self.juego.lugar, nombre)
            self.forzada = [(a, b, self.mundo.camino(a, b).datos.get("requisito"))
                            for a, b in zip(r, r[1:]) if self.mundo.camino(a, b).datos["bloqueado"]]

    def _atras(self):
        self.app.pop()

    def _viajar(self):
        dias, msg = self.juego.viaje_rapido(self.sel)
        if dias is None:
            self.aviso = msg
        else:
            self.app.pop()                      # el mundo nota el cambio de lugar y arma la zona

    def manejar(self, ev):
        if manejar_botones(self._botones(), ev):
            return
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            for n, (x, y) in self.pos.items():
                if math.hypot(ev.pos[0] - x, ev.pos[1] - y) <= 22:
                    self._elegir(n)

    def _botones(self):
        puede = self.sel is not None and self.dias is not None and len(self.ruta) > 1
        return [Boton((700, 540, 230, 40), "[Enter] Fast travel", self._viajar, pygame.K_RETURN, puede),
                Boton((700, 590, 230, 36), "[Esc] Back", self._atras, pygame.K_ESCAPE)]

    # ------------------------------------------------------------ dibujo
    def _punteada(self, surf, a, b, color, ancho=3):
        d = math.hypot(b[0] - a[0], b[1] - a[1]) or 1
        for t in range(0, int(d), 14):
            p1 = (a[0] + (b[0] - a[0]) * t / d, a[1] + (b[1] - a[1]) * t / d)
            p2 = (a[0] + (b[0] - a[0]) * min(t + 7, d) / d, a[1] + (b[1] - a[1]) * min(t + 7, d) / d)
            pygame.draw.line(surf, color, p1, p2, ancho)

    def dibujar(self, surf):
        j = self.juego
        surf.fill(FONDO)
        caja(surf, (0, 0, ANCHO, 48), PANEL, None, 0)
        texto(surf, "World map", 24, 12, 32, ORO)
        texto(surf, f"You are in: {j.lugar}   |   Day {j.dias}", 330, 16, 24, TENUE)
        caja(surf, AREA, (22, 28, 44))
        en_ruta = set(zip(self.ruta, self.ruta[1:])) | set(zip(self.ruta[1:], self.ruta))
        # caminos
        for a, aristas in self.mundo.grafo.ady.items():
            for e in aristas:
                b = e.destino
                if a >= b:
                    continue
                pa, pb = self.pos[a], self.pos[b]
                bloqueado = e.datos.get("bloqueado")
                if (a, b) in en_ruta:
                    pygame.draw.line(surf, AZUL, pa, pb, 7)
                elif bloqueado:
                    self._punteada(surf, pa, pb, ROJO)
                else:
                    pygame.draw.line(surf, (120, 128, 165), pa, pb, 3)
                mx, my = pa[0] + (pb[0] - pa[0]) * 0.4, pa[1] + (pb[1] - pa[1]) * 0.4
                texto(surf, f"{e.peso}d", mx - 9, my - 18, 20, ORO if (a, b) in en_ruta else TEXTO)
        # lugares
        for n, (x, y) in self.pos.items():
            tipo = self.mundo.lugares[n]["tipo"]
            color = ORO if tipo == "ciudad" else VIOLETA
            if n in self.alcanzables and n != j.lugar:
                pygame.draw.circle(surf, VERDE, (x, y), 21, 3)          # BFS
            pygame.draw.circle(surf, color, (x, y), 15)
            if n == j.lugar:
                pygame.draw.circle(surf, (255, 255, 255), (x, y), 21, 3)
            if n == self.sel:
                pygame.draw.circle(surf, AZUL, (x, y), 25, 3)
            texto(surf, n, x, y + 24, 19, TEXTO, centrado=True)
        # panel lateral
        caja(surf, (688, 56, 260, 520), PANEL)
        y = texto(surf, "Route planner", 702, 66, 26, ORO) + 6
        if self.sel is None:
            y = texto(surf, "Click a place to plan the shortest route.", 702, y, 20, TENUE, ancho=232)
        else:
            y = texto(surf, f"To: {self.sel}", 702, y, 22, TEXTO, ancho=232)
            if self.dias is None:
                y = texto(surf, "No open road leads there yet.", 702, y + 4, 20, ROJO, ancho=232)
                for a, b, req in self.forzada:
                    y = texto(surf, f"Blocked: {a} - {b}\n  needs: {req}", 702, y + 4, 18, TENUE, ancho=232)
            elif not self.ruta[1:]:
                y = texto(surf, "You are already here.", 702, y + 4, 20, TENUE)
            else:
                y = texto(surf, f"{self.dias} days of travel", 702, y + 2, 24, AZUL) + 4
                for u, v in zip(self.ruta, self.ruta[1:]):
                    datos = self.mundo.camino(u, v).datos
                    adelante = datos["origen"] == u
                    tramos = [t.evento for t in datos["tramos"].recorrer(adelante)]
                    y = texto(surf, f"{u} > {v}", 702, y + 2, 18, TEXTO, ancho=232)
                    y = texto(surf, " - ".join(tramos), 702, y, 16, TENUE, ancho=232) + 2
        y = 400
        for color, linea in ((VERDE, "green ring: reachable (BFS)"), (AZUL, "blue: shortest route"),
                             (ROJO, "red dashes: blocked road"), (ORO, "gold: city   purple: special")):
            texto(surf, linea, 702, y, 18, color)
            y += 22
        mouse = pygame.mouse.get_pos()
        if self.aviso:
            texto(surf, self.aviso, 702, 500, 17, ROJO, ancho=232)
        for b in self._botones():
            b.dibujar(surf, mouse)
