"""Una conversacion: se recorre el arbol respondiendo; cada respuesta cambia la
afinidad del personaje hacia Zalzur. Al llegar a una hoja la charla termina."""
import pygame

from logica.dialogo import Conversacion
from logica.partida import PartidaError
from .base import (Pantalla, Boton, manejar_botones, texto, caja, barra, ANCHO, ORO, TENUE,
                   TEXTO, PANEL, VERDE, ROJO, AZUL, FONDO)

FINALES = {"reclutar": "{npc} joins your party!",
           "irse": "{npc} turns and walks away.",
           "pasar": "{npc} lets you pass.",
           "combate": "{npc} draws a weapon: it's a fight!"}


class PantallaConversacion(Pantalla):
    def __init__(self, app, conv_id, al_terminar=None):
        super().__init__(app)
        self.al_terminar = al_terminar
        d = self.juego.c.conversaciones[conv_id]
        self.conv_id, self.npc = conv_id, d["npc"]
        self.conv = Conversacion(d["raiz"], self.npc, d["inicial"])
        self.nota = ""

    def _responder(self, i):
        self.conv.responder(i)

    def _terminar(self):
        res = self.conv.resultado
        try:
            self.juego.partida.resolver_charla(self.conv_id, self.npc,
                                               self.conv.cambio_afinidad, res)
        except PartidaError:        # equipo lleno: no se puede sumar
            res = "irse"
            self.juego.partida.resolver_charla(self.conv_id, self.npc,
                                               self.conv.cambio_afinidad, res)
        cb = self.al_terminar
        if res == "combate":
            from .combate import abrir_combate
            self.app.reemplazar(abrir_combate(
                self.app, npc=self.npc,
                al_terminar=(lambda v: cb("pasar" if v else "irse")) if cb else None))
        else:
            self.app.pop()
            if cb:
                cb(res)

    def _botones(self):
        if self.conv.terminada:
            return [Boton((330, 520, 300, 48), "Continue", self._terminar, pygame.K_RETURN)]
        return [Boton((40, 360 + i * 56, 880, 48), f"{i + 1}.  {r.texto}",
                      lambda i=i: self._responder(i), pygame.K_1 + i)
                for i, r in enumerate(self.conv.actual.respuestas)]

    def manejar(self, ev):
        manejar_botones(self._botones(), ev)

    def dibujar(self, surf):
        surf.fill(FONDO)
        caja(surf, (0, 0, ANCHO, 52), PANEL, None, 0)
        texto(surf, f"Conversation with {self.npc}", 24, 14, 30, ORO)
        # medidor de afinidad (-100 .. 100)
        a = self.conv.afinidad
        texto(surf, "Affinity", 640, 8, 20, TENUE)
        pygame.draw.rect(surf, (12, 14, 22), (640, 28, 290, 12), border_radius=5)
        pygame.draw.line(surf, TENUE, (785, 24), (785, 44), 2)
        w = int(abs(a) / 100 * 145)
        pygame.draw.rect(surf, VERDE if a >= 0 else ROJO,
                         (785, 28, w, 12) if a >= 0 else (785 - w, 28, w, 12), border_radius=5)
        texto(surf, f"{a:+d}", 900, 8, 22, VERDE if a >= 0 else ROJO)
        nodo = self.conv.actual
        caja(surf, (40, 80, 880, 250), PANEL)
        texto(surf, nodo.hablante, 64, 100, 34, ORO)
        texto(surf, nodo.texto, 64, 148, 30, TEXTO, ancho=832, espacio=6)
        if self.conv.terminada:
            res = self.conv.resultado
            color = VERDE if res == "reclutar" else ROJO if res == "combate" else AZUL
            texto(surf, FINALES[res].format(npc=self.npc), ANCHO // 2, 440, 34, color,
                  centrado=True)
        mouse = pygame.mouse.get_pos()
        for b in self._botones():
            b.dibujar(surf, mouse)
