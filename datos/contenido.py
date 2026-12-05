"""El contenido del juego como DATOS (no como codigo).

Hoy vive en este archivo; en el hito de la base de datos, el script
cargar_datos.py lo escribe en SQLite y el juego lo lee de ahi. La forma es
la misma: agregar un lugar o un evento es agregar datos, no reescribir logica.

Lo que viene del Lore de Zalzur esta marcado con [LORE]; el resto es
estructura propia de relleno [PROPIO]: reescribanlo a gusto.
"""

# ============================================================== LUGARES (3.2)
# El mundo tiene UN solo camino, de punta a punta:
#   Torre de Marfil - [bosque laberinto - llanura] - Artonia (en llamas) - [colinas - cuevas] - Guarida Oculta
# Los lugares son zonas; lo que hay entre ellos son los TRAMOS del camino (lista doblemente enlazada).
LUGARES = [
    # (nombre, tipo, reto)
    ("Torre de Marfil", "especial", None),                     # [LORE] el hogar de Zalzur
    ("Artonia", "ciudad", "Ataque orco"),                      # [LORE] la ciudad en llamas
    ("Guarida Oculta", "especial", "Jefe final"),              # [LORE] el nivel final
]

# ============================================================== CAMINOS (3.2, 3.3)
CAMINOS = [
    # (a, b, dias, requisito, bloqueado, tramos[evento, ...])
    ("Torre de Marfil", "Artonia", 3, "your decision at the tower", True,
        ["bosque", "llanura"]),            # se abre al decidir salir de la torre (escena llegada_artonia)
    ("Artonia", "Guarida Oculta", 4, "Artonia to be saved", True,
        ["colina", "cueva"]),              # se abre al ganar la batalla de Artonia (escena despues)
]

# Los enemigos que merodean por cada tipo de tramo (patrullan por los nodos del laberinto y
# el combate empieza al tocarlos). n = cuantos, escala = que tan fuertes son (el heroe va solo).
MERODEADORES = {
    "bosque":  dict(enemigos=["Slime", "Skeleton"], n=2, escala=0.35),     # [LORE] slimes y esqueletos
    "llanura": dict(enemigos=["Bog wolf"], n=1, escala=0.40),
    "colina":  dict(enemigos=["Skeleton", "Orc warrior"], n=2, escala=0.45),
    "cueva":   dict(enemigos=["Orc assassin", "Skeleton"], n=2, escala=0.50),
}

# ============================================================== OBJETOS Y CARTAS (3.5)
# (nombre, tipo, rareza, clave, curacion)
OBJETOS = [
    ("Pocion", "pocion", "comun", False, 30),
    ("Pocion grande", "pocion", "rara", False, 60),
    ("Cristal de vision", "objeto_magico", "rara", False, 0),   # [PROPIO] lo da la escena 'vision'
    ("Mapa del explorador", "objeto_magico", "comun", False, 0),
    ("Llave del Paso", "llave", "epica", True, 0),               # abre Paso del Cuervo - Fortaleza
    ("Pico del Puerto", "llave", "epica", True, 0),              # abre Puerto - Fortaleza
]
# Magias y trampas: ver logica/cartas.py (6 magias, 4 trampas)

# ============================================================== PERSONAJES (3.4)
# (nombre, clase, elemento, rol)
ALIADOS = [
    ("Zalzur", "mago",     "fuego",  "protagonista [LORE]"),
    ("Pip",    "escudero", "tierra", "aldeano que lleva la bolsa [PROPIO]"),
    ("Dorn",   "tanque",   "tierra", "el guardia de Artonia [LORE]"),
    ("Lira",   "arquero",  "aire",   "arquera del pantano, se recluta conversando [PROPIO]"),
    ("Brakk",  "lancero",  "agua",   "enano de la montana, se recluta conversando [PROPIO]"),
    ("Nyx",    "asesino",  "fuego",  "contrabandista del puerto, se recluta conversando [PROPIO]"),
]

