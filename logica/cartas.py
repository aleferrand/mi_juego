"""Cartas (3.6): magias (boca arriba, las lanza el mago) y trampas
(boca abajo, las coloca el escudero). Ocupan la fila 2 del tablero."""
from dataclasses import dataclass


@dataclass
class Carta:
    nombre: str
    tipo: str             # "magia" o "trampa"
    efecto: str           # clave que el Combate sabe resolver
    mana: int = 0
    elemento: str = "fuego"
    duracion: int = 0     # 0 = instantanea; N = dura N turnos del rival
    restante: int = 0
    boca_arriba: bool = True


def llamarada():      return Carta("Llamarada", "magia", "llamarada", 30, "fuego")
def muro_de_agua():   return Carta("Muro de agua", "magia", "muro_agua", 25, "agua", duracion=2)
def viento_de_cola(): return Carta("Viento de cola", "magia", "viento_cola", 20, "aire")
def temblor():        return Carta("Temblor", "magia", "temblor", 30, "tierra", duracion=2)
def tormenta():       return Carta("Tormenta", "magia", "tormenta", 25, "aire")
def bendicion():      return Carta("Bendicion", "magia", "bendicion", 40, "luz")

def contraataque():   return Carta("Contraataque", "trampa", "contraataque", boca_arriba=False)
def espejo():         return Carta("Espejo", "trampa", "espejo", boca_arriba=False)
def red():            return Carta("Red", "trampa", "red", boca_arriba=False)
def pozo():           return Carta("Pozo", "trampa", "pozo", boca_arriba=False)
