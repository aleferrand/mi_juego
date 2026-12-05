"""Una escena guionada (cutscene): el guion (logica/guion.py) mueve a los actores y la pantalla
los dibuja sobre la zona de fondo. Espacio o clic pasan el dialogo; Esc saltea la escena (sin
saltear lo importante: las acciones pendientes igual se ejecutan)."""
import pygame

from logica.guion import Reproductor
from .actores import dibujar_actor, dibujar_globo
from .base import Pantalla, texto, caja, ANCHO, ALTO, ORO, TENUE, TEXTO, PANEL, BORDE

BARRA = 54          # las barras negras de cine


class PantallaEscena(Pantalla):
    def __init__(self, app, zona, guion_id):
        super().__init__(app)
        self.zona, self.id = zona, guion_id
        d = self.juego.c.guiones[guion_id]
        self.rep = Reproductor([dict(a) for a in d["actores"]], d["pasos"])
        self.t = 0.0
        self.cerrando = False

    def manejar(self, ev):
        if ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_ESCAPE:
                self.rep.saltar()
            elif ev.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_e):
                self.rep.avanzar_dialogo()
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            self.rep.avanzar_dialogo()

    def actualizar(self, dt):
        self.t += dt
        self.rep.actualizar(dt)
        if self.rep.terminado and not self.cerrando:
            self._terminar()

    def _terminar(self):
        """Fin de la escena: se registra en la cronica, el jugador queda donde termino Zalzur
        y, si el guion lo pide, la historia sigue sola (aca: empieza la batalla)."""
        from .exploracion import HUD
        j = self.juego
        self.cerrando = True
        j.partida.resolver_guion(self.id)
        z = self.rep.actores.get("z")
        if z is not None:
            self.zona.jugador.colocar(z.x, z.y + HUD)
            self.zona.rastro = []
            self.zona.inmune = 1.5
        if "avanzar_historia" in self.rep.acciones and not j.partida.actual.es_final:
            j.partida.elegir(0)
        self.app.pop()

    def dibujar(self, surf):
        from .exploracion import HUD
        self.zona.dibujar_fondo(surf)
        rep = self.rep
        sx = int(3 * (rep.sacudida > 0) * (1 if int(self.t * 40) % 2 else -1))      # temblor
        for a in sorted(rep.actores.values(), key=lambda a: a.y):
            if sx:
                a = type(a)(a.id, a.tipo, a.x + sx, a.y, a.estado, a.contra, a.visible)
                a.fase = rep.actores[a.id].fase
                a.dir = rep.actores[a.id].dir
            dibujar_actor(surf, a, rep.actores, HUD)
        if rep.linea:
            quien, mensaje = rep.linea
            dibujar_globo(surf, rep.actores[quien], mensaje, HUD)
        pygame.draw.rect(surf, (0, 0, 0), (0, 0, ANCHO, BARRA))               # barras de cine
        pygame.draw.rect(surf, (0, 0, 0), (0, ALTO - BARRA - 36, ANCHO, BARRA + 36))
        if rep.narracion:
            texto(surf, rep.narracion, ANCHO // 2, ALTO - BARRA - 28, 24, TEXTO,
                  ancho=ANCHO - 120, centrado=True)
        texto(surf, "[Space] continue    [Esc] skip", ANCHO - 280, ALTO - 24, 18, TENUE)
