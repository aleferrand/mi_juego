"""Punto de entrada: uv run main.py"""
from datos.construir import cargar_contenido
from pantallas.base import App
from pantallas.menu import MenuPrincipal


def main():
    app = App(cargar_contenido())      # carga y VALIDA la historia, el mapa y las charlas
    app.push(MenuPrincipal(app))
    app.run()


if __name__ == "__main__":
    main()
