"""El mundo en vista desde arriba (top-down): se camina.

- PantallaExploracion: la zona de un LUGAR (bosque, ciudad, torre...). Tiene paredes,
  salidas hacia los lugares conectados y un marcador "!" donde ocurre la escena de la
  historia que toca. Pararse en el marcador y apretar E abre la escena.
- PantallaTramo: un TRAMO de un camino entre dos lugares. Cada tramo de la lista doblemente
  enlazada (logica/camino.py) es una pantalla propia, igual que una zona: se entra por una
  puerta, se sale por la otra y entre pantallas hay un fundido. El grupo esta siempre en un
  tramo (una referencia), avanza por `siguiente` y vuelve por `anterior`. Los obstaculos
  superados (guardian, emboscada, derrumbe) se BORRAN de la lista.
- Los ENEMIGOS son personajes que se ven en el mapa y patrullan por los NODOS de la zona
  (logica/patrulla.py). El combate empieza solo cuando se los toca.

Toda la logica (que hay en cada tramo, cuantos dias cuesta, que se desbloquea) viene
de logica/; aca solo se dibuja y se lee el teclado.
"""
import math
import random
import pygame

from datos import guardado
from datos.zonas import generar_tramo, ANCHO as ZW, ALTO as ZH
from logica.guion import Reproductor
from logica.patrulla import RedLaberinto, Patrulla
from .actores import dibujar_actor
from .base import (Pantalla, Boton, texto, caja, ANCHO, ALTO, ORO, TENUE, TEXTO, PANEL, BORDE,
                   VERDE, ROJO, AZUL, VIOLETA, FONDO, ELEMENTO, fuente)

HUD = 40                      # alto de la barra de arriba; el mundo se dibuja debajo
ZONA_H = 570                  # alto del mundo; abajo queda una barra de 30 px
VEL = 190
RADIO_INTERACCION = 100
COLOR_CLASE = {"mago": (150, 90, 220), "escudero": (190, 160, 90), "tanque": (110, 130, 150),
               "lancero": (90, 150, 200), "arquero": (90, 180, 110), "asesino": (80, 70, 90),
               "caballero": (190, 190, 205)}


class Jugador:
    """Zalzur, visto desde arriba. Posicion en float (el Rect solo guarda enteros)."""

    def __init__(self):
        self.x, self.y = 480.0, 400.0
        self.paso = 0.0
        self.mirando = 1

    @property
    def rect(self):                        # los pies: con esto choca contra paredes
        return pygame.Rect(int(self.x) - 10, int(self.y) + 2, 20, 14)

    def colocar(self, x, y):
        self.x, self.y = float(x), float(y)

    def mover(self, dx, dy, dt, paredes, limites):
        """Devuelve cuanto se movio. Cada eje por separado: asi se desliza por las paredes."""
        if dx and dy:
            dx, dy = dx * 0.7071, dy * 0.7071
        movido = 0.0
        ox = self.x
        self.x = min(max(self.x + dx * VEL * dt, limites.left + 12), limites.right - 12)
        if any(self.rect.colliderect(p) for p in paredes):
            self.x = ox
        oy = self.y
        self.y = min(max(self.y + dy * VEL * dt, limites.top + 14), limites.bottom - 20)
        if any(self.rect.colliderect(p) for p in paredes):
            self.y = oy
        movido = abs(self.x - ox) + abs(self.y - oy)
        if movido:
            self.paso += movido * 0.12
            if dx:
                self.mirando = 1 if dx > 0 else -1
        return movido


def dibujar_figura(surf, x, y, color, paso=0.0, sombrero=False, escala=1.0):
    """Un personaje sencillo hecho con formas (el arte no se evalua)."""
    bob = int(math.sin(paso) * 2)
    e = escala
    pygame.draw.ellipse(surf, (0, 0, 0, 80), (x - 11 * e, y + 10 * e, 22 * e, 8 * e))
    pygame.draw.rect(surf, color, (x - 9 * e, y - 6 * e + bob, 18 * e, 20 * e), border_radius=6)
    pygame.draw.circle(surf, (236, 206, 170), (int(x), int(y - 12 * e + bob)), int(7 * e))
    if sombrero:
        pygame.draw.polygon(surf, (90, 50, 150), [(x - 10 * e, y - 15 * e + bob),
                                                  (x + 10 * e, y - 15 * e + bob), (x, y - 36 * e + bob)])
        pygame.draw.line(surf, (150, 110, 60), (x + 13 * e, y - 14 * e + bob), (x + 13 * e, y + 14 * e + bob), 3)
        pygame.draw.circle(surf, ORO, (int(x + 13 * e), int(y - 16 * e + bob)), int(3 * e))


