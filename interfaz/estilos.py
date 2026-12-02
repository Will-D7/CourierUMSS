"""Colores y fuentes de la interfaz."""
import tkinter.font as tkfont

# Paleta (los nodos conservan los colores del informe: azul / amarillo)
C = {
    "fondo": "#eef1f6",
    "panel": "#ffffff",
    "borde": "#d5dbe5",
    "texto": "#1f2a3d",
    "texto_suave": "#64748b",
    "cabecera": "#14213d",
    "cabecera_sub": "#aab6cf",
    "acento": "#2563eb",
    "acento_osc": "#1d4ed8",
    "ok": "#15803d",
    "error": "#b91c1c",
    "mapa": "#fbfcfe",
    "arista": "#a3adbd",
    "peso": "#475569",
    "peso_fondo": "#fbfcfe",
    "nodo": "#ffc000",
    "nodo_borde": "#b88700",
    "facultad": "#4472c4",
    "facultad_borde": "#2c4a86",
    "origen": "#16a34a",
    "ruta": "#e11d48",
    "ruta_pendiente": "#f9a8b8",
    "alternativa": "#7c3aed",
    "estimada": "#ea580c",
    "token": "#14213d",
    "burbuja": "#fff7d6",
    "burbuja_borde": "#d9a400",
    "agente_mensajero": "#1d4ed8",
    "agente_secretaria": "#15803d",
}


def elegir_fuente(raiz):
    """Primera fuente disponible de la lista (Segoe UI en Windows)."""
    disponibles = set(tkfont.families(raiz))
    for nombre in ("Segoe UI", "Helvetica Neue", "Inter", "DejaVu Sans",
                   "Liberation Sans", "Arial"):
        if nombre in disponibles:
            return nombre
    return "TkDefaultFont"