# [LORE pide 10 tipos de enemigo]
ENEMIGOS = [
    ("Slime",         "tanque",   "agua"),
    ("Skeleton",     "lancero",  "tierra"),
    ("Orc warrior", "caballero","tierra"),
    ("Orc archer",  "arquero",  "aire"),
    ("Orc shaman",   "mago",     "fuego"),
    ("Orc assassin",   "asesino",  "aire"),
    ("Orc squire", "escudero", "tierra"),
    ("Bog wolf", "asesino", "agua"),
    ("Troll",         "tanque",   "tierra"),
    ("Arpia",         "arquero",  "aire"),
]
JEFE = dict(nombre="Broot", clase="tanque", elemento="tierra",
            pv=600, atq=45, defensa=18, vel=8)   # referencia de la consigna [LORE: Broot]

# (de, hacia, afinidad, tipo) -- 16 relaciones, 3 pares con ida y vuelta distintas
RELACIONES = [
    ("Zalzur", "Pip", 40, "proteccion"), ("Pip", "Zalzur", 70, "lealtad"),   # asimetrico
    ("Zalzur", "Dorn", 30, "respeto"),   ("Dorn", "Zalzur", 55, "lealtad"),  # asimetrico
    ("Zalzur", "Lira", 20, "curiosidad"),("Lira", "Zalzur", -10, "recelo"),  # asimetrico
    ("Zalzur", "Brakk", 10, "respeto"),  ("Brakk", "Zalzur", 10, "respeto"),
    ("Zalzur", "Nyx", 0, "desconfianza"),("Nyx", "Zalzur", 5, "interes"),
    ("Pip", "Dorn", 60, "admiracion"),   ("Dorn", "Pip", 50, "proteccion"),
    ("Lira", "Brakk", -50, "rivalidad"), ("Brakk", "Lira", -20, "rivalidad"),
    ("Nyx", "Lira", 20, "amistad"),      ("Lira", "Nyx", 45, "amistad"),
]

