"""
Datos reales del campus central de la UMSS (Figura 15 del informe).

* Nodos azules  -> los 5 decanatos: T, H, D, E, A.
* Nodos amarillos -> esquinas / intersecciones: N1 ... N46 (el informe no usa N3).
* Peso de cada arista = cantidad de PASOS medidos por el grupo.

Para corregir un peso basta con editar la lista ARISTAS de este archivo.

ATENCIÓN - aristas sin peso visible en la Figura 14/15
------------------------------------------------------
En la figura, tres aristas no tienen escrito su número de pasos. Se les puso
un valor ESTIMADO (proporcional a su longitud dibujada). Están listadas en
ARISTAS_ESTIMADAS y la interfaz las dibuja con línea punteada naranja.
Hay que medirlas en el campus y reemplazar el valor.
"""

# Posiciones (x, y) para dibujar el mapa. Son las de la Figura 15; solo el
# racimo de Arquitectura se separó un poco para que se pueda leer.
POSICIONES = {
    # Decanatos
    "T": (1175, 322), "H": (350, 102), "D": (179, 150),
    "E": (450, 654), "A": (655, 684),
    # Zona Tecnología
    "N1": (1177, 246), "N2": (1079, 249), "N46": (1071, 308), "N4": (962, 310),
    "N5": (857, 313), "N43": (968, 358), "N44": (1081, 365), "N45": (1086, 335),
    # Corredor central y ramal este
    "N6": (686, 307), "N7": (690, 186), "N8": (595, 186), "N9": (524, 169),
    "N10": (459, 292), "N11": (465, 209), "N12": (483, 172), "N13": (484, 141),
    "N14": (453, 108), "N15": (408, 98),
    # Zona Humanidades - Derecho
    "N16": (300, 99), "N17": (262, 120), "N18": (265, 152), "N19": (220, 184),
    "N20": (176, 202), "N21": (268, 273), "N22": (92, 294), "N23": (112, 340),
    "N24": (260, 336), "N25": (307, 338), "N26": (170, 428), "N27": (266, 505),
    "N28": (337, 494), "N29": (276, 565), "N30": (311, 567),
    # Zona Economía - Arquitectura
    "N31": (318, 616), "N32": (318, 651), "N33": (613, 559), "N35": (612, 598),
    "N34": (556, 626), "N38": (620, 636), "N36": (540, 662), "N37": (586, 700),
    # Anillo sur-este
    "N39": (838, 561), "N40": (1074, 574), "N41": (1079, 537), "N42": (863, 532),
}

# (nodo_a, nodo_b, pasos)
ARISTAS = [
    # --- Tecnología y su entorno
    ("T", "N1", 28), ("N1", "N2", 29), ("N2", "N46", 13), ("N46", "N4", 27),
    ("T", "N45", 26), ("N45", "N44", 8), ("N44", "N43", 24),
    ("N43", "N4", 10),            # ESTIMADA (sin número en la figura)
    ("N4", "N5", 25), ("N5", "N6", 65),
    ("N44", "N41", 129), ("N41", "N40", 10), ("N41", "N42", 148),
    ("N40", "N39", 153), ("N39", "N42", 8), ("N42", "N5", 138),
    ("N39", "N33", 206),
    # --- Corredor central (N6 - N7 - N8 - N9 - N12 / N10 - N11 - N12)
    ("N6", "N7", 69), ("N7", "N8", 23), ("N8", "N9", 12), ("N9", "N12", 10),
    ("N6", "N10", 63), ("N10", "N11", 38),
    ("N11", "N12", 18),           # ESTIMADA (sin número en la figura)
    ("N12", "N13", 13), ("N13", "N14", 19), ("N14", "N15", 15),
    # --- Humanidades y Derecho
    ("N15", "H", 14), ("H", "N16", 16), ("N16", "N17", 18), ("N17", "N18", 19),
    ("N18", "N19", 22), ("N19", "D", 12), ("D", "N20", 15),
    ("N20", "N22", 48), ("N22", "N23", 12), ("N23", "N26", 38),
    ("N26", "N27", 34), ("N20", "N21", 45), ("N21", "N24", 13),
    ("N21", "N25", 13), ("N24", "N27", 45), ("N25", "N28", 46),
    ("N28", "N27", 14), ("N27", "N29", 17), ("N29", "N30", 8),
    ("N30", "N31", 11),
    # --- Economía y Arquitectura
    ("N31", "N32", 13), ("N32", "E", 52), ("E", "N36", 75),
    ("N31", "N35", 167), ("N35", "N33", 45),
    ("N35", "N38", 15),           # ESTIMADA (sin número en la figura)
    ("N36", "N34", 21), ("N34", "N38", 23), ("N36", "N37", 23),
    ("N37", "A", 22), ("N38", "A", 23),
]

ARISTAS_ESTIMADAS = {
    frozenset(("N43", "N4")),
    frozenset(("N11", "N12")),
    frozenset(("N35", "N38")),
}
