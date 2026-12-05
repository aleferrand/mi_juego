"""El equipo (3.5): arreglo de tamano fijo 6, con None en los vacios.

No hay banca: si esta lleno, o se reemplaza a alguien o se rechaza.
"""


class EquipoLleno(Exception):
    pass


class Equipo:
    TAMANO = 6

    def __init__(self, nombre, logo=None):
        self.nombre = nombre
        self.logo = logo
        self.miembros = [None] * self.TAMANO

    def cantidad(self):
        return sum(1 for m in self.miembros if m is not None)

    def esta_lleno(self):
        return self.cantidad() == self.TAMANO

    def reclutar(self, personaje):
        """Lo suma en el primer lugar libre. O(6). Si esta lleno lanza EquipoLleno
        y el juego le pregunta al jugador a quien reemplazar (o rechazar)."""
        for i, m in enumerate(self.miembros):
            if m is None:
                self.miembros[i] = personaje
                return i
        raise EquipoLleno(f"{self.nombre} ya tiene {self.TAMANO} miembros")

    def reemplazar(self, indice, personaje):
        """El reemplazado se va. Devuelve quien se fue."""
        se_va = self.miembros[indice]
        self.miembros[indice] = personaje
        return se_va

    def lista(self):
        return [m for m in self.miembros if m is not None]

    def buscar(self, nombre):
        for m in self.lista():
            if m.nombre == nombre:
                return m
        return None

    def armar_formacion(self, tablero, posiciones):
        """posiciones: {nombre: (fila, columna)}. Escudero siempre atras (fila 1)."""
        for nombre, (fila, col) in posiciones.items():
            p = self.buscar(nombre)
            if p is None:
                raise ValueError(f"{nombre} no esta en el equipo")
            if p.clase == "escudero" and fila != 1:
                raise ValueError("El escudero siempre va en la retaguardia")
            tablero.colocar(p, fila, col)
