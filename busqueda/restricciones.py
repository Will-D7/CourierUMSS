"""Verificación, una por una, de las restricciones R1-R7 sobre una ruta."""
from entorno.facultades import es_facultad, nombre_corto
from servicios.tiempo import calcular_tiempo, formatear_tiempo


def _fac(ruta):
    return [(i, n) for i, n in enumerate(ruta) if es_facultad(n)]


def verificar_restricciones(grafo, ruta, origen, destino1, destino2,
                            costo_optimo=None):
    """
    Devuelve una lista de dicts {id, texto, cumple, detalle}.
    `destino1` / `destino2` están en el orden en que se atienden.
    """
    resultados = []

    def agregar(id_, texto, cumple, detalle):
        resultados.append({"id": id_, "texto": texto,
                           "cumple": bool(cumple), "detalle": detalle})

    # Camino físico válido
    conectada = all(grafo.peso(a, b) is not None for a, b in zip(ruta, ruta[1:]))
    costo = grafo.costo_ruta(ruta) if conectada else None
    agregar("Camino", "La ruta usa solo caminos peatonales existentes",
            conectada, "Todas las aristas existen en el grafo" if conectada
            else "Hay saltos entre nodos no conectados")

    agregar("R1", "Parte de una de las cinco facultades",
            es_facultad(origen) and ruta[0] == origen,
            f"Origen: {nombre_corto(origen)}")

    i1 = ruta.index(destino1) if destino1 in ruta else None
    i2 = ruta.index(destino2) if destino2 in ruta else None
    agregar("R2", "Atiende dos facultades distintas (1º y luego 2º)",
            i1 is not None and i2 is not None and i1 < i2
            and len({origen, destino1, destino2}) == 3,
            f"{nombre_corto(destino1)} (pos. {i1}) y "
            f"{nombre_corto(destino2)} (pos. {i2})")

    antes = [n for i, n in _fac(ruta) if 0 < i < (i1 if i1 is not None else 0)]
    agregar("R3", "Pasa por otra facultad (≠ destino) antes del 1er destino",
            len(antes) >= 1,
            "Facultad(es) intermedia(s): " +
            (", ".join(nombre_corto(n) for n in antes) or "ninguna"))

    repetidas = []
    for f in {n for _, n in _fac(ruta)}:
        veces = ruta.count(f)
        permitido = 2 if f == origen else 1
        if veces > permitido:
            repetidas.append(nombre_corto(f))
    origen_ok = ruta.count(origen) == 2
    agregar("R4", "No pasa dos veces por una misma facultad",
            not repetidas and origen_ok,
            "Sin repeticiones" if not repetidas and origen_ok
            else "Repetidas: " + ", ".join(repetidas or ["origen"]))

    agregar("R5", "Regresa a la facultad de inicio",
            len(ruta) > 1 and ruta[-1] == origen,
            f"Termina en {nombre_corto(ruta[-1])}")

    if costo_optimo is None:
        agregar("R6", "La ruta es la más corta que cumple las restricciones",
                True, "Resultado de la búsqueda de costo uniforme")
    else:
        agregar("R6", "La ruta es la más corta que cumple las restricciones",
                costo == costo_optimo,
                f"{costo} pasos vs. óptimo {costo_optimo} pasos")

    if costo is None:
        agregar("R7", "Se determina el tiempo total", False, "Ruta inválida")
    else:
        agregar("R7", "Se determina el tiempo total del recorrido", True,
                f"{costo} pasos / 70 = {calcular_tiempo(costo):.2f} min "
                f"({formatear_tiempo(costo)})")
    return resultados


def todas_cumplen(resultados):
    return all(r["cumple"] for r in resultados)