# ============================================================== LA HISTORIA (3.1)
# Efectos: reclutar, dar_item, abrir_camino, agregar_tramo, afinidad,
#          combate / conversacion / guion (los resuelve una pantalla).
ESCENAS = [
    # ---- [LORE] la apertura, en la torre
    dict(id="torre_inicio", lugar="Torre de Marfil",
         texto="Zalzur reads an ancient tome in his Ivory Tower when loud explosions echo "
               "from far away. On the horizon, Artonia burns. He grabs his staff and a few potions.",
         efectos=[dict(tipo="dar_item", nombre="Pocion"), dict(tipo="dar_item", nombre="Pocion")],
         opciones=[("Grab the staff and supplies and set out at once", "llegada_artonia"),
                   ("Scry the city with a spell first", "vision")]),
    dict(id="vision", lugar="Torre de Marfil",
         texto="The scrying pool shows a siege army already pulling back from the city. "
               "The vision leaves a small crystal behind.",
         efectos=[dict(tipo="dar_item", nombre="Cristal de vision")],
         opciones=[("Hurry to Artonia", "llegada_artonia")]),
    # ---- [LORE] Artonia en llamas: la Second Cutscene y la primera batalla
    dict(id="llegada_artonia", lugar="Artonia",
         texto="Zalzur arrives too late. The attacking army has retreated, leaving only a few "
               "enemies behind in the ruined city. Orc warriors are attacking the guards and villagers.",
         efectos=[dict(tipo="abrir_camino", a="Torre de Marfil", b="Artonia"),
                  dict(tipo="guion", id="artonia_ataque")],      # al llegar a la ciudad, empieza sola
         opciones=[("Rush in to help", "batalla_orcos")]),
    dict(id="batalla_orcos", lugar="Artonia",
         texto="Zalzur fights the remaining Orcs beside the surviving guards and villagers.",
         efectos=[dict(tipo="combate", id="orcos_artonia")],
         opciones=[("Catch your breath", "despues")]),
    dict(id="despues", lugar="Artonia",
         texto="The fires die down. The survivors thank Zalzur and explain: the Orc warlord Broot has "
               "broken the peace treaty and razes settlement after settlement. A villager, Pip, offers "
               "to carry Zalzur's supplies.",
         efectos=[dict(tipo="reclutar", nombre="Pip"),
                  dict(tipo="abrir_camino", a="Artonia", b="Guarida Oculta")],
         opciones=[("I will end his reign of terror", "oferta_guardia"),
                   ("Tell me more about Broot first", "oferta_guardia")]),
    dict(id="oferta_guardia", lugar="Artonia",
         texto="Impressed by Zalzur's courage, the guard Dorn offers to join the journey.",
         opciones=[("Accept Dorn's offer", "acepta_guardia"),
                   ("Decline politely", "rechaza_guardia")]),
    dict(id="acepta_guardia", lugar="Artonia",
         texto="Dorn salutes. 'My shield is yours, wizard.'",
         efectos=[dict(tipo="reclutar", nombre="Dorn"),
                  dict(tipo="afinidad", a="Dorn", b="Zalzur", delta=15)],
         opciones=[("Look at the road ahead", "hub_artonia")]),
    dict(id="rechaza_guardia", lugar="Artonia",
         texto="Dorn nods. 'Then watch the roads, wizard. Deserters are loose out there.'",
         opciones=[("Look at the road ahead", "hub_artonia")]),
    # ---- [LORE] el hub: el mundo se abre (hacia las colinas)
    dict(id="hub_artonia", lugar="Artonia",
         texto="Artonia is the first hub. A small shop stands open, and an old road now climbs into the "
               "hills, toward where Broot is said to hide.",
         opciones=[("Ask the tavern keeper about Broot", "rumor_taberna"),
                   ("Ask the blacksmith about the hills", "rumor_herrero"),
                   ("Set out for the hills at once", "llegada_guarida")]),
    dict(id="rumor_taberna", lugar="Artonia",
         texto="'He hides in a lair under the hills,' whispers the keeper. 'Past the caves, where no map goes.'",
         opciones=[("Thank her and set out", "llegada_guarida")]),
    dict(id="rumor_herrero", lugar="Artonia",
         texto="'The hills are crawling with his scouts,' grunts the blacksmith. 'Keep your staff close.'",
         opciones=[("Thank him and set out", "llegada_guarida")]),
    # ---- el final: la guarida oculta de Broot
    dict(id="llegada_guarida", lugar="Guarida Oculta",
         texto="Through the hills and the caves, Zalzur finds Broot's hidden lair. The warlord sits upon "
               "his throne. 'A wizard! Join me, and we will rule these lands together. Refuse, and you die.'",
         opciones=[("Refuse and draw your staff", "cueva_broot"),
                   ("Kneel and accept his offer", "pacto")]),
    dict(id="cueva_broot", lugar="Guarida Oculta",
         texto="Broot throws off his cloak and roars. The final battle begins.",
         efectos=[dict(tipo="combate", id="jefe_broot")],
         opciones=[("Spare the surrendering Orcs", "final_paz"),
                   ("Show no mercy", "final_venganza")]),
    dict(id="pacto", lugar="Guarida Oculta",
         texto="Zalzur kneels. Broot laughs and offers him command of the western army.",
         opciones=[("Serve Broot loyally", "final_sirviente"),
                   ("Seize the army when his back is turned", "final_usurpador")]),
    dict(id="final_paz", lugar="Guarida Oculta",
         texto="ENDING - A Fragile Peace. Broot falls, the Orcs lay down their arms, and a new "
               "treaty is signed in the rebuilt Artonia."),
    dict(id="final_venganza", lugar="Guarida Oculta",
         texto="ENDING - The Cost of Victory. Broot is dead, but the war leaves only ashes "
               "and a wizard nobody dares to trust."),
    dict(id="final_sirviente", lugar="Guarida Oculta",
         texto="ENDING - The Warlord's Wizard. Zalzur's magic helps Broot conquer the lands."),
    dict(id="final_usurpador", lugar="Guarida Oculta",
         texto="ENDING - The New Warlord. Zalzur takes the army, and the throne, for himself."),
]
INICIO = "torre_inicio"


