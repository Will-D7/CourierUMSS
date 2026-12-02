"""
Búsqueda de costo uniforme (UCS) adaptada a la misión del mensajero.

Estado de búsqueda:  (nodo_actual, facultades_visitadas, etapa)

    etapa 0 -> falta atender el primer destino
    etapa 1 -> primer destino atendido; falta el segundo
    etapa 2 -> ambos destinos atendidos; falta volver al origen

Restricciones que controla (ver capítulo 1 del informe):
  R3  Antes del primer destino debe pasarse por otra facultad (distinta del
      destino). Se deduce del propio estado: en la etapa 0 basta con que
      `facultades_visitadas` tenga algo más que el origen.
  RF3 El primer destino cuenta como facultad intermedia para el segundo.
  R4  Ninguna facultad puede visitarse dos veces (el origen solo reaparece al
      final). Los nodos amarillos SÍ pueden repetirse (RF5).
  R5  La misión termina de regreso en el origen (RF6: sin exigir otra facultad).
"""
import heapq
from dataclasses import dataclass, field
from itertools import count

from entorno.facultades import es_facultad


@dataclass
class ResultadoBusqueda:
    ruta: list
    costo: int
    destino1: str          # primer destino ATENDIDO (puede diferir del pedido
    destino2: str          # si se permitió optimizar el orden)
    expandidos: int = 0
    traza: list = field(default_factory=list)


def validar_entrada(origen, destino1, destino2):
    if len({origen, destino1, destino2}) != 3:
        raise ValueError("Origen y destinos deben ser tres facultades distintas.")
    for f in (origen, destino1, destino2):
        if not es_facultad(f):
            raise ValueError(f"'{f}' no es una facultad válida.")


def busqueda_costo_uniforme(grafo, origen, destino1, destino2, max_traza=30):
    """Ruta válida de menor costo: origen -> destino1 -> destino2 -> origen."""
    validar_entrada(origen, destino1, destino2)

    contador = count()                      # desempate estable en el heap
    inicial = (origen, frozenset([origen]), 0)
    frontera = [(0, next(contador), inicial)]
    mejor_costo = {inicial: 0}
    padre = {inicial: None}
    expandidos = 0
    traza = []

    def reconstruir(estado):
        ruta = []
        while estado is not None:
            ruta.append(estado[0])
            estado = padre[estado]
        return ruta[::-1]

    while frontera:
        costo, _, estado = heapq.heappop(frontera)
        if costo > mejor_costo.get(estado, float("inf")):
            continue                        # entrada obsoleta de la cola
        actual, visitadas, etapa = estado
        expandidos += 1

        if len(traza) < max_traza:
            pendientes = heapq.nsmallest(4, frontera)
            traza.append({
                "nodo": actual, "costo": costo, "etapa": etapa,
                "cola": [(c, e[0]) for c, _, e in pendientes],
            })

        # Objetivo: ambos destinos atendidos y de regreso en el origen.
        if actual == origen and etapa == 2 and costo > 0:
            return ResultadoBusqueda(reconstruir(estado), costo, destino1,
                                     destino2, expandidos, traza)

        for vecino, peso in grafo.obtener_vecinos(actual):
            nueva_etapa = etapa
            nuevas = visitadas

            if es_facultad(vecino):
                if vecino == origen:
                    if etapa != 2:          # el origen solo se pisa al final
                        continue
                elif vecino in visitadas:   # R4: no repetir facultades
                    continue
                elif vecino == destino1:
                    hay_intermedia = len(visitadas) > 1
                    if etapa != 0 or not hay_intermedia:    # R3
                        continue
                    nueva_etapa = 1
                    nuevas = visitadas | {vecino}
                elif vecino == destino2:
                    if etapa != 1:          # el 2º destino va después del 1º
                        continue
                    nueva_etapa = 2
                    nuevas = visitadas | {vecino}
                else:                       # facultad que solo se atraviesa
                    nuevas = visitadas | {vecino}

            nuevo_estado = (vecino, nuevas, nueva_etapa)
            nuevo_costo = costo + peso
            if nuevo_costo < mejor_costo.get(nuevo_estado, float("inf")):
                mejor_costo[nuevo_estado] = nuevo_costo
                padre[nuevo_estado] = estado
                heapq.heappush(frontera,
                               (nuevo_costo, next(contador), nuevo_estado))
    return None


def mejor_ruta(grafo, origen, destino1, destino2, optimizar_orden=False):
    """
    Ruta de menor costo. Con `optimizar_orden=True` también prueba atender
    primero destino2 y se queda con el orden más barato (empate: orden pedido).
    """
    candidatos = [busqueda_costo_uniforme(grafo, origen, destino1, destino2)]
    if optimizar_orden:
        candidatos.append(
            busqueda_costo_uniforme(grafo, origen, destino2, destino1))
    candidatos = [c for c in candidatos if c is not None]
    if not candidatos:
        return None
    return min(candidatos, key=lambda c: c.costo)   # min conserva el 1º en empate
