# Mi juego de rol

Proyecto final de Algoritmos y Estructuras de Datos.

## Como correrlo
```
uv sync
uv run main.py                                  # el juego
uv run python -m unittest discover -s pruebas -t .   # pruebas, sin ventana
```

## Como se juega
Es un RPG visto desde arriba: se CAMINA por el mundo y la historia, las charlas y los combates
ocurren donde corresponde.

Menu: **N** partida nueva, **C** continuar (partidas guardadas en `partidas.db`), **Q** salir.

| Pantalla | Teclas |
|---|---|
| El mundo (zonas y caminos) | **WASD / flechas** caminar, **E** hablar en el marcador "!", **M** mapa, **I** equipo / relaciones / bolsa, **C** cronica, **P** guardar, **Esc** menu |
| Escena de la historia | **1-9** elegir, **U** deshacer (solo en una ciudad o con el Cristal de vision), **S** guardar, **Esc** volver al mundo |
| Mapa | clic en un lugar = ruta mas corta (Dijkstra); **Enter** viaje rapido (solo por caminos ya caminados) |
| Conversacion | **1-3** responder; cada respuesta cambia la afinidad (se recluta con 50 o mas) |
| Combate por equipos | clic en un luchador, despues **A** atacar / **S** habilidad / **M** magia / **T** trampa / **P** pocion / **E** fin de turno |
| Jefe | juega quien le toca (cola de prioridad): **A** atacar, **H** curar, **P** pocion, **W** esperar |
| Duelo | **A** atacar, **H** curar |
| Bolsa | ordenar por nombre, tipo o rareza; escribir el principio de un nombre + Enter = busqueda binaria |

**El mundo es UN solo camino:**

    Torre de Marfil - bosque laberinto - llanura - ARTONIA (en llamas) - colinas - cuevas - Guarida Oculta

Los lugares (Torre, Artonia, Guarida) son zonas; entre ellos, cada camino es una lista doblemente enlazada de
TRAMOS y cada tramo es una pantalla (bosque, llanura, colinas, cuevas). No hay atajos: el camino de la torre
a Artonia se abre al decidir salir de la torre, y el de Artonia a la guarida, al ganar la batalla de Artonia.
(Los lugares y escenas de la primera version estan guardados en `datos/diferido.py` para los companeros.)