# ============================================================== CONVERSACIONES (3.1)
def N(hablante, texto, *respuestas):
    """Nodo con respuestas: (texto, delta_afinidad, hijo)."""
    return dict(hablante=hablante, texto=texto, final=None,
                respuestas=[dict(texto=t, delta=d, hijo=h) for t, d, h in respuestas])


def H(hablante, texto, final):
    """Hoja: termina la charla con un desenlace (reclutar, irse, pasar, combate)."""
    return dict(hablante=hablante, texto=texto, respuestas=[], final=final)


# Cada conversacion: npc, afinidad inicial del npc hacia Zalzur, arbol.
CONVERSACIONES = {
    "arquera": dict(npc="Lira", inicial=20, arbol=
        N("Lira", "Halt, wizard. Few people walk this swamp by choice.",
          ("I'm heading to stop Broot. Care to join me?", +15,
           N("Lira", "Broot burned my village. Why would I trust a wizard?",
             ("Artonia burned too. I saw it myself.", +20,
              N("Lira", "Then prove it. Bog wolves hunt these reeds.",
                ("You take the left, I take the right.", +25,
                 H("Lira", "Ha! I'm in. Lead the way.", "reclutar")),
                ("Wolves are your problem.", -20,
                 H("Lira", "Then we're done here.", "pasar")))),
             ("Watch me fight and judge for yourself.", +10,
              H("Lira", "Hm. Fair enough. Not today.", "irse")))),
          ("Mind your own business, archer.", -30,
           N("Lira", "Then walk on before I loose an arrow.",
             ("Fine. I'm leaving.", 0, H("Lira", "Smart.", "pasar")),
             ("Try it.", -40, H("Lira", "Your funeral!", "combate")))))),

    "lancero": dict(npc="Brakk", inicial=10, arbol=
        N("Brakk", "A wizard on my mountain? Speak quickly.",
          ("I need warriors to face Broot.", +20,
           N("Brakk", "Broot's orcs took my forge. What can a spellcaster do?",
             ("I can burn his army to cinders.", +15,
              N("Brakk", "Talk is cheap. Help me clear this rockslide.",
                ("Together, then. Spear and spell.", +30,
                 H("Brakk", "Now that's a plan. I'm with you.", "reclutar")),
                ("Clear it yourself.", -20,
                 H("Brakk", "Hmph. Pass if you can.", "pasar")))),
             ("I can pay you well.", -15,
              H("Brakk", "Gold? I'm no mercenary.", "irse")))),
          ("Out of my way, old man.", -25,
           N("Brakk", "Hah! Bold words for a stick-waver.",
             ("Apologies. I spoke in haste.", +10, H("Brakk", "Hmph. Go on, then.", "pasar")),
             ("Let's settle it, then.", -35, H("Brakk", "Put up your staff!", "combate")))))),

    "asesino": dict(npc="Nyx", inicial=0, arbol=
        N("Nyx", "You're far from home, wizard. Looking for something... or someone?",
          ("Someone who knows the fortress's back ways.", +20,
           N("Nyx", "Maybe I do. What's it worth to you?",
             ("A fair share of Broot's treasure.", +10,
              N("Nyx", "Treasure, hm. Why risk my neck for a wizard?",
                ("Because Broot's war ruins your trade too.", +30,
                 H("Nyx", "...Fine. You're right. I'm in.", "reclutar")),
                ("You shouldn't. Forget it.", 0,
                 H("Nyx", "Then we never met.", "pasar")))),
             ("Your freedom. I won't tell the guards.", -20,
              H("Nyx", "Threats? Wrong crowd.", "irse")))),
          ("The harbor guard sent me. You're under arrest.", -35,
           N("Nyx", "Arrest me? Bold. Very bold.",
             ("Easy now. I'm joking.", +15, H("Nyx", "Funny. Keep walking.", "pasar")),
             ("I mean it.", -25, H("Nyx", "Then it ends here.", "combate")))))),

    "mercader": dict(npc="Mercader", inicial=0, arbol=
        N("Merchant", "Fine wares, traveler! Potions, herbs, trinkets!",
          ("Show me your best potions.", +10,
           N("Merchant", "Win my riddle for a discount: what weighs more, a pound of feathers or a pound of iron?",
             ("They weigh the same.", +20,
              N("Merchant", "Sharp mind! Shall I throw in a free herb?",
                ("Gladly, thank you.", +10, H("Merchant", "A pleasure doing business!", "pasar")),
                ("Keep it, I'm in a hurry.", 0, H("Merchant", "Safe travels!", "pasar")))),
             ("The iron, obviously.", -5, H("Merchant", "Ha! Full price then.", "irse")))),
          ("Your prices are robbery.", -10,
           N("Merchant", "Robbery?! Out of my sight!",
             ("Calm down, I'm sorry.", +5, H("Merchant", "Hmph.", "irse")),
             ("Make me.", -20, H("Merchant", "Guards!", "combate")))))),

    "guardian_puente": dict(npc="Guardian", inicial=0, arbol=
        N("Guardian", "None shall cross the Broken Bridge without answering my riddles.",
          ("I will answer them.", +10,
           N("Guardian", "I have cities but no houses, forests but no trees, water but no fish. What am I?",
             ("A map.", +30,
              N("Guardian", "Correct. Second: the more you take, the more you leave behind. What am I?",
                ("Footsteps.", +30, H("Guardian", "Correct. The bridge is yours.", "pasar")),
                ("Time.", -15, H("Guardian", "Wrong again.", "irse")))),
             ("A dream.", -10, H("Guardian", "Wrong! Begone.", "irse")))),
          ("I will cross by force.", -30,
           N("Guardian", "Then you will fall like the others.",
             ("Stand aside.", -20, H("Guardian", "So be it.", "combate")),
             ("Wait, I'll try the riddles.", +10, H("Guardian", "Too late.", "irse")))))),
}