class PantallaMovil(Pantalla):
    """Lo comun de caminar: jugador, companeros que lo siguen, barra de arriba y atajos."""

    def __init__(self, app):
        super().__init__(app)
        self.jugador = Jugador()
        self.rastro = []
        self.mensaje, self.t_mensaje = "", 0.0
        self._cache_objetivo = (None, None)

    # -- a implementar
    def paredes(self):
        return []

    def limites(self):
        return pygame.Rect(0, HUD, ANCHO, ZONA_H)

    def titulo(self):
        return ""

    # -- movimiento
    def leer_direccion(self):
        k = pygame.key.get_pressed()
        return ((k[pygame.K_RIGHT] or k[pygame.K_d]) - (k[pygame.K_LEFT] or k[pygame.K_a]),
                (k[pygame.K_DOWN] or k[pygame.K_s]) - (k[pygame.K_UP] or k[pygame.K_w]))

    def mover_jugador(self, dx, dy, dt):
        if self.jugador.mover(dx, dy, dt, self.paredes(), self.limites()):
            if not self.rastro or math.dist(self.rastro[-1], (self.jugador.x, self.jugador.y)) > 5:
                self.rastro.append((self.jugador.x, self.jugador.y))
                self.rastro = self.rastro[-120:]

    def cofres_datos(self):
        return []

    def recoger_cofres(self):
        """Tocar un cofre lo abre (una sola vez: queda en la pila de eventos)."""
        j = self.juego
        for cid, x, y, item in self.cofres_datos():
            if cid in j.estado.recogidos:
                continue
            if math.dist((self.jugador.x, self.jugador.y), (x, y + HUD)) < 32:
                if len(j.estado.items) >= j.c.capacidad_bolsa:
                    self.decir("Your bag is full: make room to carry what is inside.")
                    continue
                j.partida.recoger(cid, item, j.lugar)
                self.decir(f"You open a chest: {item}!")

    def decir(self, msg, seg=3.5):
        self.mensaje, self.t_mensaje = msg, seg

    def actualizar(self, dt):
        self.t_mensaje = max(0.0, self.t_mensaje - dt)

    # -- atajos
    def manejar(self, ev):
        if ev.type != pygame.KEYDOWN:
            return
        from .mapa import PantallaMapa
        from .inventario import PantallaInventario
        from .cronica import PantallaCronica
        if ev.key == pygame.K_m:
            self.app.push(PantallaMapa(self.app))
        elif ev.key == pygame.K_i:
            self.app.push(PantallaInventario(self.app))
        elif ev.key == pygame.K_c:
            self.app.push(PantallaCronica(self.app))
        elif ev.key == pygame.K_p:
            id_ = guardado.guardar(self.juego.partida, self.app.ruta_db)
            self.decir(f"Game saved (#{id_}).")
        elif ev.key == pygame.K_ESCAPE:
            from .menu import MenuPrincipal
            self.app.raiz(MenuPrincipal(self.app))
        else:
            self.tecla(ev)

    def tecla(self, ev):
        pass

    # -- dibujo comun
    def dibujar_equipo(self, surf, cam_x=0):
        j = self.juego
        miembros = [j.personaje(n) for n in j.estado.equipo[1:]]
        for i, p in enumerate(miembros):
            k = (i + 1) * 14
            if len(self.rastro) > k:
                x, y = self.rastro[-k]
            else:
                x, y = self.jugador.x - 22 * (i + 1), self.jugador.y
            dibujar_figura(surf, x - cam_x, y + HUD * 0, COLOR_CLASE.get(p.clase, TENUE),
                           self.jugador.paso + i, escala=0.85)
        dibujar_figura(surf, self.jugador.x - cam_x, self.jugador.y, COLOR_CLASE["mago"],
                       self.jugador.paso, sombrero=True)

    def dibujar_hud(self, surf):
        j = self.juego
        caja(surf, (0, 0, ANCHO, HUD), PANEL, None, 0)
        texto(surf, self.titulo(), 14, 10, 28, ORO)
        texto(surf, f"Day {j.dias}   Party {len(j.estado.equipo)}/6   "
                    f"Endings {len(j.partida.finales_vistos)}/{j.c.historia.contar_finales()}",
              ANCHO - 330, 13, 22, TENUE)
        # barra de abajo: objetivo y atajos
        pygame.draw.rect(surf, PANEL, (0, ALTO - 30, ANCHO, 30))
        texto(surf, self.objetivo_texto(), 12, ALTO - 23, 20, ORO)
        texto(surf, "[M] map  [I] party  [C] chronicle  [P] save  [Esc] menu", ANCHO - 440,
              ALTO - 22, 18, TENUE)
        if self.t_mensaje > 0:
            caja(surf, (ANCHO // 2 - 340, HUD + 10, 680, 40), (20, 24, 40), ORO)
            texto(surf, self.mensaje, ANCHO // 2, HUD + 19, 22, TEXTO, centrado=True)

    def objetivo_texto(self):
        j = self.juego
        clave = (j.partida.actual.id, j.lugar, len(j.partida.pila))
        if self._cache_objetivo[0] != clave:
            ob = j.objetivo()
            if ob is None:
                txt = ("Story event here: stand on the marker and press [E]."
                       if j.partida.actual.lugar == j.lugar else "")
            else:
                destino, ruta, dias = ob
                txt = f"Objective: {destino} ({dias} day{'s' if dias != 1 else ''})   next stop: {ruta[1] if len(ruta) > 1 else '-'}"
            self._cache_objetivo = (clave, txt)
        return self._cache_objetivo[1]

    def siguiente_parada(self):
        ob = self.juego.objetivo()
        return ob[1][1] if ob and len(ob[1]) > 1 else None



# ============================================================ dibujo compartido
def dibujar_suelo(surf, color, semilla, flores=False):
    surf.fill(color)
    rng = random.Random(semilla)                              # motas: siempre iguales
    for _ in range(150):
        x, y = rng.randint(0, ANCHO), rng.randint(HUD, HUD + ZONA_H)
        c = tuple(max(0, min(255, v + rng.randint(-10, 10))) for v in color)
        pygame.draw.circle(surf, c, (x, y), rng.randint(2, 5))
    if flores:
        for _ in range(26):
            x, y = rng.randint(20, ANCHO - 20), rng.randint(HUD + 20, HUD + ZONA_H - 20)
            pygame.draw.circle(surf, rng.choice([(240, 220, 120), (230, 150, 170), (200, 200, 245)]), (x, y), 3)


def dibujar_decoracion(surf, decoracion):
    for tipo, x, y, w, h, color in decoracion:
        y += HUD
        if tipo == "arbol":
            pygame.draw.rect(surf, (80, 56, 36), (x - 4, y, 8, 16))
            pygame.draw.circle(surf, (24, 70, 40), (x, y - 6), 22)
            pygame.draw.circle(surf, (34, 92, 52), (x - 5, y - 11), 14)
        elif tipo == "roca":
            pygame.draw.ellipse(surf, (110, 112, 122), (x - 20, y - 14, 40, 30))
            pygame.draw.ellipse(surf, (140, 142, 152), (x - 12, y - 10, 24, 14))
        elif tipo == "charco":
            pygame.draw.ellipse(surf, (36, 96, 108), (x - w, y - h // 2, w * 2, h))
        elif tipo == "rio":
            pygame.draw.rect(surf, color, (x, y, w, h))
            for i in range(x + 12, x + w - 20, 46):
                pygame.draw.line(surf, (120, 170, 230), (i, y + h // 2 + (i // 46) % 3 * 8 - 8),
                                 (i + 24, y + h // 2 + (i // 46) % 3 * 8 - 8), 2)
        elif tipo == "trono":                                # el trono de Broot
            pygame.draw.rect(surf, (70, 60, 74), (x, y + 10, w, h - 10), border_radius=6)
            pygame.draw.rect(surf, color, (x + w // 2 - 34, y + 4, 68, h - 14), border_radius=8)
            pygame.draw.rect(surf, (200, 170, 70), (x + w // 2 - 34, y + 4, 68, 10), border_radius=4)
            for dx in (-60, 60):
                pygame.draw.polygon(surf, (255, 150, 40), [(x + w // 2 + dx - 8, y + 36), (x + w // 2 + dx + 8, y + 36), (x + w // 2 + dx, y + 8)])
        elif tipo == "adoquin":                              # el piso de las calles
            pygame.draw.rect(surf, color, (x, y, w, h))
            osc = tuple(max(0, c - 14) for c in color)
            for k in (26, 54):
                pygame.draw.line(surf, osc, (x, y + k), (x + w, y + k), 1)
                pygame.draw.line(surf, osc, (x + k, y), (x + k, y + h), 1)
        elif tipo == "pozo":
            cx, cy = x + w // 2, y + h // 2
            pygame.draw.circle(surf, (96, 96, 108), (cx, cy), 31)
            pygame.draw.circle(surf, (140, 140, 152), (cx, cy), 31, 4)
            pygame.draw.circle(surf, (44, 90, 130), (cx, cy), 21)
            pygame.draw.circle(surf, (110, 160, 210), (cx - 5, cy - 5), 6)
        elif tipo == "puesto":
            pygame.draw.rect(surf, (116, 80, 46), (x + 12, y + 34, w - 24, 30), border_radius=3)
            for k in range(6):
                pygame.draw.rect(surf, (200, 70, 60) if k % 2 == 0 else (240, 236, 226),
                                 (x + 10 + k * 10, y + 14, 10, 24))
            pygame.draw.circle(surf, (210, 90, 60), (x + 28, y + 44), 6)
            pygame.draw.circle(surf, (230, 200, 90), (x + 50, y + 44), 6)
        elif tipo == "barril":
            for ox in (22, 56):
                pygame.draw.ellipse(surf, (120, 82, 46), (x + ox - 16, y + 24, 32, 38))
                pygame.draw.ellipse(surf, (76, 50, 28), (x + ox - 16, y + 24, 32, 38), 3)
        elif tipo == "muelle":
            pygame.draw.rect(surf, color, (x, y, w, h))
            for k in range(0, h, 16):
                pygame.draw.line(surf, (96, 66, 38), (x, y + k), (x + w, y + k), 2)
        elif tipo == "puente_h":
            pygame.draw.rect(surf, color, (x, y + 8, w, h - 16))
            for k in range(x, x + w, 18):
                pygame.draw.line(surf, (96, 66, 38), (k, y + 8), (k, y + h - 8), 2)
        elif tipo == "torre":
            pygame.draw.rect(surf, color, (x + 25, y + 40, w - 50, h - 40), border_radius=4)
            pygame.draw.polygon(surf, (110, 80, 170), [(x + 15, y + 44), (x + w - 15, y + 44),
                                                       (x + w // 2, y - 10)])
            pygame.draw.rect(surf, (60, 50, 70), (x + w // 2 - 12, y + h - 42, 24, 42))
        elif tipo == "muralla":
            pygame.draw.rect(surf, color, (x, y, w, h))
            for i in range(x, x + w, 40):
                pygame.draw.rect(surf, (96, 58, 58), (i + 4, y - 14, 24, 16))
        else:                                                # casa / tienda / taberna / ruina
            pygame.draw.rect(surf, color, (x, y + h // 3, w, h - h // 3))
            pygame.draw.polygon(surf, tuple(max(0, c - 40) for c in color),
                                [(x - 8, y + h // 3), (x + w + 8, y + h // 3), (x + w // 2, y)])
            pygame.draw.rect(surf, (50, 36, 30), (x + w // 2 - 14, y + h - 34, 28, 34))
            if tipo in ("tienda", "taberna"):
                texto(surf, "SHOP" if tipo == "tienda" else "TAVERN", x + w // 2, y + h // 3 + 8,
                      20, TEXTO, centrado=True)


def dibujar_llamas(surf, decoracion, t):
    """Los techos de las casas en llamas, con humo (la ciudad esta bajo ataque)."""
    for tipo, x, y, w, h, _ in decoracion:
        if tipo not in ("casa", "tienda", "taberna") or (x // 80 + y // 80) % 3 == 1:
            continue
        y += HUD
        for k in range(3):
            fx = x + w * (0.25 + 0.25 * k)
            alto = 24 + 10 * math.sin(t * 7 + fx) + k * 3
            base = y + h // 3 + 4
            pygame.draw.polygon(surf, (240, 110, 30), [(fx - 12, base), (fx + 12, base), (fx + 3 * math.sin(t * 9 + k), base - alto)])
            pygame.draw.polygon(surf, (252, 206, 70), [(fx - 6, base), (fx + 6, base), (fx, base - alto * 0.6)])
        for k in range(4):
            fase = (t * 0.6 + k * 0.25) % 1.0
            pygame.draw.circle(surf, (70 + int(40 * fase), 70 + int(40 * fase), 76 + int(40 * fase)),
                               (int(x + w / 2 + 14 * math.sin(k + t)), int(y - 10 - fase * 70)), int(8 + fase * 14))


def dibujar_escombros(surf, centros, semilla):
    rng = random.Random(semilla)
    for celda in rng.sample(sorted(centros), min(16, len(centros))):
        cx, cy = centros[celda]
        x, y = cx + rng.randint(-26, 26), cy + rng.randint(-26, 26) + HUD
        pygame.draw.polygon(surf, (74, 70, 70), [(x - 9, y + 5), (x - 3, y - 6), (x + 8, y - 2), (x + 10, y + 6)])
        pygame.draw.line(surf, (40, 34, 30), (x - 12, y + 8), (x + 12, y + 2), 3)


def dibujar_muros(surf, muros, estilo):
    """Las paredes del laberinto, con el aspecto del lugar: arboles, rocas, setos, piedra o agua."""
    for x, y, w, h in muros:
        r = pygame.Rect(x, y + HUD, w, h)
        largo = max(w, h)
        n = max(1, largo // 24)
        if estilo == "piedra":
            pygame.draw.rect(surf, (104, 104, 116), r, border_radius=3)
            pygame.draw.rect(surf, (140, 140, 152), (r.x, r.y, r.w, 5), border_radius=3)
            pygame.draw.rect(surf, (66, 66, 78), r, 2, border_radius=3)
        elif estilo == "seto":
            pygame.draw.rect(surf, (36, 96, 52), r, border_radius=8)
            pygame.draw.rect(surf, (58, 130, 70), r.inflate(-8, -8), border_radius=6)
        elif estilo == "agua":
            pygame.draw.rect(surf, (28, 80, 100), r, border_radius=8)
            pygame.draw.rect(surf, (60, 130, 150), r.inflate(-10, -10), 2, border_radius=6)
        else:                                          # arbol / roca: una fila de piezas a lo largo
            for i in range(n):
                f = (i + 0.5) / n
                cx = r.x + (r.w * f if w > h else r.w / 2)
                cy = r.y + (r.h * f if h >= w else r.h / 2)
                if estilo == "arbol":
                    pygame.draw.circle(surf, (22, 64, 36), (int(cx), int(cy)), 19)
                    pygame.draw.circle(surf, (36, 92, 54), (int(cx) - 4, int(cy) - 5), 12)
                else:
                    pygame.draw.ellipse(surf, (108, 110, 120), (cx - 19, cy - 14, 38, 28))
                    pygame.draw.ellipse(surf, (138, 140, 150), (cx - 12, cy - 10, 22, 12))


def dibujar_cofres(surf, cofres, recogidos, t):
    for cid, x, y, _ in cofres:
        if cid in recogidos:
            continue
        y += HUD
        pygame.draw.circle(surf, (250, 220, 120), (x, y), int(20 + 3 * math.sin(t * 3)), 2)
        pygame.draw.rect(surf, (122, 78, 40), (x - 15, y - 9, 30, 20), border_radius=3)
        pygame.draw.rect(surf, (74, 44, 22), (x - 15, y - 9, 30, 20), 2, border_radius=3)
        pygame.draw.line(surf, (74, 44, 22), (x - 15, y), (x + 15, y), 2)
        pygame.draw.rect(surf, ORO, (x - 3, y - 3, 6, 7))


def dibujar_puerta(surf, rect, etiqueta, ok=True, sel=False, lado="N"):
    """La salida a otra zona o a otro tramo: la misma puerta en los dos casos."""
    r = pygame.Rect(rect).move(0, HUD)
    pygame.draw.rect(surf, (30, 26, 20), r)
    pygame.draw.rect(surf, ORO if sel else (VERDE if ok else ROJO), r, 3)
    lx, ly = r.centerx, r.centery - 8
    if lado in "NS":
        ly = r.y + (34 if lado == "N" else -22) - 8
    else:
        lx = min(max(r.x + (86 if lado == "O" else -86), 100), ANCHO - 100)
    texto(surf, etiqueta + ("" if ok else " [blocked]"), lx, ly, 18, ORO if sel else TENUE, centrado=True)


# ================================================================== enemigos
class EnemigoMundo:
    """Un enemigo que se ve en el mapa y patrulla por los nodos. Tocarlo inicia el combate."""

    def __init__(self, nombre, elemento, patrulla, combate_id=None, enemigo=None, grande=1.0, grupo=1,
                 escala=None, merodeador_id=None):
        self.nombre, self.elemento, self.patrulla = nombre, elemento, patrulla
        self.combate_id, self.enemigo = combate_id, enemigo
        self.grande, self.grupo = grande, grupo
        self.escala = escala                    # que tan fuerte es en el combate
        self.merodeador_id = merodeador_id      # si merodea por el mapa: se anota al vencerlo

    @property
    def x(self):
        return self.patrulla.x

    @property
    def y(self):
        return self.patrulla.y + HUD           # coordenadas de pantalla

    def toca(self, jugador):
        return math.dist((self.x, self.y), (jugador.x, jugador.y)) < 15 * self.grande + 12

    SPRITES = {"Skeleton": "esqueleto", "Bog wolf": "lobo", "Broot": "broot"}

    def dibujar(self, surf, t):
        tipo = self.SPRITES.get(self.nombre) or ("orco" if self.nombre.startswith("Orc") and self.grupo == 1
                                                 and self.grande < 1.5 else None)
        if tipo:                                         # un enemigo con figura propia
            from logica.guion import ActorGuion
            from .actores import PALETA
            a = ActorGuion("e", tipo, self.patrulla.x, self.patrulla.y,
                           "idle" if self.patrulla.pausa > 0 else "camina")
            a.fase, a.dir = t, self.patrulla.dir
            dibujar_actor(surf, a, {}, HUD)
            texto(surf, self.nombre, self.x, self.y - 40 * PALETA[tipo]["escala"] - 10, 18, ROJO, centrado=True)
            return
        col = ELEMENTO.get(self.elemento, ROJO)
        r = int(15 * self.grande)
        bob = int(math.sin(t * 6 + self.x) * 2)
        for k in range(self.grupo - 1, -1, -1):
            ox = (k - (self.grupo - 1) / 2) * r * 1.5
            x, y = self.x + ox, self.y + bob + (k % 2) * 6
            pygame.draw.ellipse(surf, (0, 0, 0), (x - r, y + r * 0.7, r * 2, r * 0.5))
            pygame.draw.circle(surf, col, (int(x), int(y)), r)
            pygame.draw.circle(surf, tuple(max(0, c - 70) for c in col), (int(x), int(y)), r, 3)
            d = self.patrulla.dir
            for dx in (-r * 0.35, r * 0.35):
                pygame.draw.circle(surf, (255, 255, 255), (int(x + dx + d * 2), int(y - r * 0.2)), max(2, r // 5))
                pygame.draw.circle(surf, (170, 20, 20), (int(x + dx + d * 3), int(y - r * 0.2)), max(1, r // 9))
        texto(surf, self.nombre, self.x, self.y - r - 24, 18, ROJO, centrado=True)


def crear_enemigo(juego, nombre, elemento, red, lejos_de, rng, **kw):
    nodo = red.nodo_lejos_de(lejos_de, 280, rng)
    if nodo is None:
        return None
    return EnemigoMundo(nombre, elemento, Patrulla(red, nodo, kw.pop("vel", 70), rng), **kw)


def enemigo_de_historia(juego, ef, red, lejos_de, rng):
    """El combate pendiente de una escena, hecho personaje del mapa."""
    d = juego.c.combates[ef["id"]]
    if d.get("spawn"):                                 # una escena lo hace aparecer en un lugar fijo
        info = juego.c.enemigos.get(d.get("enemigo"), {"elemento": "tierra"})
        nodo = red.nodo_cercano(d["spawn"])
        return EnemigoMundo(d.get("enemigo", "Enemy"), info["elemento"], Patrulla(red, nodo, 60, rng),
                            combate_id=ef["id"])
    if d["modo"] == "duelo":
        info = juego.c.enemigos[d["enemigo"]]
        return crear_enemigo(juego, d["enemigo"], info["elemento"], red, lejos_de, rng,
                             combate_id=ef["id"], vel=70)
    if d["modo"] == "equipo":
        return crear_enemigo(juego, "Orc war party", "tierra", red, lejos_de, rng,
                             combate_id=ef["id"], vel=55, grande=1.25, grupo=3)
    return crear_enemigo(juego, juego.c.jefe["nombre"], juego.c.jefe["elemento"], red, lejos_de, rng,
                         combate_id=ef["id"], vel=45, grande=2.2)


# ====================================================================== ZONA
class PantallaExploracion(PantallaMovil):
    def __init__(self, app, lugar=None, entrada=None):
        super().__init__(app)
        j = self.juego
        self.lugar = lugar or j.lugar
        j.lugar = self.lugar
        self.z = j.c.zonas[self.lugar]
        self._paredes = [pygame.Rect(r) for r in self.z["paredes"]]
        self.salidas = [(pygame.Rect(s["rect"]), s) for s in self.z["salidas"]]
        x, y = self.z["spawn"]
        for s in self.z["salidas"]:
            if s["destino"] == entrada:
                x, y = s["entrada"]
        self.jugador.colocar(x, y + HUD)
        self.red = RedLaberinto(self.z["laberinto"], self.z["centros"])      # los nodos SON las celdas
        self.enemigos = []
        self.t = 0.0
        self.gracia = 0.6                     # un momento sin salidas al llegar
        self.inmune = 1.2                     # sin combates al llegar ni despues de pelear
        self._fase, self._ambiente = None, None
        self.sincronizar_enemigos()

    def paredes(self):
        return [p.move(0, HUD) for p in self._paredes]

    _paredes_mundo = paredes

    def cofres_datos(self):
        return self.z["cofres"]

    def titulo(self):
        return self.lugar

    def marcador(self):
        mx, my = self.z["marcador"]
        return mx, my + HUD

    # -- enemigos: salen de los combates pendientes de la escena de ESTE lugar
    def sincronizar_enemigos(self):
        j = self.juego
        pend = [ef for ef in j.partida.pendientes if ef["tipo"] == "combate"] \
            if j.partida.actual.lugar == self.lugar else []
        ids = {ef["id"] for ef in pend}
        self.enemigos = [e for e in self.enemigos if e.combate_id in ids]
        ya = {e.combate_id for e in self.enemigos}
        for ef in pend:
            if ef["id"] not in ya:
                e = enemigo_de_historia(j, ef, self.red,
                                        (self.jugador.x, self.jugador.y - HUD), j.rng)
                if e:
                    self.enemigos.append(e)

    def pendiente_charla(self):
        p = self.juego.partida
        if p.actual.lugar != self.lugar or not p.pendientes:
            return None
        if any(ef["tipo"] in ("combate", "guion") for ef in p.pendientes):
            return None
        return next((ef for ef in p.pendientes if ef["tipo"] == "conversacion"), None)

    def pendiente_guion(self):
        p = self.juego.partida
        if p.actual.lugar != self.lugar:
            return None
        return next((ef for ef in p.pendientes if ef["tipo"] == "guion"), None)

    def en_llamas(self):
        """Artonia arde hasta que termina la primera batalla."""
        return bool(self.z.get("aldea")) and self.lugar == "Artonia" \
            and not self.juego.escena_visitada("despues")

    def sincronizar_ambiente(self):
        """La gente que se ve en el pueblo segun como va la historia."""
        fase = self.juego.fase_aldea(self.lugar)
        if fase != self._fase:
            self._fase = fase
            actores = self.juego.c.ambientes.get(self.lugar, {}).get(fase) if fase else None
            self._ambiente = Reproductor([dict(a) for a in actores], []) if actores else None

    def escena_aqui(self):
        p = self.juego.partida
        if p.actual.lugar != self.lugar:
            return None
        if not p.pendientes or self.pendiente_charla():
            return p.actual
        return None

    def cerca_del_marcador(self):
        return math.dist((self.jugador.x, self.jugador.y), self.marcador()) <= RADIO_INTERACCION

    def tecla(self, ev):
        if ev.key in (pygame.K_e, pygame.K_SPACE, pygame.K_RETURN) \
                and self.escena_aqui() and self.cerca_del_marcador():
            ch = self.pendiente_charla()
            if ch:                                           # primero se habla con el personaje
                from .conversacion import PantallaConversacion
                self.app.push(PantallaConversacion(self.app, ch["id"]))
            else:
                from .historia import PantallaHistoria
                self.app.push(PantallaHistoria(self.app))

    def objetivo_texto(self):
        j = self.juego
        if self.enemigos:
            return "Enemies are patrolling here. Touch one to fight (or avoid them)."
        if self.pendiente_charla():
            return "Someone is waiting here: stand on the marker and press [E] to talk."
        return super().objetivo_texto()

    def actualizar(self, dt):
        super().actualizar(dt)
        self.t += dt
        self.gracia = max(0.0, self.gracia - dt)
        self.inmune = max(0.0, self.inmune - dt)
        j = self.juego
        if j.lugar != self.lugar:             # deshacer o viaje rapido: se cambia de zona
            self.app.fundido_a(PantallaExploracion(self.app, j.lugar))
            return
        guion = self.pendiente_guion()
        if guion:                             # una escena guionada: se ve apenas se llega
            from .escena import PantallaEscena
            self.app.push(PantallaEscena(self.app, self, guion["id"]))
            return
        self.sincronizar_enemigos()
        self.sincronizar_ambiente()
        if self._ambiente:
            self._ambiente.actualizar(dt)
        for e in self.enemigos:
            e.patrulla.actualizar(dt)
        dx, dy = self.leer_direccion()
        self.mover_jugador(dx, dy, dt)
        self.recoger_cofres()
        if self.inmune <= 0:
            for e in self.enemigos:
                if e.toca(self.jugador):
                    from .combate import abrir_combate
                    self.inmune = 1.5
                    self.app.push(abrir_combate(self.app, combate_id=e.combate_id))
                    return
        if self.gracia <= 0:
            pies = self.jugador.rect.move(0, -HUD)
            for rect, s in self.salidas:
                if pies.colliderect(rect):
                    self.salir(s)
                    break

    def limites(self):
        return pygame.Rect(0, HUD, ANCHO, ZONA_H)

    def salir(self, s):
        ok, motivo = self.juego.camino_transitable(self.lugar, s["destino"])
        if not ok:
            self.decir(f"{motivo}  ({self.lugar} - {s['destino']})")
            x, y = s["entrada"]
            self.jugador.colocar(x, y + HUD)
            self.gracia = 0.5
            return
        self.app.fundido_a(entrar_camino(self.app, self.lugar, s["destino"]))

    # -- dibujo
    def dibujar_fondo(self, surf):
        """Todo menos el grupo, los enemigos y el marcador (lo reutiliza la escena guionada)."""
        z = self.z
        dibujar_suelo(surf, z["suelo"], self.lugar)
        dibujar_decoracion(surf, z["decoracion"])
        dibujar_muros(surf, z["muros"], z["estilo"])
        siguiente = self.siguiente_parada()
        for rect, s in self.salidas:                         # las puertas encima: se leen siempre
            ok = self.juego.camino_transitable(self.lugar, s["destino"])[0]
            dibujar_puerta(surf, rect, f"{s['destino']} ({s['dias']}d)", ok,
                           s["destino"] == siguiente, s["lado"])
        dibujar_cofres(surf, z["cofres"], self.juego.estado.recogidos, self.t)
        if self.en_llamas():
            dibujar_escombros(surf, z["centros"], self.lugar)
            dibujar_llamas(surf, z["decoracion"], self.t)
        if self._ambiente:
            for a in sorted(self._ambiente.actores.values(), key=lambda a: a.y):
                dibujar_actor(surf, a, self._ambiente.actores, HUD)

    def dibujar(self, surf):
        self.dibujar_fondo(surf)
        z = self.z
        if self.escena_aqui():                               # marcador de la historia
            mx, my = self.marcador()
            pulso = 4 * math.sin(self.t * 4)
            pygame.draw.polygon(surf, ORO, [(mx, my - 18 - pulso), (mx + 13, my - pulso),
                                            (mx, my + 18 - pulso), (mx - 13, my - pulso)])
            texto(surf, "!", mx, my - 9 - pulso, 28, FONDO, centrado=True)
            if self.cerca_del_marcador():
                texto(surf, "[E] Talk" if self.pendiente_charla() else "[E] Continue the story",
                      mx, my - 52, 22, ORO, centrado=True)
        for e in self.enemigos:
            e.dibujar(surf, self.t)
        self.dibujar_equipo(surf)
        self.dibujar_hud(surf)


# ===================================================================== CAMINO
ETIQUETA = {"emboscada": "ambush territory", "mercader": "merchant", "guardian": "guardian",
            "derrumbe": "rockslide", "llanura": "plains", "bosque": "forest", "pantano": "swamp",
            "colina": "hills", "puente": "bridge", "cueva": "caves"}


class RutaCamino:
    """Un camino visto desde el sentido del viaje. Avanzar es `siguiente` y volver es `anterior`
    de la lista doblemente enlazada; si se viaja al reves se recorre al reves."""

    def __init__(self, juego, origen, destino):
        self.mundo = juego.mundo()
        arista = self.mundo.camino(origen, destino)
        self.camino = arista.datos["tramos"]
        self.adelante = arista.datos["origen"] == origen
        self.a_orig = arista.datos["origen"]
        self.b_orig = destino if origen == self.a_orig else origen
        self.origen, self.destino, self.dias = origen, destino, arista.peso

    def tramos(self):
        return list(self.camino.recorrer(self.adelante))

    def primero(self):
        return self.camino.cabeza if self.adelante else self.camino.cola

    def siguiente(self, t):
        return t.siguiente if self.adelante else t.anterior

    def anterior(self, t):
        return t.anterior if self.adelante else t.siguiente


def entrar_camino(app, origen, destino):
    ruta = RutaCamino(app.juego, origen, destino)
    return PantallaTramo(app, ruta, ruta.primero(), "izq")


class PantallaTramo(PantallaMovil):
    def __init__(self, app, ruta, tramo, entrada="izq"):
        super().__init__(app)
        self.ruta, self.tramo = ruta, tramo
        lista = ruta.tramos()
        self.k = lista.index(tramo) + 1
        self.n = len(lista)
        ocurrencia = sum(1 for t in lista[:self.k - 1] if t.evento == tramo.evento)
        self.d = generar_tramo(tramo.evento, f"{ruta.a_orig}{ruta.b_orig}{ocurrencia}")
        self._paredes = [pygame.Rect(r) for r in self.d["paredes"]]
        self.bloqueo = pygame.Rect(self.d["bloqueo"]) if self.d["bloqueo"] else None
        self.npc_visible = self.d["npc"] is not None
        self.eliminado, self.sig, self.ant = False, None, None
        x, y = self.d["entrada_izq" if entrada == "izq" else "entrada_der"]
        self.jugador.colocar(x, y + HUD)
        self.gracia, self.inmune, self.t = 0.5, 1.2, 0.0      # al llegar: un momento sin peleas
        self.enemigos = []
        j = self.juego
        red = RedLaberinto(self.d["laberinto"], self.d["centros"])     # los nodos SON las celdas
        if tramo.evento == "emboscada":                  # un enemigo que hay que vencer para seguir
            nombre = j.rng.choice(j.c.emboscadas)
            e = crear_enemigo(j, nombre, j.c.enemigos[nombre]["elemento"], red, (x, y), j.rng,
                              enemigo=nombre, vel=75)
            if e:
                self.enemigos.append(e)
        cfg = j.c.merodeadores.get(tramo.evento)         # los que merodean por esta clase de lugar
        if cfg:
            for i in range(cfg["n"]):
                mid = f"{ruta.a_orig}>{ruta.b_orig}:{tramo.evento}{ocurrencia}:{i}"
                if mid in j.estado.derrotados:           # a este ya lo venciste
                    continue
                nombre = random.Random(mid).choice(cfg["enemigos"])
                e = crear_enemigo(j, nombre, j.c.enemigos[nombre]["elemento"], red, (x, y), j.rng,
                                  enemigo=nombre, escala=cfg["escala"], merodeador_id=mid, vel=70)
                if e:
                    self.enemigos.append(e)

    # -- geometria
    def paredes(self):
        ps = [p.move(0, HUD) for p in self._paredes]
        if self.bloqueo and not self.eliminado:
            ps.append(self.bloqueo.move(0, HUD))
        return ps

    def limites(self):
        return pygame.Rect(0, HUD, ANCHO, ZONA_H)

    def cofres_datos(self):
        return self.d["cofres"]

    def titulo(self):
        r = self.ruta
        return f"{r.origen} > {r.destino}   [{self.k}/{self.n}] {ETIQUETA.get(self.tramo.evento, self.tramo.evento)}"

    def _vecinos(self):
        if self.eliminado:
            return self.ant, self.sig
        return self.ruta.anterior(self.tramo), self.ruta.siguiente(self.tramo)

    def _etiqueta_puerta(self, adelante):
        ant, sig = self._vecinos()
        v = sig if adelante else ant
        if v is None:
            return self.ruta.destino if adelante else self.ruta.origen
        return ETIQUETA.get(v.evento, v.evento)

    def cerca_del_npc(self):
        if not self.d["npc"] or not self.npc_visible:
            return False
        nx, ny = self.d["npc"]
        return math.dist((self.jugador.x, self.jugador.y), (nx, ny + HUD)) <= RADIO_INTERACCION

    # -- movimiento entre tramos: `siguiente` y `anterior`
    def ir_adelante(self):
        _, sig = self._vecinos()
        if sig is None:
            self.llegar()
        else:
            self.app.fundido_a(PantallaTramo(self.app, self.ruta, sig, "izq"))

    def ir_atras(self):
        ant, _ = self._vecinos()
        if ant is None:
            self.app.fundido_a(PantallaExploracion(self.app, self.ruta.origen,
                                                   entrada=self.ruta.destino))
        else:
            self.app.fundido_a(PantallaTramo(self.app, self.ruta, ant, "der"))

    def llegar(self):
        j, r = self.juego, self.ruta
        j.partida.registrar_viaje([r.origen, r.destino], r.dias)    # viajar suma dias
        j.lugar = r.destino
        self.app.fundido_a(PantallaExploracion(self.app, r.destino, entrada=r.origen))

    def derrotado(self, e):
        """Un enemigo que merodeaba fue vencido: se anota (no vuelve) y desaparece del mapa."""
        self.juego.partida.derrotar(e.merodeador_id, e.nombre, self.ruta.origen)
        if e in self.enemigos:
            self.enemigos.remove(e)
        self.decir(f"You defeated the {e.nombre}.")

    def superado(self, avanzar=True):
        """Borrar del medio de la lista: el obstaculo ya no esta, ni ahora ni al volver."""
        if self.eliminado:
            return
        self.ant, self.sig = self.ruta.anterior(self.tramo), self.ruta.siguiente(self.tramo)
        self.ruta.camino.eliminar(self.tramo)
        self.juego.partida.eliminar_tramo(self.ruta.a_orig, self.ruta.b_orig, self.tramo.evento)
        self.eliminado, self.npc_visible, self.enemigos = True, False, []
        if avanzar:
            self.ir_adelante()

    # -- interacciones
    def tecla(self, ev):
        if ev.key not in (pygame.K_e, pygame.K_SPACE, pygame.K_RETURN) or not self.cerca_del_npc():
            return
        ev_t = self.tramo.evento
        if ev_t == "mercader":
            from .conversacion import PantallaConversacion
            self.app.push(PantallaConversacion(self.app, "mercader", al_terminar=self.tras_mercader))
        elif ev_t == "guardian":
            from .conversacion import PantallaConversacion
            self.app.push(PantallaConversacion(self.app, "guardian_puente",
                                               al_terminar=self.tras_guardian))
        elif ev_t == "derrumbe":
            self.decir("You clear the rockslide off the road.")
            self.superado(avanzar=False)

    def tras_mercader(self, resultado):
        if resultado == "pasar":
            self.juego.partida.dar_item("Pocion", self.ruta.origen)
            self.decir("The merchant sells you a potion.")
        self.superado(avanzar=False)             # el mercader sigue su camino; el tramo se borra

    def tras_guardian(self, resultado):
        r = self.ruta
        if resultado == "pasar":
            self.juego.partida.abrir_camino(r.a_orig, r.b_orig)
            self.decir("The guardian steps aside. The road is open!")
            self.superado(avanzar=False)
        else:
            self.decir("The guardian turns you back.")
            self.app.fundido_a(PantallaExploracion(self.app, r.origen, entrada=r.destino))

    def actualizar(self, dt):
        super().actualizar(dt)
        self.t += dt
        self.gracia = max(0.0, self.gracia - dt)
        self.inmune = max(0.0, self.inmune - dt)
        j = self.juego
        if j.lugar != self.ruta.origen:          # viaje rapido desde el mapa
            self.app.fundido_a(PantallaExploracion(self.app, j.lugar))
            return
        for e in self.enemigos:
            e.patrulla.actualizar(dt)
        dx, dy = self.leer_direccion()
        self.mover_jugador(dx, dy, dt)
        self.recoger_cofres()
        if self.inmune <= 0:
            for e in self.enemigos:
                if e.toca(self.jugador):
                    from .combate import abrir_combate
                    self.inmune = 1.5
                    cb = (lambda v, e=e: self.derrotado(e)) if e.merodeador_id \
                        else (lambda v: self.superado(avanzar=True))
                    self.app.push(abrir_combate(self.app, enemigo=e.enemigo, escala=e.escala,
                                                al_terminar=cb))
                    return
        if self.gracia <= 0:
            pies = self.jugador.rect.move(0, -HUD)
            if pies.colliderect(pygame.Rect(self.d["puerta_der"])):
                self.ir_adelante()
            elif pies.colliderect(pygame.Rect(self.d["puerta_izq"])):
                self.ir_atras()

    # -- dibujo
    def dibujar(self, surf):
        d, t = self.d, self.tramo
        dibujar_suelo(surf, d["suelo"], f"{self.ruta.a_orig}{self.k}{t.evento}",
                      flores=t.evento in ("llanura", "mercader"))
        dibujar_decoracion(surf, d["decoracion"])
        dibujar_muros(surf, d["muros"], d["estilo"])
        dibujar_cofres(surf, d["cofres"], self.juego.estado.recogidos, self.t)
        dibujar_puerta(surf, d["puerta_izq"], self._etiqueta_puerta(False), lado="O")
        dibujar_puerta(surf, d["puerta_der"], self._etiqueta_puerta(True), sel=True, lado="E")
        if self.bloqueo and not self.eliminado:
            r = self.bloqueo.move(0, HUD)
            if t.evento == "derrumbe":
                for i in range(7):
                    pygame.draw.ellipse(surf, (118, 116, 124), (r.x + (i % 3) * 22, r.y + (i // 3) * 24, 38, 32))
            else:
                pygame.draw.rect(surf, (90, 80, 70), r.inflate(-14, -14), 3, border_radius=4)
        if self.npc_visible and d["npc"]:
            nx, ny = d["npc"]
            col = (170, 140, 70) if t.evento == "mercader" else (120, 130, 170)
            if t.evento != "derrumbe":
                dibujar_figura(surf, nx, ny + HUD, col, escala=1.3 if t.evento == "guardian" else 1.0)
            if self.cerca_del_npc():
                msg = {"mercader": "[E] Talk", "guardian": "[E] Answer the riddles",
                       "derrumbe": "[E] Clear the rocks"}[t.evento]
                texto(surf, msg, nx, ny + HUD - 56, 22, ORO, centrado=True)
        for e in self.enemigos:
            e.dibujar(surf, self.t)
        self.dibujar_equipo(surf)
        self.dibujar_hud(surf)

    def objetivo_texto(self):
        if self.enemigos:
            return "An enemy patrols this stretch. Touch it to fight, or sneak past."
        if self.bloqueo and not self.eliminado:
            return "The way is blocked. Go up to it and press [E]."
        return super().objetivo_texto()