**Como avanza la historia:** cada escena ocurre en un LUGAR. El objetivo se ve abajo ("Objective: ...
next stop: ..."). En la torre: pararse en el marcador "!" y apretar E. Al ENTRAR a Artonia empieza sola la
escena del ataque (los guardias peleando con los orcos) y despues la primera batalla. Al llegar a la guarida,
el marcador abre el encuentro con Broot.

**Combates:** nunca empiezan solos. Los enemigos se VEN en el mapa y patrullan por los NODOS (las celdas del
laberinto, `logica/patrulla.py`); el combate empieza solo cuando se los toca, y se pueden esquivar. Por el
camino merodean: slimes y esqueletos en el bosque, un lobo en la llanura, esqueletos y orcos en las colinas y
orcos asesinos en las cuevas (`MERODEADORES` en `datos/contenido.py`). Al vencer a uno no vuelve a aparecer
(queda en la pila de eventos, asi que sobrevive a guardar, cargar y deshacer).
**Broot** es el jefe de la cola de prioridad si vas con 4 o mas; con menos (hasta que esten los companeros) es
un duelo contra un Broot mas debil.

**Pueblos:** Artonia y el Puerto Salobre NO son laberintos: tienen calles adoquinadas, una plaza con pozo,
casas alineadas, puestos, tienda y taberna (y el puerto, mar y muelle). Todo lo que no es edificio es calle,
y la gente y los enemigos se mueven por esas calles.

**Escenas guionadas:** una escena de la historia puede tener un GUION (`datos/guiones.py`): una linea de
tiempo de pasos (mover, hablar, narrar, pelear, caer, huir...) que reproduce `logica/guion.py` y dibuja
`pantallas/escena.py`. La primera es el ataque a Artonia del Lore: al entrar a la ciudad, Zalzur ve a los
guardias peleando con los orcos y corre a ayudar; al terminar (o al saltearla con Esc) empieza la batalla.
La ciudad arde hasta que termina esa pelea. Espacio avanza los dialogos.

**Mapas:** en el resto del mundo, cada zona y cada tramo de camino es un LABERINTO (grilla de 12 x 7 celdas) generado con DFS
y pila explicita (`logica/laberinto.py`) y despues "trenzado" para que haya vueltas y mas de un camino.
Los bosques son densos, las ciudades son calles abiertas, el Puente Roto tiene un rio que solo se cruza por
el puente. Los callejones sin salida guardan COFRES (se abren al tocarlos, una sola vez: queda en la pila
de eventos). El guardian y el derrumbe estan en laberintos perfectos (un solo camino): no se los puede rodear.

**Caminos:** cada TRAMO de la lista doblemente enlazada es una pantalla propia (bosque, llanura,
pantano, colina, puente, guardian, mercader, derrumbe, emboscada), con una puerta a cada lado y un
fundido entre pantallas, igual que al entrar a una ciudad. Avanzar es `siguiente`, volver es
`anterior`. Lo que se supera se borra de la lista y no vuelve a aparecer.

## Estructura
```
main.py            arranca el juego
datos/             contenido.py (el Lore como datos), zonas.py (mapas caminables), construir.py, guardado.py (SQLite)
logica/            SIN pygame ni base: estructuras, reglas, los tres combates, Juego
pantallas/         CON pygame: exploracion (zonas y caminos), historia, conversacion, combate, mapa, inventario, cronica, menu
pruebas/           147 pruebas, sin ventana (incluye un bot que juega por la interfaz real)
```

## Estructuras (tabla para el informe)
| Parte | Estructura | Donde | Por que | Complejidad |
|---|---|---|---|---|
| Mundo | Grafo, lista de adyacencia | `logica/grafo.py`, `logica/mundo.py` | grafo ralo: O(V+E) de memoria | BFS O(V+E); Dijkstra O((V+E) log V) |
| Escenas | Linea de tiempo de pasos (con pasos en paralelo) | `logica/guion.py`, `datos/guiones.py` | una cutscene es una lista de pasos con tiempo; la pantalla solo dibuja el estado de los actores | actualizar O(pasos activos); saltear O(pasos) |
| Mapas | Grafo de celdas (laberinto) + DFS con pila explicita | `logica/laberinto.py`, `datos/zonas.py` | un laberinto ES un grafo: nodos = celdas, aristas = pasajes; el BFS y el Dijkstra propios comprueban conectividad y hallan el camino principal | generar O(celdas); BFS O(V+E) |
| Patrullas | Grafo de nodos = las celdas del laberinto + BFS | `logica/patrulla.py` | un enemigo solo pisa nodos conectados y libres; el BFS descarta rincones aislados | elegir siguiente nodo O(grado) |
| Caminos | Lista doblemente enlazada propia | `logica/camino.py`, se recorre en `pantallas/exploracion.py` | el grupo es una referencia al tramo actual; insertar/borrar en el medio sin correr elementos | insertar/eliminar O(1) con la referencia; buscar O(n) |
| Relaciones | Grafo dirigido y ponderado | `logica/relaciones.py` | la afinidad es de un par, no de un personaje | consulta O(grado); subgrafo O(k*grado) |
| Bolsa | Arreglo fijo + merge sort + busqueda binaria propios | `logica/bolsa.py` | estable y siempre O(n log n) | ordenar O(n log n); buscar O(log n) |
| Equipo | Arreglo de tamano 6 | `logica/equipo.py` | tamano fijo, sin banca | reclutar O(6) |
| Elementos | Dict de dicts | `logica/elementos.py` | se consulta por nombre, O(1) | O(1) |
| Historia | Grafo dirigido sin ciclos (nodos propios) | `logica/historia.py` | las ramas se juntan: 4 finales alcanzan para cientos de caminos | validar (DFS) O(V+E); contar finales O(V+E); partida mas larga O(V+E) con memo |
| Conversaciones | Arbol (nodos propios) | `logica/dialogo.py` | cada linea tiene un solo padre | recursion: maximo, minimo y reclutamientos O(n) |
| Partida | Pila de eventos | `logica/partida.py` | deshacer = desapilar; cargar = reconstruir | apilar/desapilar O(1); reconstruir O(eventos) |
| Jefe | Cola de prioridad (`heapq`) | `logica/jefe.py` | el que menos `proximo` actua; los rapidos actuan mas seguido | sacar / volver a meter O(log n) |
| Duelo 1 vs 1 | Dos tiempos de proximo turno | `logica/duelo.py` | mismo criterio de velocidad que el jefe | O(1) por turno |
| Combate | Matriz 3x3 + cola de eventos (deque) | `logica/combate.py` | la logica no dibuja, la pantalla reproduce la cola | por accion O(1) a O(personajes) |

## Pendiente
- **Companeros** (siguiente): Pip, Dorn y los tres de las rutas de reclutamiento (Lira, Brakk, Nyx) existen como
  datos pero todavia no pelean a tu lado; los combates de hoy son duelos de Zalzur solo. Con 4 companeros, Broot
  pasa a ser el jefe de equipo. Las rutas de reclutamiento estan en `datos/diferido.py`.
- La historia tiene 18 escenas (la consigna pide 25) y el mapa 3 lugares y 2 caminos (la consigna pide 10 y 14):
  vuelven con las rutas laterales de los companeros.
- El CONTENIDO (historia, mapa, personajes) todavia se lee de `datos/contenido.py`: falta el esquema de 3.8,
  `datos/cargar_datos.py` y que `datos/construir.py` lea de la base (las partidas ya se guardan en SQLite).
- Modulo a eleccion (3.10): calabozo o minijuegos.
- Tienda de Artonia (el edificio esta, falta el menu de compra), pantalla para reemplazar a un companero con el
  equipo lleno, editor de formacion (hoy es automatica).
- Arte y sonido.

## Quien hizo que
(completar)

## Balance y agregados al Lore
(completar)
