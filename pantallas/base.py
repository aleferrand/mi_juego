"""Base de las pantallas: colores, texto, botones y la App con su pila de pantallas.

Las pantallas SI usan pygame (la logica no). Cada una recibe la App, que
guarda el Juego en curso. La App mantiene una PILA de pantallas: la de
arriba es la que se ve; al terminar se la desapila y reaparece la de abajo.
"""
import pygame

from .textos import traducir

ANCHO, ALTO = 960, 640

FONDO = (16, 18, 30)
PANEL = (30, 34, 56)
PANEL2 = (42, 47, 76)
BORDE = (78, 88, 135)
TEXTO = (234, 234, 242)
TENUE = (146, 152, 182)
ORO = (242, 200, 88)
ROJO = (224, 84, 84)
VERDE = (96, 202, 124)
AZUL = (96, 156, 236)
VIOLETA = (170, 120, 230)
ELEMENTO = {"fuego": (230, 100, 60), "aire": (150, 210, 235), "tierra": (160, 125, 80),
            "agua": (70, 130, 230), "luz": (250, 235, 150), "oscuridad": (120, 70, 150)}

_fuentes = {}


def fuente(tam):
    if tam not in _fuentes:
        _fuentes[tam] = pygame.font.Font(None, tam)
    return _fuentes[tam]


def texto(surf, s, x, y, tam=22, color=TEXTO, ancho=None, centrado=False, espacio=3):
    """Dibuja texto (con corte de linea si hay `ancho`). Devuelve la y siguiente."""
    f = fuente(tam)
    lineas = []
    for parrafo in traducir(str(s)).split("\n"):
        if ancho is None:
            lineas.append(parrafo)
            continue
        actual = ""
        for palabra in parrafo.split(" "):
            prueba = (actual + " " + palabra).strip()
            if f.size(prueba)[0] <= ancho or not actual:
                actual = prueba
            else:
                lineas.append(actual)
                actual = palabra
        lineas.append(actual)
    for ln in lineas:
        img = f.render(ln, True, color)
        surf.blit(img, (x - img.get_width() // 2 if centrado else x, y))
        y += img.get_height() + espacio
    return y


def caja(surf, rect, color=PANEL, borde=BORDE, radio=8, grosor=2):
    pygame.draw.rect(surf, color, rect, border_radius=radio)
    if borde:
        pygame.draw.rect(surf, borde, rect, grosor, border_radius=radio)


def barra(surf, rect, valor, maximo, color=VERDE):
    pygame.draw.rect(surf, (12, 14, 22), rect, border_radius=4)
    if maximo > 0 and valor > 0:
        w = max(2, int(rect[2] * min(1.0, valor / maximo)))
        pygame.draw.rect(surf, color, (rect[0], rect[1], w, rect[3]), border_radius=4)


class Boton:
    def __init__(self, rect, etiqueta, accion=None, tecla=None, habilitado=True, color=PANEL2):
        self.rect = pygame.Rect(rect)
        self.etiqueta, self.accion, self.tecla = etiqueta, accion, tecla
        self.habilitado, self.color = habilitado, color

    def dibujar(self, surf, mouse):
        encima = self.habilitado and self.rect.collidepoint(mouse)
        col = tuple(min(255, c + 22) for c in self.color) if encima else self.color
        if not self.habilitado:
            col = (28, 30, 44)
        caja(surf, self.rect, col, ORO if encima else BORDE)
        tam = 22 if self.rect.h >= 34 else 20
        f = fuente(tam)
        while f.size(traducir(self.etiqueta))[0] > self.rect.w - 14 and tam > 14:
            tam -= 1
            f = fuente(tam)
        img = f.render(traducir(self.etiqueta), True, TEXTO if self.habilitado else (90, 94, 118  ))
        surf.blit(img, (self.rect.centerx - img.get_width() // 2,
                        self.rect.centery - img.get_height() // 2))

    def click(self, pos):
        if self.habilitado and self.rect.collidepoint(pos) and self.accion:
            self.accion()
            return True
        return False


def manejar_botones(botones, ev):
    """Click o tecla sobre una lista de botones. True si alguno respondio."""
    if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
        return any(b.click(ev.pos) for b in botones)
    if ev.type == pygame.KEYDOWN:
        for b in botones:
            if b.tecla is not None and ev.key == b.tecla and b.habilitado and b.accion:
                b.accion()
                return True
    return False


class Pantalla:
    def __init__(self, app):
        self.app = app

    @property
    def juego(self):
        return self.app.juego

    def manejar(self, ev):
        pass

    def actualizar(self, dt):
        pass

    def dibujar(self, surf):
        surf.fill(FONDO)


class App:
    def __init__(self, contenido, ruta_db=None):
        pygame.init()
        pygame.display.set_caption("Zalzur - A Fantasy RPG")
        self.surf = pygame.display.set_mode((ANCHO, ALTO))
        self.reloj = pygame.time.Clock()
        self.contenido = contenido
        self.ruta_db = ruta_db
        self.juego = None
        self.pila = []
        self.corriendo = True
        self.fundido = None             # transicion entre pantallas (fade a negro)
        self.sin_fundido = False        # las pruebas la apagan para no esperar

    def fundido_a(self, pantalla, duracion=0.22):
        """Cambia a otra pantalla con un fundido a negro (las entradas a otra zona o
        a otro tramo del camino se sienten igual que entrar a una ciudad)."""
        if self.sin_fundido:
            self.reemplazar(pantalla)
        elif self.fundido is None:
            self.fundido = dict(fase="sale", t=0.0, dur=duracion, destino=pantalla)

    # -- pila de pantallas
    def push(self, p):
        self.pila.append(p)

    def pop(self):
        if self.pila:
            self.pila.pop()

    def reemplazar(self, p):
        self.pop()
        self.push(p)

    def raiz(self, p):
        self.pila = [p]

    @property
    def actual(self):
        return self.pila[-1] if self.pila else None

    # -- bucle
    def frame(self, dt=1 / 60, eventos=None):
        for ev in (pygame.event.get() if eventos is None else eventos):
            if ev.type == pygame.QUIT:
                self.corriendo = False
            elif self.actual and self.fundido is None:          # durante el fundido no se juega
                self.actual.manejar(ev)
        f = self.fundido
        if self.actual and f is None:
            self.actual.actualizar(dt)
        if self.actual:
            self.actual.dibujar(self.surf)
        if f is not None:
            f["t"] += dt
            alfa = min(1.0, f["t"] / f["dur"])
            if f["fase"] == "sale" and alfa >= 1.0:
                self.reemplazar(f["destino"])
                f["fase"], f["t"] = "entra", 0.0
                alfa = 1.0
            elif f["fase"] == "entra" and alfa >= 1.0:
                self.fundido = None
                alfa = 0.0
            velo = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
            velo.fill((0, 0, 0, int(255 * (alfa if f["fase"] == "sale" else 1.0 - alfa))))
            self.surf.blit(velo, (0, 0))
        pygame.display.flip()

    def run(self):
        while self.corriendo:
            self.frame(self.reloj.tick(60) / 1000.0)
        pygame.quit()

    def captura(self, ruta):
        pygame.image.save(self.surf, ruta)
