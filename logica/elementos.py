"""Tabla de elementos (3.4): diccionario de diccionarios.

TABLA[atacante][defensor] -> multiplicador sobre el ATQ.

Por que dict de dicts y no matriz 6x6: se lee por nombre
(TABLA["agua"]["fuego"]) en vez de por indices que hay que traducir, y la
busqueda sigue siendo O(1). La matriz solo ganaria si recorriesemos todo.
"""

ELEMENTOS = ("fuego", "aire", "tierra", "agua", "luz", "oscuridad")
CICLO = ("fuego", "aire", "tierra", "agua")  # cada uno vence al siguiente


def _construir_tabla():
    tabla = {a: {d: 1.0 for d in ELEMENTOS} for a in ELEMENTOS}
    for i, atacante in enumerate(CICLO):
        tabla[atacante][CICLO[(i + 1) % 4]] = 1.5   # vence al siguiente
        tabla[atacante][CICLO[(i - 1) % 4]] = 0.75  # pierde con el anterior
        tabla[atacante]["luz"] = 0.75
        tabla[atacante]["oscuridad"] = 0.75
    for superior in ("luz", "oscuridad"):
        for comun in CICLO:
            tabla[superior][comun] = 1.5
    tabla["luz"]["oscuridad"] = 1.5
    tabla["oscuridad"]["luz"] = 1.5
    return tabla


TABLA = _construir_tabla()


def multiplicador(atacante, defensor):
    return TABLA[atacante][defensor]
