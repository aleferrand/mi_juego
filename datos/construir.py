"""Arma el `Contenido` del juego desde datos/contenido.py.

Mas adelante este mismo modulo va a leer la base de datos (SQLite) en vez de
contenido.py: el resto del juego no se entera, porque recibe el mismo Contenido.
"""
from . import contenido as c
from .zonas import generar_todas
from .guiones import GUIONES, AMBIENTES
from logica.bolsa import Item
from logica.dialogo import desde_dict, validar_arbol
from logica.historia import Historia
from logica.juego import Contenido


def cargar_contenido():
    historia = Historia.desde_datos(c.ESCENAS, c.INICIO)
    historia.validar()                                  # sin ciclos, todo alcanzable (3.1)
    conversaciones = {}
    for id_, d in c.CONVERSACIONES.items():
        raiz = desde_dict(d["arbol"])
        validar_arbol(raiz)                             # un solo padre, sin ciclos
        conversaciones[id_] = dict(npc=d["npc"], inicial=d["inicial"], raiz=raiz)
    objetos = {n: Item(n, t, r, k, cur) for n, t, r, k, cur in c.OBJETOS}
    return Contenido(
        historia=historia, lugares=c.LUGARES, caminos=c.CAMINOS, posiciones=c.POSICIONES,
        aliados={n: dict(clase=cl, elemento=el, rol=rol) for n, cl, el, rol in c.ALIADOS},
        enemigos={n: dict(clase=cl, elemento=el) for n, cl, el in c.ENEMIGOS},
        objetos=objetos, relaciones=c.RELACIONES, conversaciones=conversaciones,
        combates=c.COMBATES, jefe=c.JEFE, cartas_jugador=c.CARTAS_JUGADOR,
        escala_duelo_npc=c.ESCALA_DUELO_NPC, escala_emboscada=c.ESCALA_EMBOSCADA,
        zonas=generar_todas(c.LUGARES, c.CAMINOS, c.POSICIONES), guiones=GUIONES, ambientes=AMBIENTES, merodeadores=c.MERODEADORES,
        enemigo_de_npc=c.ENEMIGO_DE_NPC, emboscadas=c.EMBOSCADAS)
