"""Grafo ponderado no dirigido del campus (modelo del entorno del mensajero)."""
from collections import defaultdict

from entorno import campus


class Grafo:
    def __init__(self):
        self.adyacencia = defaultdict(list)
        self.posiciones = {}
        self.estimadas = set()

    # ---- construcción
    def agregar_arista(self, origen, destino, peso):
        if peso <= 0:
            raise ValueError("El peso de una arista debe ser positivo.")
        self.adyacencia[origen].append((destino, peso))
        self.adyacencia[destino].append((origen, peso))

    # ---- consulta
    def obtener_vecinos(self, nodo):
        return self.adyacencia.get(nodo, [])

    def obtener_nodos(self):
        return list(self.adyacencia.keys())

    def aristas(self):
        """Lista de aristas (a, b, peso) sin duplicados."""
        vistas, salida = set(), []
        for a, vecinos in self.adyacencia.items():
            for b, peso in vecinos:
                clave = frozenset((a, b))
                if clave not in vistas:
                    vistas.add(clave)
                    salida.append((a, b, peso))
        return salida

    def peso(self, a, b):
        """Peso de la arista a-b, o None si no existe."""
        for vecino, peso in self.adyacencia.get(a, []):
            if vecino == b:
                return peso
        return None

    def es_estimada(self, a, b):
        return frozenset((a, b)) in self.estimadas

    def costo_ruta(self, ruta):
        """Suma de pasos de una ruta (lista de nodos). Falla si no hay arista."""
        total = 0
        for a, b in zip(ruta, ruta[1:]):
            peso = self.peso(a, b)
            if peso is None:
                raise ValueError(f"No existe camino entre {a} y {b}.")
            total += peso
        return total


def crear_grafo():
    """Construye el grafo real (Figura 15) a partir de entorno/campus.py."""
    grafo = Grafo()
    for a, b, peso in campus.ARISTAS:
        grafo.agregar_arista(a, b, peso)
    grafo.posiciones = dict(campus.POSICIONES)
    grafo.estimadas = set(campus.ARISTAS_ESTIMADAS)
    return grafo