# ============================================================== COMBATES (3.6, 3.7)
# modo: duelo (1 vs 1), equipo (3x3 contra 3x3), jefe (cola de prioridad).
# 'stats' pisa los valores de la clase (para que las primeras peleas sean faciles);
# 'spawn' hace aparecer al enemigo en un punto de la zona.
COMBATES = {
    "orcos_artonia": dict(modo="duelo", enemigo="Orc warrior", spawn=(760, 285),
                          stats=dict(pv=70, atq=28, defensa=8, vel=8)),
    # Con companeros (equipo de 4 o mas) es el jefe de la cola de prioridad; si Zalzur va (casi) solo,
    # es un duelo contra un Broot mas debil (`solo`): ya vendran los companeros.
    "jefe_broot": dict(modo="jefe", minimo_equipo=4,
                       solo=dict(pv=130, atq=28, defensa=8, vel=8)),
}
ESCALA_EMBOSCADA = 0.4    # las emboscadas de los caminos son mas flojas (el lobo de agua le gana al mago de fuego)
ESCALA_DUELO_NPC = 0.5    # peleas que salen de una conversacion (Lira, Brakk...)

# Cartas con las que arranca el equipo del jugador (las gasta al usarlas).
CARTAS_JUGADOR = ["llamarada", "muro_de_agua", "viento_de_cola", "temblor",
                  "tormenta", "bendicion", "contraataque", "espejo", "red", "pozo"]

# Posicion de cada lugar en la pantalla del mapa (fraccion de ancho y alto).
POSICIONES = {"Torre de Marfil": (0.12, 0.50), "Artonia": (0.50, 0.50), "Guarida Oculta": (0.88, 0.50)}

# Si una charla de un NPC que no es aliado termina en pelea, pelea contra esto.
ENEMIGO_DE_NPC = {"Mercader": "Orc assassin", "Guardian": "Troll"}
# Emboscadas de los caminos (tramo "emboscada"): un enemigo comun al azar.
EMBOSCADAS = ("Slime", "Skeleton", "Bog wolf")
