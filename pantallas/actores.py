"""Dibujo de los actores de las escenas guionadas y de la gente del mapa (el arte no se evalua:
estan hechos con formas). La logica (logica/guion.py) solo dice donde esta cada uno y que hace."""
import math
import pygame

from .base import texto, fuente, TEXTO, PANEL, BORDE, ORO, ROJO
from .textos import traducir

PALETA = {"zalzur": dict(ropa=(150, 90, 220), piel=(236, 206, 170), escala=1.0),
          "guardia": dict(ropa=(86, 108, 170), piel=(236, 206, 170), escala=1.0),
          "orco": dict(ropa=(112, 78, 52), piel=(98, 156, 74), escala=1.2),
          "aldeano": dict(ropa=(172, 142, 112), piel=(236, 206, 170), escala=0.9),
          "esqueleto": dict(ropa=(214, 214, 200), piel=(232, 232, 220), escala=1.0),
          "lobo": dict(ropa=(120, 126, 140), piel=(150, 156, 170), escala=1.0),
          "broot": dict(ropa=(96, 60, 46), piel=(98, 156, 74), escala=2.1)}


def _arma(surf, x, y, tipo, angulo, e):
    largo = 22 * e
    fin = (x + math.cos(angulo) * largo, y + math.sin(angulo) * largo)
    if tipo == "guardia":
        pygame.draw.line(surf, (210, 214, 224), (x, y), fin, 3)
        pygame.draw.line(surf, (120, 90, 50), (x - 3, y), (x + 3, y), 3)
    else:                                              # el orco con una maza
        pygame.draw.line(surf, (96, 66, 38), (x, y), fin, 5)
        pygame.draw.circle(surf, (70, 70, 76), (int(fin[0]), int(fin[1])), int(5 * e))


