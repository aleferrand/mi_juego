"""Los mapas caminables: cada zona y cada tramo de camino es un LABERINTO.

Una pantalla es una grilla de 12 x 7 celdas de 80 px. Un laberinto (DFS con pila
explicita, ver logica/laberinto.py) decide donde hay pasajes y donde paredes; despues se
"trenza" un poco para que haya vueltas y mas de un camino. Los edificios y el rio son
celdas macizas que quedan fuera del laberinto.

Todo sale de una semilla fija por lugar (o por tramo): el mismo mapa siempre. Son datos
puros (tuplas y un Grafo), sin pygame: la pantalla de exploracion los dibuja.
"""
import random

from logica.grafo import Grafo
from logica.laberinto import generar, muros_de, callejones

ANCHO, ALTO = 960, 570
C, T, COLS, FILAS, OY = 80, 22, 12, 7, 5      # celda, grosor de pared, grilla, desfase vertical


def centro(celda):
    return (celda[0] * C + C // 2, OY + celda[1] * C + C // 2)


def rect_celda(celda):
    return (celda[0] * C, OY + celda[1] * C, C, C)


SUELO = {"Torre de Marfil": (62, 90, 74), "Bosque Umbrio": (38, 74, 48),
         "Bosque Profundo": (28, 58, 40), "Artonia": (112, 98, 80),
         "Pantano de Sael": (44, 70, 70), "Puerto Salobre": (84, 100, 120),
         "Santuario Olvidado": (70, 76, 92), "Paso del Cuervo": (96, 96, 104),
         "Puente Roto": (60, 84, 60), "Fortaleza Orca": (92, 56, 54),
         "Cueva de Broot": (34, 30, 42), "Guarida Oculta": (36, 30, 44)}
# (estilo de las paredes, cuanto se trenza): las ciudades son calles abiertas, los bosques son
# densos y la cueva de Broot es amplia porque el jefe es enorme.
ESTILO = {"Torre de Marfil": ("seto", 0.55), "Bosque Umbrio": ("arbol", 0.20),
          "Bosque Profundo": ("arbol", 0.10), "Artonia": ("piedra", 0.85),
          "Pantano de Sael": ("agua", 0.30), "Puerto Salobre": ("piedra", 0.80),
          "Santuario Olvidado": ("piedra", 0.35), "Paso del Cuervo": ("roca", 0.25),
          "Puente Roto": ("seto", 0.45), "Fortaleza Orca": ("piedra", 0.45),
          "Cueva de Broot": ("roca", 0.85), "Guarida Oculta": ("roca", 0.80)}
# Construcciones: (tipo, columna, fila, celdas de ancho, celdas de alto, color)
EDIFICIOS = {
    "Torre de Marfil": [("torre", 5, 0, 2, 2, (226, 220, 200))],
    "Artonia": [("casa", 1, 0, 2, 2, (120, 84, 70)), ("casa", 9, 0, 2, 2, (120, 84, 70)),
                ("tienda", 2, 4, 2, 2, (150, 110, 60))],
    "Puerto Salobre": [("casa", 1, 0, 2, 2, (96, 80, 70)), ("taberna", 8, 4, 2, 2, (110, 70, 60))],
    "Fortaleza Orca": [("muralla", 1, 1, 4, 1, (72, 44, 44)), ("muralla", 7, 1, 4, 1, (72, 44, 44))],
    "Santuario Olvidado": [("ruina", 5, 0, 2, 1, (120, 126, 140))],
    "Puente Roto": [("rio", 0, 3, 5, 1, (50, 92, 152)), ("rio", 6, 3, 6, 1, (50, 92, 152)),
                    ("puente_h", 5, 3, 1, 1, (130, 94, 56))],
    "Guarida Oculta": [("trono", 5, 0, 2, 1, (92, 42, 42))],
}
MARCADOR = {"Torre de Marfil": (5, 2), "Artonia": (5, 3), "Puente Roto": (5, 1),
            "Fortaleza Orca": (5, 3), "Cueva de Broot": (5, 3), "Santuario Olvidado": (5, 2),
            "Guarida Oculta": (5, 2)}
N_COFRES = {"Torre de Marfil": 1, "Bosque Umbrio": 2, "Bosque Profundo": 3, "Artonia": 2,
            "Pantano de Sael": 2, "Puerto Salobre": 2, "Santuario Olvidado": 2,
            "Paso del Cuervo": 2, "Puente Roto": 1, "Fortaleza Orca": 1, "Cueva de Broot": 1}
BOTIN = ("Pocion", "Pocion", "Pocion grande")


def _lado(dx, dy):
    if abs(dx * ANCHO) >= abs(dy * ALTO):
        return "E" if dx > 0 else "O"
    return "S" if dy > 0 else "N"


def _puerta(lado, cel):
    """(rectangulo de la salida, punto de entrada) para una celda del borde."""
    x, y, w, h = rect_celda(cel)
    cx, cy = centro(cel)
    # el punto de entrada queda en el medio de la celda del borde, lejos de las paredes
    if lado == "E":
        return (ANCHO - 30, y + 12, 30, h - 24), (ANCHO - 50, cy)
    if lado == "O":
        return (0, y + 12, 30, h - 24), (50, cy)
    if lado == "N":
        return (x + 12, 0, w - 24, 30), (cx, 55)
    return (x + 12, ALTO - 30, w - 24, 30), (cx, ALTO - 55)


def _borde_libre(lado, indice, bloqueadas, usadas):
    """La celda del borde de ese lado mas cercana a `indice` que este libre."""
    n = FILAS if lado in "EO" else COLS
    for d in range(n):
        for idx in (indice + d, indice - d):
            if 0 <= idx < n:
                cel = {"E": (COLS - 1, idx), "O": (0, idx), "N": (idx, 0), "S": (idx, FILAS - 1)}[lado]
                if cel not in bloqueadas and cel not in usadas:
                    return cel
    raise ValueError("no hay lugar para la salida")


def _calcular_salidas(nombre, vecinos, posiciones, bloqueadas):
    """Salidas: del lado donde queda el vecino en el mapa, en una celda libre del borde."""
    px, py = posiciones[nombre]
    por_lado = {"N": [], "S": [], "E": [], "O": []}
    for v, dias in vecinos:
        vx, vy = posiciones[v]
        por_lado[_lado(vx - px, vy - py)].append((v, dias, vx, vy))
    salidas, usadas = [], set()
    for lado, lista in por_lado.items():
        lista.sort(key=lambda t: t[3] if lado in "EO" else t[2])
        n = FILAS if lado in "EO" else COLS
        for i, (v, dias, _, _) in enumerate(lista):
            cel = _borde_libre(lado, round((i + 1) / (len(lista) + 1) * (n - 1)), bloqueadas, usadas)
            usadas.add(cel)
            rect, ent = _puerta(lado, cel)
            salidas.append(dict(destino=v, dias=dias, rect=rect, lado=lado, entrada=ent, celda=cel))
    return salidas


def generar_zona(nombre, tipo, vecinos, posiciones):
    """vecinos: [(nombre, dias)]. Devuelve el dict de la zona."""
    if nombre in ALDEAS:
        return generar_aldea(nombre, tipo, vecinos, posiciones)
    estilo, trenzado = ESTILO.get(nombre, ("seto", 0.5))
    bloqueadas, decoracion, macizos = set(), [], []
    for tipo_e, c0, f0, cw, fh, color in EDIFICIOS.get(nombre, []):
        x, y, w, h = c0 * C, OY + f0 * C, cw * C, fh * C
        decoracion.append((tipo_e, x, y, w, h, color))
        if tipo_e != "puente_h":
            macizos.append((x, y, w, h))
            bloqueadas |= {(c, f) for c in range(c0, c0 + cw) for f in range(f0, f0 + fh)}
    salidas = _calcular_salidas(nombre, vecinos, posiciones, bloqueadas)
    marcador = MARCADOR.get(nombre, (5, 3))
    for intento in range(80):                      # se reintenta si algo queda aislado
        rng = random.Random(f"{nombre}:{intento}")
        g = generar(COLS, FILAS, rng, bloqueadas, trenzado)
        alcanzables = set(g.bfs(marcador))
        if all(s["celda"] in alcanzables for s in salidas):
            break
    else:
        raise ValueError(f"No se pudo armar la zona {nombre}")
    vecinas = sorted(e.destino for e in g.vecinos(marcador))
    spawn_cel = vecinas[0] if vecinas else marcador
    reservadas = {marcador, spawn_cel} | {s["celda"] for s in salidas}
    cofres = []
    rng = random.Random(f"{nombre}:cofres")
    candidatas = [c for c in callejones(g) if c in alcanzables and c not in reservadas]
    for cel in rng.sample(candidatas, min(N_COFRES.get(nombre, 1), len(candidatas))):
        cx, cy = centro(cel)
        cofres.append((f"{nombre}:{cel[0]},{cel[1]}", cx, cy, rng.choice(BOTIN)))
    muros = muros_de(COLS, FILAS, g, C, T, OY)
    return dict(nombre=nombre, tipo=tipo, suelo=SUELO.get(nombre, (60, 80, 60)),
                paredes=muros + macizos, muros=muros, estilo=estilo, decoracion=decoracion,
                salidas=salidas, marcador=centro(marcador), spawn=centro(spawn_cel),
                celda_marcador=marcador, laberinto=g,
                centros={n: centro(n) for n in g.nodos()}, cofres=cofres)


# ------------------------------------------------------------------ ALDEAS
# Un pueblo NO es un laberinto: tiene calles, una plaza, casas alineadas y callejones. El mapa se
# arma a mano sobre la misma grilla: lo que no es edificio ni obstaculo es calle (todas las celdas
# libres vecinas estan conectadas), y los enemigos y la gente se mueven por esas calles.
PIEDRA = (112, 112, 120)
ALDEAS = {
    "Artonia": dict(
        edificios=[("casa", 0, 0, 2, 2, (120, 84, 70)), ("casa", 3, 0, 2, 2, (132, 92, 74)),
                   ("casa", 7, 0, 2, 2, (120, 84, 70)), ("casa", 10, 0, 2, 2, (132, 92, 74)),
                   ("tienda", 1, 5, 2, 2, (150, 110, 60)), ("casa", 3, 5, 2, 2, (120, 84, 70)),
                   ("taberna", 7, 5, 2, 2, (126, 80, 62)), ("casa", 10, 5, 2, 2, (132, 92, 74))],
        props=[("pozo", 5, 3), ("puesto", 1, 2), ("puesto", 10, 4)],
        plaza=(4, 2, 4, 3),                        # columna, fila, ancho, alto de la plaza
        marcador=(6, 3), cofres=[(2, 0), (9, 1)], suelo=(104, 112, 78)),
    "Puerto Salobre": dict(
        edificios=[("casa", 1, 0, 2, 2, (96, 80, 70)), ("casa", 4, 0, 2, 2, (110, 88, 72)),
                   ("taberna", 8, 0, 3, 2, (110, 70, 60)), ("casa", 0, 3, 2, 1, (96, 80, 70))],
        props=[("barril", 3, 3), ("barril", 3, 4), ("puesto", 8, 3)],
        mar=[(c, f) for f in (5, 6) for c in range(12) if c not in (5, 6)],
        muelle=[(5, 5), (6, 5), (5, 6), (6, 6)],
        plaza=(4, 2, 4, 2), marcador=(5, 3), cofres=[(3, 0)], suelo=(100, 106, 96)),
}


def generar_aldea(nombre, tipo, vecinos, posiciones):
    cfg = ALDEAS[nombre]
    bloqueadas, decoracion, macizos = set(), [], []

    def celdas(c0, f0, cw, fh):
        return {(c, f) for c in range(c0, c0 + cw) for f in range(f0, f0 + fh)}
    for tipo_e, c0, f0, cw, fh, color in cfg["edificios"]:
        decoracion.append((tipo_e, c0 * C, OY + f0 * C, cw * C, fh * C, color))
        bloqueadas |= celdas(c0, f0, cw, fh)
    for tipo_p, c, f in cfg["props"]:
        decoracion.append((tipo_p, c * C, OY + f * C, C, C, None))
        bloqueadas.add((c, f))
    for c, f in cfg.get("mar", []):
        decoracion.append(("rio", c * C, OY + f * C, C, C, (50, 92, 152)))
        bloqueadas.add((c, f))
    for c, f in cfg.get("muelle", []):
        decoracion.append(("muelle", c * C, OY + f * C, C, C, (130, 94, 56)))
    macizos = [rect_celda(c) for c in sorted(bloqueadas)]
    # las calles: un adoquinado bajo todas las celdas libres (la plaza, mas claro)
    pc, pf, pw, ph = cfg["plaza"]
    calles = []
    solo_edificios = set()
    for tipo_e, c0, f0, cw, fh, color in cfg["edificios"]:
        solo_edificios |= celdas(c0, f0, cw, fh)
    solo_edificios |= set(cfg.get("mar", []))
    for c in range(COLS):
        for f in range(FILAS):
            if (c, f) not in solo_edificios:             # el pozo y los puestos van sobre el adoquin
                en_plaza = pc <= c < pc + pw and pf <= f < pf + ph
                calles.append(("adoquin", c * C, OY + f * C, C, C, (150, 144, 132) if en_plaza else PIEDRA))
    salidas = _calcular_salidas(nombre, vecinos, posiciones, bloqueadas)
    # el grafo de calles: todas las celdas libres vecinas estan conectadas (no hay paredes)
    g = Grafo(dirigido=False)
    libres = [(c, f) for c in range(COLS) for f in range(FILAS) if (c, f) not in bloqueadas]
    for cel in libres:
        g.agregar_nodo(cel)
    for c, f in libres:
        for dc, df in ((1, 0), (0, 1)):
            if (c + dc, f + df) in g.ady:
                g.agregar_arista((c, f), (c + dc, f + df))
    marcador = cfg["marcador"]
    alcanzables = set(g.bfs(marcador))
    if not all(s["celda"] in alcanzables for s in salidas):
        raise ValueError(f"La aldea {nombre} tiene salidas aisladas")
    vecinas = sorted(e.destino for e in g.vecinos(marcador))
    spawn = vecinas[0] if vecinas else marcador
    cofres = [(f"{nombre}:{c},{f}", *centro((c, f)), BOTIN[(c + f) % len(BOTIN)]) for c, f in cfg["cofres"]]
    return dict(nombre=nombre, tipo=tipo, suelo=cfg["suelo"], paredes=macizos, muros=[], estilo="aldea",
                decoracion=calles + decoracion, salidas=salidas, marcador=centro(marcador),
                spawn=centro(spawn), celda_marcador=marcador, laberinto=g,
                centros={n: centro(n) for n in g.nodos()}, cofres=cofres, aldea=True)


def generar_todas(lugares, caminos, posiciones):
    vecinos = {n: [] for n, _, _ in lugares}
    for a, b, dias, *_ in caminos:
        vecinos[a].append((b, dias))
        vecinos[b].append((a, dias))
    return {n: generar_zona(n, t, vecinos[n], posiciones) for n, t, _ in lugares}


# ------------------------------------------------------------------ TRAMOS
# Cada tramo de un camino es una pantalla propia (como una zona): se entra por una puerta a la
# izquierda y se sale por otra a la derecha, pero el recorrido SERPENTEA: hay que buscar el camino.
# evento: (estilo de paredes, trenzado, suelo, cofres)
TRAMO = {
    "llanura":   ("seto", 0.80, (88, 128, 72), 1),
    "bosque":    ("arbol", 0.15, (32, 68, 44), 2),
    "pantano":   ("agua", 0.30, (44, 72, 70), 1),
    "colina":    ("roca", 0.30, (106, 102, 94), 2),
    "cueva":     ("roca", 0.30, (30, 28, 40), 2),
    "puente":    ("seto", 0.50, (70, 104, 74), 1),
    "mercader":  ("seto", 0.60, (98, 124, 72), 1),
    "guardian":  ("piedra", 0.0, (78, 84, 104), 1),      # sin trenzar: el guardian no se rodea
    "derrumbe":  ("roca", 0.0, (104, 98, 90), 1),        # idem el derrumbe
    "emboscada": ("arbol", 0.50, (52, 84, 54), 1),
}


def generar_tramo(evento, semilla):
    """El mapa de un tramo: laberinto, puertas, bloqueo (guardian / derrumbe), personaje fijo
    (mercader) y cofres en los callejones. Siempre igual para la misma semilla."""
    estilo, trenzado, suelo, n_cofres = TRAMO.get(evento, TRAMO["llanura"])
    rng = random.Random(f"{semilla}{evento}")
    fila_in = rng.randint(1, FILAS - 2)
    fila_out = rng.choice([f for f in range(1, FILAS - 1) if abs(f - fila_in) >= 2] or [fila_in])
    bloqueadas, decoracion, macizos = set(), [], []
    if evento == "puente":                           # un rio vertical, se cruza por un solo puente
        fila_p = rng.randint(1, FILAS - 2)
        for f in range(FILAS):
            for c in (5, 6):
                if f != fila_p:
                    bloqueadas.add((c, f))
                    decoracion.append(("rio", c * C, OY + f * C, C, C, (50, 92, 152)))
                    macizos.append(rect_celda((c, f)))
        decoracion.append(("puente_h", 5 * C, OY + fila_p * C, 2 * C, C, (130, 94, 56)))
    entrada, salida = (0, fila_in), (COLS - 1, fila_out)
    g = generar(COLS, FILAS, rng, bloqueadas, trenzado)
    ruta = g.dijkstra(entrada, salida)[1]            # el camino principal (Dijkstra propio)
    bloqueo = npc = None
    ocupadas = {entrada, salida}
    if evento in ("guardian", "derrumbe"):           # una celda en mitad del unico camino
        cel = ruta[len(ruta) // 2]
        bloqueo, npc = rect_celda(cel), centro(cel)
        ocupadas.add(cel)
    elif evento == "mercader":                       # en un callejon, a un lado del camino
        lejos = [c for c in callejones(g) if c not in ruta] or [ruta[len(ruta) // 2]]
        cel = rng.choice(lejos)
        npc = centro(cel)
        ocupadas.add(cel)
    if evento == "pantano":
        for cel in rng.sample(sorted(g.nodos()), 7):
            cx, cy = centro(cel)
            decoracion.append(("charco", cx + rng.randint(-14, 14), cy + rng.randint(-14, 14), 30, 14, None))
    candidatas = [c for c in callejones(g) if c not in ruta and c not in ocupadas]
    cofres = []
    for cel in rng.sample(candidatas, min(n_cofres, len(candidatas))):
        cx, cy = centro(cel)
        cofres.append((f"{semilla}{evento}:{cel[0]},{cel[1]}", cx, cy, rng.choice(BOTIN)))
    muros = muros_de(COLS, FILAS, g, C, T, OY)
    puerta_izq, entrada_izq = _puerta("O", entrada)
    puerta_der, entrada_der = _puerta("E", salida)
    return dict(evento=evento, suelo=suelo, estilo=estilo, decoracion=decoracion,
                paredes=muros + macizos, muros=muros, bloqueo=bloqueo, npc=npc,
                puerta_izq=puerta_izq, puerta_der=puerta_der,
                entrada_izq=entrada_izq, entrada_der=entrada_der,
                laberinto=g, centros={n: centro(n) for n in g.nodos()}, ruta=ruta, cofres=cofres)
