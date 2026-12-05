"""Menu principal: partida nueva, continuar (partidas guardadas en la base) y salir."""
import pygame

from datos import guardado
from logica.juego import Juego
from .base import (Pantalla, Boton, manejar_botones, texto, caja, ANCHO, ORO, TENUE, TEXTO,
                   FONDO, PANEL, BORDE)


class MenuPrincipal(Pantalla):
    def __init__(self, app):
        super().__init__(app)
        self.modo = "principal"
        self.mensaje = ""
        self.partidas = []

    def _nueva(self):
        from .exploracion import PantallaExploracion
        self.app.juego = Juego(self.app.contenido)
        self.app.raiz(PantallaExploracion(self.app))

    def _continuar(self):
        self.partidas = guardado.listar(self.app.ruta_db)[:8]
        self.modo = "partidas"
        self.mensaje = "" if self.partidas else "No saved games yet."

    def _cargar(self, id_):
        from .exploracion import PantallaExploracion
        partida = guardado.cargar(self.app.contenido.historia, id_, self.app.ruta_db)
        self.app.juego = Juego(self.app.contenido, partida)
        self.app.juego.restaurar_equipo()
        self.app.raiz(PantallaExploracion(self.app))

    def _botones(self):
        if self.modo == "principal":
            return [Boton((330, 300, 300, 50), "New game", self._nueva, pygame.K_n),
                    Boton((330, 362, 300, 50), "Continue", self._continuar, pygame.K_c),
                    Boton((330, 424, 300, 50), "Quit", lambda: setattr(self.app, "corriendo", False),
                          pygame.K_q)]
        bs = [Boton((330, 560, 300, 44), "Back", lambda: setattr(self, "modo", "principal"),
                    pygame.K_ESCAPE)]
        for i, (id_, nombre, fecha, dias, escena) in enumerate(self.partidas):
            bs.append(Boton((140, 150 + i * 46, 680, 40),
                            f"#{id_}  {fecha}   day {dias}   scene: {escena}",
                            lambda id_=id_: self._cargar(id_)))
        return bs

    def manejar(self, ev):
        manejar_botones(self._botones(), ev)

    def dibujar(self, surf):
        surf.fill(FONDO)
        texto(surf, "ZALZUR", ANCHO // 2, 110, 110, ORO, centrado=True)
        texto(surf, "a fantasy role-playing game", ANCHO // 2, 205, 30, TENUE, centrado=True)
        if self.modo == "partidas":
            texto(surf, "Saved games", ANCHO // 2, 105, 34, TEXTO, centrado=True)
            if self.mensaje:
                texto(surf, self.mensaje, ANCHO // 2, 280, 26, TENUE, centrado=True)
        mouse = pygame.mouse.get_pos()
        for b in self._botones():
            b.dibujar(surf, mouse)
        texto(surf, "Algorithms & Data Structures - final project", ANCHO // 2, 610, 20,
              TENUE, centrado=True)
