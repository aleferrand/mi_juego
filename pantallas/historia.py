"""La pantalla de la historia: muestra la escena actual y sus opciones.

Es el 'centro' del juego: desde aca se abren las conversaciones, los combates,
el mapa, el inventario y la cronica. Todo lo que pasa se apila en la Partida.
"""
import pygame

from datos import guardado
from .base import (Pantalla, Boton, manejar_botones, texto, caja, ANCHO, ALTO, ORO, TENUE,
                   TEXTO, PANEL, PANEL2, BORDE, VERDE, ROJO, AZUL, FONDO)


class PantallaHistoria(Pantalla):
    def __init__(self, app):
        super().__init__(app)
        self.mensaje = ""

    # ---------------------------------------------------------- acciones
    def _elegir(self, i):
        j = self.juego
        j.partida.elegir(i)
        destino = j.partida.actual.lugar
        self.mensaje = ""
        if (destino and destino != j.lugar) or j.partida.pendientes:
            self.app.pop()          # sigue en otro lugar (hay que caminar) o aparecen enemigos / alguien con quien hablar

    def _deshacer(self):
        if self.juego.puede_deshacer():
            antes = self.juego.lugar
            self.juego.deshacer()
            self.mensaje = "You turn back time and return to the previous choice."
            if self.juego.lugar != antes:
                self.app.pop()                  # el grupo vuelve a ese lugar
        else:
            self.mensaje = "You can only undo in a city or while carrying the Scrying Crystal."

    def _guardar(self):
        id_ = guardado.guardar(self.juego.partida, self.app.ruta_db)
        self.mensaje = f"Game saved (#{id_})."

    def _abrir(self, nombre):
        from .mapa import PantallaMapa
        from .inventario import PantallaInventario
        from .cronica import PantallaCronica
        pantalla = {"mapa": PantallaMapa, "inventario": PantallaInventario,
                    "cronica": PantallaCronica}[nombre]
        self.app.push(pantalla(self.app))

    def _menu(self):
        from .menu import MenuPrincipal
        self.app.raiz(MenuPrincipal(self.app))

    def _volver(self):
        self.app.pop()                          # de vuelta al mundo

    # ------------------------------------------------------------- botones
    def _botones(self):
        j, e = self.juego, self.juego.partida.actual
        bs = []
        if not e.es_final:
            for i, op in enumerate(e.opciones):
                bs.append(Boton((30, 392 + i * 52, 900, 46), f"{i + 1}.  {op.texto}",
                                lambda i=i: self._elegir(i), pygame.K_1 + i))
        else:
            bs.append(Boton((30, 392, 440, 46), "Read your chronicle",
                            lambda: self._abrir("cronica"), pygame.K_RETURN))
            bs.append(Boton((490, 392, 440, 46), "Back to main menu", self._menu, pygame.K_ESCAPE))
        y = 590
        bs += [Boton((30, y, 140, 34), "[U] Undo", self._deshacer, pygame.K_u,
                     habilitado=j.partida.puede_deshacer()),
               Boton((180, y, 140, 34), "[M] Map", lambda: self._abrir("mapa"), pygame.K_m),
               Boton((330, y, 190, 34), "[I] Party & bag", lambda: self._abrir("inventario"),
                     pygame.K_i),
               Boton((530, y, 150, 34), "[C] Chronicle", lambda: self._abrir("cronica"), pygame.K_c),
               Boton((690, y, 120, 34), "[S] Save", self._guardar, pygame.K_s),
               Boton((820, y, 110, 34), "[Esc] Back", self._volver,
                     None if e.es_final else pygame.K_ESCAPE)]
        return bs

    def manejar(self, ev):
        manejar_botones(self._botones(), ev)

    # -------------------------------------------------------------- dibujo
    def dibujar(self, surf):
        j, e = self.juego, self.juego.partida.actual
        surf.fill(FONDO)
        caja(surf, (0, 0, ANCHO, 48), PANEL, None, 0)
        texto(surf, e.lugar or j.lugar, 24, 14, 30, ORO)
        total = j.c.historia.contar_finales()
        info = (f"Day {j.dias}     Party {len(j.estado.equipo)}/6     "
                f"Endings {len(j.partida.finales_vistos)}/{total}")
        texto(surf, info, ANCHO - 24 - 380, 16, 24, TENUE)
        caja(surf, (30, 64, 900, 262), PANEL)
        texto(surf, e.texto, 52, 86, 30, TEXTO, ancho=856, espacio=6)
        if self.mensaje:
            texto(surf, self.mensaje, 30, 344, 22, AZUL, ancho=900)
        mouse = pygame.mouse.get_pos()
        for b in self._botones():
            b.dibujar(surf, mouse)
