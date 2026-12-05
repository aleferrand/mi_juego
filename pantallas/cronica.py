"""La cronica: la pila de eventos leida de abajo hacia arriba (3.1)."""
import pygame

from .base import (Pantalla, Boton, manejar_botones, texto, caja, ANCHO, ALTO, ORO, TENUE, TEXTO,
                   PANEL, BORDE, VERDE, AZUL, ROJO, FONDO, VIOLETA)

COLORES = {"decision": ORO, "charla": VIOLETA, "combate": ROJO, "reclutamiento": VERDE,
           "objeto": AZUL, "viaje": TENUE, "mundo": TENUE, "final": ORO}


class PantallaCronica(Pantalla):
    def __init__(self, app):
        super().__init__(app)
        self.scroll = 0

    def _atras(self):
        self.app.pop()

    def manejar(self, ev):
        manejar_botones([Boton((790, 8, 150, 34), "[Esc] Back", self._atras, pygame.K_ESCAPE)], ev)
        if ev.type == pygame.MOUSEWHEEL:
            self.scroll = max(0, self.scroll - ev.y * 3)
        if ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_DOWN:
                self.scroll += 2
            elif ev.key == pygame.K_UP:
                self.scroll = max(0, self.scroll - 2)

    def dibujar(self, surf):
        j = self.juego
        eventos = j.partida.cronica()                     # de la base de la pila a la cima
        surf.fill(FONDO)
        caja(surf, (0, 0, ANCHO, 48), PANEL, None, 0)
        texto(surf, "Chronicle", 24, 12, 32, ORO)
        total = j.c.historia.contar_finales()
        texto(surf, f"{len(eventos)} events   |   endings discovered: "
                    f"{len(j.partida.finales_vistos)} of {total}", 220, 17, 22, TENUE)
        self.scroll = min(self.scroll, max(0, len(eventos) - 14))
        y = 64
        for i, ev in enumerate(eventos[self.scroll:self.scroll + 14], self.scroll + 1):
            r = pygame.Rect(24, y, 912, 38)
            caja(surf, r, PANEL, BORDE, 6, 1)
            texto(surf, f"{i}.", r.x + 8, r.y + 10, 20, TENUE)
            texto(surf, ev.tipo, r.x + 50, r.y + 10, 20, COLORES.get(ev.tipo, TEXTO))
            texto(surf, ev.descripcion[:70], r.x + 170, r.y + 10, 20, TEXTO)
            texto(surf, f"{ev.lugar or ''}", r.x + 730, r.y + 10, 19, TENUE)
            y += 42
        texto(surf, "First line = start of the journey; last line = where you are now. "
                    "Scroll with the wheel or arrow keys.", 24, 608, 19, TENUE)
        Boton((790, 8, 150, 34), "[Esc] Back").dibujar(surf, pygame.mouse.get_pos())
