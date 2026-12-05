"""Lista doblemente enlazada propia (3.3): los tramos de un camino.

Python no trae esta estructura, asi que la escribimos. Cada Tramo conoce
al anterior y al siguiente: se recorre en los dos sentidos, y teniendo la
referencia al tramo, insertar o borrar en el medio es O(1) (en un arreglo
seria O(n) porque hay que correr todo lo que sigue).
"""


class Tramo:
    def __init__(self, evento, detalle=""):
        self.evento = evento      # "llanura", "guardian", "emboscada", ...
        self.detalle = detalle
        self.anterior = None
        self.siguiente = None

    def __repr__(self):
        return f"Tramo({self.evento})"


class Camino:
    def __init__(self):
        self.cabeza = None
        self.cola = None
        self.tamano = 0

    def __len__(self):
        return self.tamano

    def agregar_al_final(self, tramo):
        """O(1) gracias a que guardamos la cola."""
        if self.cola is None:
            self.cabeza = self.cola = tramo
        else:
            tramo.anterior = self.cola
            self.cola.siguiente = tramo
            self.cola = tramo
        self.tamano += 1
        return tramo

    def insertar_despues(self, tramo, nuevo):
        """Inserta `nuevo` justo despues de `tramo`. O(1)."""
        nuevo.anterior = tramo
        nuevo.siguiente = tramo.siguiente
        if tramo.siguiente is not None:
            tramo.siguiente.anterior = nuevo
        else:
            self.cola = nuevo
        tramo.siguiente = nuevo
        self.tamano += 1
        return nuevo

    def eliminar(self, tramo):
        """Saca `tramo` de la lista (por ejemplo, al vencer al guardian). O(1)."""
        if tramo.anterior is not None:
            tramo.anterior.siguiente = tramo.siguiente
        else:
            self.cabeza = tramo.siguiente
        if tramo.siguiente is not None:
            tramo.siguiente.anterior = tramo.anterior
        else:
            self.cola = tramo.anterior
        tramo.anterior = tramo.siguiente = None
        self.tamano -= 1

    def recorrer(self, desde_cabeza=True):
        """De A a B se avanza por `siguiente`; de B a A, por `anterior`."""
        actual = self.cabeza if desde_cabeza else self.cola
        while actual is not None:
            yield actual
            actual = actual.siguiente if desde_cabeza else actual.anterior

    def buscar(self, evento):
        """Primer tramo con ese evento. O(n)."""
        for t in self.recorrer():
            if t.evento == evento:
                return t
        return None

    @classmethod
    def desde_filas(cls, filas):
        """Arma la lista con lo que viene de la base: filas (orden, evento, detalle)."""
        camino = cls()
        for _, evento, detalle in sorted(filas, key=lambda f: f[0]):
            camino.agregar_al_final(Tramo(evento, detalle))
        return camino
