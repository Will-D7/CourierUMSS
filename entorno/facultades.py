"""Facultades (decanatos) del campus central y utilidades de nombres."""

FACULTADES = {
    "T": "Ciencias y Tecnología",
    "H": "Humanidades y Ciencias de la Educación",
    "D": "Ciencias Jurídicas y Políticas",
    "E": "Ciencias Económicas",
    "A": "Arquitectura y Ciencias del Hábitat",
}

# Nombres cortos usados en el mapa, el plan y el registro de agentes.
NOMBRES_CORTOS = {
    "T": "Tecnología",
    "H": "Humanidades",
    "D": "Derecho",
    "E": "Economía",
    "A": "Arquitectura",
}


def obtener_nombre(codigo):
    """Nombre completo de una facultad (o el propio código si es un nodo)."""
    return FACULTADES.get(codigo, codigo)


def nombre_corto(codigo):
    """Nombre corto de una facultad (o el propio código si es un nodo)."""
    return NOMBRES_CORTOS.get(codigo, codigo)


def es_facultad(nodo):
    """Indica si un nodo representa uno de los cinco decanatos."""
    return nodo in FACULTADES
