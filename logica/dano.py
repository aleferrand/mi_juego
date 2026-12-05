"""Formula de dano compartida por los tres modos de combate (3.6).

daño = max(1, redondear(ATQ x (1 + dados) x elemento x eficacia x vinculo x factor) - DEF)
dados: se tiran dos dados de 6 -> modificador (suma - 7) x 3 %.
"""
from .elementos import multiplicador


def redondear(x):
    return int(x + 0.5)


def calcular(atq, elem_atacante, elem_defensor, defensa, dados,
             eficacia=1.0, vinculo=1.0, factor=1.0):
    modificador = (dados - 7) * 0.03
    bruto = (atq * (1 + modificador) * multiplicador(elem_atacante, elem_defensor)
             * eficacia * vinculo * factor)
    return max(1, redondear(bruto) - defensa)