def dibujar_actor(surf, a, actores, dy=0):
    """Dibuja un ActorGuion. `actores`: todos (para saber contra quien pelea)."""
    if not a.visible:
        return
    p = PALETA[a.tipo]
    e = p["escala"]
    x, y = a.x, a.y + dy
    bob = 0
    mira = a.dir
    angulo, golpe = -0.8, 0.0
    if a.estado in ("camina", "huye"):
        bob = int(math.sin(a.fase * (15 if a.estado == "huye" else 9)) * 2)
    if a.estado == "pelea" and a.contra in actores:
        o = actores[a.contra]
        vx, vy = o.x - a.x, o.y - a.y
        d = math.hypot(vx, vy) or 1
        golpe = max(0.0, math.sin(a.fase * 7))
        x += vx / d * 9 * golpe
        y += vy / d * 9 * golpe
        mira = 1 if vx >= 0 else -1
        angulo = (-1.2 + 2.0 * golpe) if mira > 0 else math.pi - (-1.2 + 2.0 * golpe)
    pygame.draw.ellipse(surf, (0, 0, 0), (x - 12 * e, y + 10 * e, 24 * e, 8 * e))
    if a.tipo == "lobo":                               # un lobo: cuatro patas, cabeza y cola
        pat = int(math.sin(a.fase * 12) * 3) if a.estado in ("camina", "huye") else 0
        pygame.draw.ellipse(surf, p["ropa"], (x - 20, y - 6 + bob, 40, 18))
        for dx, dp in ((-14, pat), (-6, -pat), (6, pat), (14, -pat)):
            pygame.draw.rect(surf, (88, 92, 104), (x + dx - 2, y + 8 + bob, 4, 8 + dp))
        hx = x + 20 * mira
        pygame.draw.ellipse(surf, p["piel"], (hx - 10, y - 12 + bob, 20, 16))
        pygame.draw.polygon(surf, (88, 92, 104), [(hx - 6, y - 11 + bob), (hx - 2, y - 20 + bob), (hx + 1, y - 11 + bob)])
        pygame.draw.polygon(surf, (88, 92, 104), [(hx + 2, y - 11 + bob), (hx + 6, y - 20 + bob), (hx + 9, y - 11 + bob)])
        pygame.draw.circle(surf, (230, 60, 50), (int(hx + 5 * mira), int(y - 7 + bob)), 2)
        pygame.draw.line(surf, p["ropa"], (x - 20 * mira, y - 2 + bob), (x - 31 * mira, y - 10 + bob), 4)
        return
    if a.estado == "cae":                              # tirado en el suelo
        pygame.draw.rect(surf, p["ropa"], (x - 20 * e, y + 2, 38 * e, 14 * e), border_radius=6)
        pygame.draw.circle(surf, p["piel"], (int(x - 24 * e), int(y + 8)), int(7 * e))
        texto(surf, "x", x - 24 * e, y + 1, 18, ROJO, centrado=True)
        return
    inclin = 4 if a.estado == "huye" else 0
    pygame.draw.rect(surf, p["ropa"], (x - 9 * e + inclin * mira, y - 6 * e + bob, 18 * e, 20 * e), border_radius=6)
    hx, hy = x + inclin * mira, y - 12 * e + bob
    pygame.draw.circle(surf, p["piel"], (int(hx), int(hy)), int(7 * e))
    if a.tipo == "zalzur":
        pygame.draw.polygon(surf, (90, 50, 150), [(hx - 10 * e, hy - 3 * e), (hx + 10 * e, hy - 3 * e),
                                                  (hx, hy - 24 * e)])
        pygame.draw.line(surf, (150, 110, 60), (x + 13 * e, y - 14 * e + bob), (x + 13 * e, y + 14 * e + bob), 3)
        pygame.draw.circle(surf, ORO, (int(x + 13 * e), int(y - 16 * e + bob)), int(3 * e))
    elif a.tipo == "guardia":
        pygame.draw.arc(surf, (190, 194, 204), (hx - 8, hy - 9, 16, 16), 0, math.pi, 5)
        pygame.draw.rect(surf, (190, 194, 204), (hx - 8, hy - 3, 16, 3))
    elif a.tipo == "esqueleto":
        for sx in (-3, 3):
            pygame.draw.circle(surf, (30, 30, 36), (int(hx + sx * e), int(hy - 1 * e)), max(2, int(2 * e)))
        for k in range(3):                              # las costillas
            pygame.draw.line(surf, (150, 150, 140), (x - 7 * e, y - 3 * e + k * 5 * e + bob),
                             (x + 7 * e, y - 3 * e + k * 5 * e + bob), 2)
    elif a.tipo == "broot":
        pygame.draw.polygon(surf, (236, 196, 70), [(hx - 9 * e, hy - 6 * e), (hx - 9 * e, hy - 13 * e), (hx - 4 * e, hy - 9 * e),
                                                   (hx, hy - 15 * e), (hx + 4 * e, hy - 9 * e), (hx + 9 * e, hy - 13 * e),
                                                   (hx + 9 * e, hy - 6 * e)])
        for sx in (-3, 3):
            pygame.draw.polygon(surf, (240, 240, 230), [(hx + sx * e, hy + 4 * e), (hx + (sx + 2) * e, hy + 4 * e),
                                                        (hx + sx * e + e, hy + 9 * e)])
        for sx in (-1, 1):
            pygame.draw.circle(surf, (200, 40, 30), (int(hx + sx * 3 * e), int(hy - 1 * e)), max(2, int(1.6 * e)))
    elif a.tipo == "orco":
        for sx in (-3, 3):
            pygame.draw.polygon(surf, (240, 240, 230), [(hx + sx * e, hy + 4 * e), (hx + (sx + 2) * e, hy + 4 * e),
                                                        (hx + sx * e + e, hy + 9 * e)])
        pygame.draw.line(surf, (30, 60, 20), (hx - 6 * e, hy - 3 * e), (hx - 1, hy - 1 * e), 2)
        pygame.draw.line(surf, (30, 60, 20), (hx + 6 * e, hy - 3 * e), (hx + 1, hy - 1 * e), 2)
    if a.tipo in ("guardia", "orco", "broot") and a.estado in ("pelea", "idle"):
        _arma(surf, x + 8 * mira * e, y + bob, a.tipo, angulo, e)
    if a.estado == "pelea" and golpe > 0.92 and a.contra in actores:        # chispa del golpe
        o = actores[a.contra]
        sx, sy = (a.x + o.x) / 2, (a.y + o.y) / 2 + dy - 10
        for k in range(6):
            ang = k * math.pi / 3
            pygame.draw.line(surf, (255, 230, 120), (sx, sy), (sx + math.cos(ang) * 11, sy + math.sin(ang) * 11), 2)


def dibujar_globo(surf, a, mensaje, dy=0):
    """El globo de dialogo sobre la cabeza de un actor."""
    f = fuente(20)
    ancho = 250
    palabras, lineas, actual = traducir(mensaje).split(" "), [], ""
    for w in palabras:
        prueba = (actual + " " + w).strip()
        if f.size(prueba)[0] <= ancho or not actual:
            actual = prueba
        else:
            lineas.append(actual)
            actual = w
    lineas.append(actual)
    w = max(f.size(l)[0] for l in lineas) + 20
    h = len(lineas) * 22 + 14
    x = min(max(a.x - w / 2, 8), surf.get_width() - w - 8)
    y = max(50, a.y + dy - 62 - h)
    r = pygame.Rect(int(x), int(y), w, h)
    pygame.draw.rect(surf, (248, 246, 238), r, border_radius=10)
    pygame.draw.rect(surf, (60, 56, 70), r, 2, border_radius=10)
    pygame.draw.polygon(surf, (248, 246, 238), [(a.x - 7, r.bottom - 1), (a.x + 7, r.bottom - 1), (a.x, r.bottom + 12)])
    pygame.draw.lines(surf, (60, 56, 70), False, [(a.x - 7, r.bottom), (a.x, r.bottom + 12), (a.x + 7, r.bottom)], 2)
    for i, ln in enumerate(lineas):
        surf.blit(f.render(ln, True, (30, 28, 40)), (r.x + 10, r.y + 8 + i * 22))
