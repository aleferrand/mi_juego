"""Partidas guardadas en la base (SQLite, 3.9). Puede haber varias a la vez.

La partida entera es su pila de eventos: se guarda como JSON y se carga
RECONSTRUYENDO (volviendo a recorrer los eventos desde el inicio).
"""
import json
import os
import sqlite3
from datetime import datetime

from logica.partida import Partida

RUTA = os.environ.get("JUEGO_DB", "partidas.db")


def _conexion(ruta=None):
    con = sqlite3.connect(ruta or RUTA)
    con.execute("""CREATE TABLE IF NOT EXISTS partidas (
                       id INTEGER PRIMARY KEY AUTOINCREMENT,
                       nombre TEXT, fecha TEXT, dias INTEGER, escena TEXT, datos TEXT)""")
    return con


def guardar(partida, ruta=None):
    nombre = partida.nombre
    with _conexion(ruta) as con:
        cur = con.execute(
            "INSERT INTO partidas (nombre, fecha, dias, escena, datos) VALUES (?,?,?,?,?)",
            (nombre, datetime.now().strftime("%Y-%m-%d %H:%M"), partida.estado.dias,
             partida.actual.id, json.dumps(partida.a_dict())))
        return cur.lastrowid


def listar(ruta=None):
    with _conexion(ruta) as con:
        return con.execute("SELECT id, nombre, fecha, dias, escena FROM partidas "
                           "ORDER BY id DESC").fetchall()


def cargar(historia, id_partida, ruta=None):
    with _conexion(ruta) as con:
        fila = con.execute("SELECT datos FROM partidas WHERE id = ?", (id_partida,)).fetchone()
    if fila is None:
        raise KeyError(f"No existe la partida {id_partida}")
    return Partida.cargar(historia, json.loads(fila[0]))


def borrar(id_partida, ruta=None):
    with _conexion(ruta) as con:
        con.execute("DELETE FROM partidas WHERE id = ?", (id_partida,))
