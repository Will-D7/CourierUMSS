"""
Alternativas válidas para comparar el recorrido de menor y mayor costo
(informe, sección 7.4).

Una misión válida visita una SECUENCIA de facultades distintas
    origen -> [intermedias] -> destino1 -> [intermedias] -> destino2
           -> [intermedias] -> origen
(con al menos una intermedia antes del 1er destino). Para cada secuencia
posible, el mejor recorrido es la suma de los caminos más cortos entre
facultades consecutivas, sin atravesar ninguna otra facultad (R4); los nodos
amarillos sí pueden repetirse (RF5).

El conjunto es finito y pequeño (decenas de secuencias). Su mínimo coincide con
el resultado de la UCS; su máximo es el "recorrido de mayor costo".
"""
import heapq
from itertools import permutations

from entorno.facultades import FACULTADES, es_facultad, nombre_corto


def camino_entre_facultades(grafo, a, b):
    """(costo, ruta) más corto de a a b sin cruzar otras facultades, o None."""
    dist, padre, cola = {a: 0}, {a: None}, [(0, a)]
    while cola:
        d, n = heapq.heappop(cola)
        if d > dist[n]:
            continue
        if n == b:
            ruta = []
            while n is not None:
                ruta.append(n)
                n = padre[n]
            return d, ruta[::-1]
        for v, w in grafo.obtener_vecinos(n):
            if es_facultad(v) and v != b:
                continue
            if d + w < dist.get(v, float("inf")):
                dist[v], padre[v] = d + w, n
                heapq.heappush(cola, (d + w, v))
    return None


def alternativas_por_secuencia(grafo, origen, destino1, destino2):
    """
    Lista ordenada por costo de dicts
    {secuencia: [facultades], ruta: [nodos], costo: int}.
    """
    otras = [f for f in FACULTADES if f != origen]
    salida = []
    for k in range(2, len(otras) + 1):
        for seq in permutations(otras, k):
            if destino1 not in seq or destino2 not in seq:
                continue
            i1, i2 = seq.index(destino1), seq.index(destino2)
            if i1 == 0 or i1 > i2:          # R3 y orden de atención
                continue
            cadena = (origen,) + seq + (origen,)
            ruta, total = [origen], 0
            for a, b in zip(cadena, cadena[1:]):
                tramo = camino_entre_facultades(grafo, a, b)
                if tramo is None:
                    break
                total += tramo[0]
                ruta += tramo[1][1:]
            else:
                salida.append({"secuencia": list(cadena), "ruta": ruta,
                               "costo": total})
    salida.sort(key=lambda r: r["costo"])
    return salida


def texto_secuencia(secuencia):
    return " → ".join(nombre_corto(f) for f in secuencia)
