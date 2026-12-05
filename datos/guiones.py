"""Las escenas guionadas del juego, como DATOS (ver logica/guion.py para los pasos).

ARTONIA_ATAQUE es la "Second Cutscene" del Lore: Zalzur entra a la ciudad en ruinas (por el camino del oeste), ve a un
grupo de orcos atacando a los guardias y aldeanos, y corre a ayudar. Termina pidiendo que la
historia avance, y empieza la primera batalla (en el mapa, tocando al orco).
"""

# Actores: tipo = zalzur / guardia / orco / aldeano. Coordenadas de la zona (960 x 570).
ARTONIA_ACTORES = [
    dict(id="z", tipo="zalzur", x=50, y=285),          # entra por la puerta del oeste (el camino de la torre)
    dict(id="g1", tipo="guardia", x=590, y=215, estado="pelea", contra="o2"),
    dict(id="o2", tipo="orco", x=650, y=215, estado="pelea", contra="g1"),
    dict(id="g2", tipo="guardia", x=590, y=355, estado="pelea", contra="o3"),
    dict(id="o3", tipo="orco", x=650, y=355, estado="pelea", contra="g2"),
    dict(id="g3", tipo="guardia", x=350, y=300, estado="cae"),
    dict(id="o1", tipo="orco", x=790, y=270, estado="pelea", contra="v1"),
    dict(id="v1", tipo="aldeano", x=850, y=290),
    dict(id="v2", tipo="aldeano", x=260, y=350),
]

ARTONIA_ATAQUE = dict(
    zona="Artonia",
    actores=ARTONIA_ACTORES,
    pasos=[
        ("paralelo", [
            ("mover", "z", 330, 285, 5.5),
            ("narrar", "Zalzur enters the ruined city of Artonia. Buildings burn, the streets are "
                       "filled with debris, and the survivors desperately try to help the wounded.", 5.5)]),
        ("sacudir", 0.6),
        ("narrar", "In the distance, a group of Orc warriors is attacking a small group of city "
                   "guards and villagers.", 4.0),
        ("decir", "g1", "Hold the line! Do not let them reach the villagers!", 2.6),
        ("decir", "o2", "For Broot! Crush them all!", 2.0),
        ("decir", "v2", "Help! Somebody, please help us!", 2.2),
        ("decir", "z", "They are still fighting... I have to help them!", 2.6),
        ("mover", "z", 330, 365, 0.5),                  # baja a la calle de abajo (el pozo esta en el medio)
        ("paralelo", [
            ("mover", "z", 500, 365, 1.4),
            ("estado", "o1", "idle"),
            ("estado", "v1", "huye"),
            ("mover", "v1", 980, 290, 1.4)]),
        ("desaparecer", "v1"),
        ("decir", "o1", "A wizard? Kill him!", 1.6),
        ("accion", "avanzar_historia"),
    ])

# Lo que se ve en la zona alrededor del combate, ya terminada la escena (sin el orco que pelea
# contigo: ese es el enemigo del mapa) y despues de ganar.
ARTONIA_AMBIENTE = {
    "ataque": [a for a in ARTONIA_ACTORES if a["id"] not in ("z", "o1", "v1")],
    "despues": [
        dict(id="g1", tipo="guardia", x=590, y=215), dict(id="g2", tipo="guardia", x=560, y=355),
        dict(id="g3", tipo="guardia", x=350, y=300),
        dict(id="v2", tipo="aldeano", x=260, y=350), dict(id="v3", tipo="aldeano", x=700, y=290),
        dict(id="v4", tipo="aldeano", x=430, y=205),
    ],
}

GUIONES = {"artonia_ataque": ARTONIA_ATAQUE}
AMBIENTES = {"Artonia": ARTONIA_AMBIENTE}
