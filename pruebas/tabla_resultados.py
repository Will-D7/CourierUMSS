"""
Genera resultados_pruebas.csv con los 60 casos (origen, 1er y 2º destino):
costo, tiempo, nodos recorridos, ruta, y costo del peor orden de facultades válido. Sirve para las secciones 7.3 y 7.4 del informe.

    python pruebas/tabla_resultados.py
"""
import csv
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from busqueda.alternativas import alternativas_por_secuencia  # noqa: E402
from busqueda.ucs import busqueda_costo_uniforme             # noqa: E402
from entorno.facultades import FACULTADES, nombre_corto      # noqa: E402
from entorno.grafo import crear_grafo                        # noqa: E402
from servicios.tiempo import calcular_tiempo, formatear_tiempo  # noqa: E402


def main():
    grafo = crear_grafo()
    destino = os.path.join(os.path.dirname(__file__), "..",
                           "resultados_pruebas.csv")
    with open(destino, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Origen", "1er destino", "2º destino", "Pasos (menor)",
                    "Tiempo (min)", "Tiempo", "Pasos (mayor costo)",
                    "Diferencia", "Ruta óptima"])
        for o in FACULTADES:
            for d1 in FACULTADES:
                for d2 in FACULTADES:
                    if len({o, d1, d2}) < 3:
                        continue
                    r = busqueda_costo_uniforme(grafo, o, d1, d2)
                    alt = alternativas_por_secuencia(grafo, o, d1, d2)
                    mayor = alt[-1]["costo"] if alt else ""
                    w.writerow([nombre_corto(o), nombre_corto(d1),
                                nombre_corto(d2), r.costo,
                                f"{calcular_tiempo(r.costo):.2f}".replace(".", ","),
                                formatear_tiempo(r.costo), mayor,
                                (mayor - r.costo) if alt else "",
                                " ".join(r.ruta)])
    print("Archivo generado:", os.path.abspath(destino))


if __name__ == "__main__":
    main()
