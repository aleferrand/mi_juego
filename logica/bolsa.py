"""La bolsa del escudero (3.5): arreglo de capacidad fija.

Ordenamiento (merge sort) y busqueda binaria PROPIOS: no se usa
sort, sorted ni bisect.

Por que merge sort: es estable (ordenar por tipo y despues por nombre no
desordena lo anterior) y siempre O(n log n). Para 10-20 casilleros hasta
una insercion alcanzaria, pero asi la complejidad no depende de la capacidad.
"""
from dataclasses import dataclass

RAREZAS = ("comun", "rara", "epica", "legendaria")


@dataclass
class Item:
    nombre: str
    tipo: str            # "pocion", "llave", "objeto_magico", "magia", "trampa"
    rareza: str = "comun"
    clave: bool = False  # objeto clave: abre caminos
    curacion: int = 0    # para pociones

    def rango_rareza(self):
        return RAREZAS.index(self.rareza)


class BolsaLlena(Exception):
    pass


def merge_sort(items, clave):
    """Ordena una lista (copia) por la funcion `clave`. O(n log n), estable."""
    if len(items) <= 1:
        return list(items)
    medio = len(items) // 2
    izq = merge_sort(items[:medio], clave)
    der = merge_sort(items[medio:], clave)
    resultado = []
    i = j = 0
    while i < len(izq) and j < len(der):
        if clave(izq[i]) <= clave(der[j]):   # <= mantiene el orden original (estable)
            resultado.append(izq[i]); i += 1
        else:
            resultado.append(der[j]); j += 1
    resultado.extend(izq[i:])
    resultado.extend(der[j:])
    return resultado


def busqueda_binaria(items, buscado, clave):
    """Indice del item cuya clave == buscado, o -1. `items` DEBE estar
    ordenado por esa clave. O(log n)."""
    bajo, alto = 0, len(items) - 1
    while bajo <= alto:
        medio = (bajo + alto) // 2
        k = clave(items[medio])
        if k == buscado:
            return medio
        if k < buscado:
            bajo = medio + 1
        else:
            alto = medio - 1
    return -1


def busqueda_binaria_prefijo(items, prefijo, clave):
    """Indice del PRIMER item cuya clave empieza con `prefijo`, o -1. Es una
    busqueda binaria 'cota inferior': achica el rango hasta el primer item
    que no es menor que el prefijo. `items` ordenado por esa clave. O(log n)."""
    bajo, alto = 0, len(items)
    while bajo < alto:
        medio = (bajo + alto) // 2
        if clave(items[medio]) < prefijo:
            bajo = medio + 1
        else:
            alto = medio
    if bajo < len(items) and clave(items[bajo]).startswith(prefijo):
        return bajo
    return -1


CRITERIOS = {
    "nombre": lambda it: it.nombre.lower(),
    "tipo": lambda it: (it.tipo, it.nombre.lower()),
    "rareza": lambda it: (it.rango_rareza(), it.nombre.lower()),
}


class Bolsa:
    def __init__(self, capacidad=12):
        self.capacidad = capacidad
        self.casilleros = [None] * capacidad   # arreglo fijo, None = vacio
        self.ordenada_por = None

    def cantidad(self):
        return sum(1 for c in self.casilleros if c is not None)

    def _compactos(self):
        return [c for c in self.casilleros if c is not None]

    def agregar(self, item):
        for i, c in enumerate(self.casilleros):
            if c is None:
                self.casilleros[i] = item
                self.ordenada_por = None
                return i
        raise BolsaLlena("La bolsa esta llena: hay que tirar algo antes.")

    def tirar(self, indice):
        item = self.casilleros[indice]
        self.casilleros[indice] = None
        return item

    def ordenar(self, criterio="nombre"):
        """Los items quedan juntos al principio y los vacios al final."""
        ordenados = merge_sort(self._compactos(), CRITERIOS[criterio])
        self.casilleros = ordenados + [None] * (self.capacidad - len(ordenados))
        self.ordenada_por = criterio

    def buscar(self, nombre):
        """Busqueda binaria por nombre; si no esta ordenada por nombre, la
        ordena primero. Devuelve el indice o -1."""
        if self.ordenada_por != "nombre":
            self.ordenar("nombre")
        presentes = self._compactos()
        return busqueda_binaria(presentes, nombre.lower(), CRITERIOS["nombre"])

    def buscar_prefijo(self, prefijo):
        """Como buscar(), pero alcanza con escribir el principio del nombre."""
        if self.ordenada_por != "nombre":
            self.ordenar("nombre")
        return busqueda_binaria_prefijo(self._compactos(), prefijo.lower(), CRITERIOS["nombre"])

    def tiene_clave(self, nombre):
        i = self.buscar(nombre)
        return i != -1 and self.casilleros[i].clave
