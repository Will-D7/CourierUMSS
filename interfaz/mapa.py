"""Lienzo interactivo del campus: grafo, ruta, mensajero y secretarias."""
import math
import tkinter as tk

from entorno.facultades import FACULTADES, es_facultad, nombre_corto
from interfaz.estilos import C

# Desplazamiento (dx, dy) de la etiqueta de cada facultad respecto a su nodo
_ETIQUETA = {"T": (0, 26, "center"), "H": (0, -36, "center"),
             "D": (-22, -7, "e"), "E": (-48, 26, "center"),
             "A": (46, 26, "center")}
_SEPARACION_PARALELA = 6      # px entre la ida y la vuelta sobre un mismo camino


class MapaCampus(tk.Canvas):
    def __init__(self, master, grafo, fuente, **kw):
        super().__init__(master, bg=C["mapa"], highlightthickness=0, **kw)
        self.grafo = grafo
        self.fuente = fuente
        self.escala, self.dx, self.dy = 1.0, 0.0, 0.0
        self.mostrar_pesos = True
        self.mostrar_ids = False

        self.origen = None
        self.destinos = {}          # facultad -> (orden, operación)
        self.ruta = []              # ruta principal (lista de nodos)
        self.alternativa = []       # ruta en vista previa (comparación)
        self.progreso = None        # (índice_segmento, fracción 0-1) o None
        self.entregados = set()     # facultades con operación completada
        self.burbujas = {}          # facultad -> texto
        self.pulso = None           # facultad destacada
        self.lleva_sobre = False
        self._arrastre = None
        self._vista_manual = False      # True tras hacer zoom o mover

        self.bind("<Configure>", self._al_redimensionar)
        self.bind("<ButtonPress-1>", self._inicio_arrastre)
        self.bind("<B1-Motion>", self._arrastrar)
        self.bind("<MouseWheel>", self._rueda)          # Windows / macOS
        self.bind("<Button-4>", lambda e: self._zoom(1.15, e.x, e.y))  # Linux
        self.bind("<Button-5>", lambda e: self._zoom(1 / 1.15, e.x, e.y))

    # ------------------------------------------------------------ vista
    def ajustar_vista(self):
        xs = [p[0] for p in self.grafo.posiciones.values()]
        ys = [p[1] for p in self.grafo.posiciones.values()]
        ancho, alto = max(self.winfo_width(), 200), max(self.winfo_height(), 200)
        margen_x, margen_y = 60, 56
        w, h = max(xs) - min(xs), max(ys) - min(ys)
        self.escala = min((ancho - 2 * margen_x) / w, (alto - 2 * margen_y) / h)
        self.dx = (ancho - w * self.escala) / 2 - min(xs) * self.escala
        self.dy = (alto - h * self.escala) / 2 - min(ys) * self.escala + 6
        self._vista_manual = False
        self.redibujar()

    def acercar(self):
        self._zoom(1.25, self.winfo_width() / 2, self.winfo_height() / 2)

    def alejar(self):
        self._zoom(0.8, self.winfo_width() / 2, self.winfo_height() / 2)

    def _zoom(self, factor, cx, cy):
        nueva = min(max(self.escala * factor, 0.3), 6)
        factor = nueva / self.escala
        self.dx = cx - (cx - self.dx) * factor
        self.dy = cy - (cy - self.dy) * factor
        self.escala = nueva
        self._vista_manual = True
        self.redibujar()

    def _rueda(self, e):
        self._zoom(1.15 if e.delta > 0 else 1 / 1.15, e.x, e.y)

    def _inicio_arrastre(self, e):
        self._arrastre = (e.x, e.y)

    def _arrastrar(self, e):
        if self._arrastre:
            self.dx += e.x - self._arrastre[0]
            self.dy += e.y - self._arrastre[1]
            self._arrastre = (e.x, e.y)
            self._vista_manual = True
            self.redibujar()

    def _al_redimensionar(self, _):
        if not self._vista_manual:
            self.ajustar_vista()
        else:
            self.redibujar()

    def p(self, nodo):
        x, y = self.grafo.posiciones[nodo]
        return x * self.escala + self.dx, y * self.escala + self.dy

    # --------------------------------------------------- API para la app
    def configurar_mision(self, origen, tareas):
        self.origen = origen
        self.destinos = {f: (i + 1, op) for i, (f, op) in enumerate(tareas)}
        self.redibujar()

    def limpiar_mision(self):
        self.origen, self.destinos = None, {}
        self.ruta, self.alternativa = [], []
        self.reiniciar_progreso()

    def reiniciar_progreso(self):
        self.progreso = None
        self.entregados.clear()
        self.burbujas.clear()
        self.pulso = None
        self.lleva_sobre = False
        self.redibujar()

    def fijar_ruta(self, ruta):
        self.ruta = list(ruta)
        self.redibujar()

    def fijar_alternativa(self, ruta):
        self.alternativa = list(ruta)
        self.redibujar()

    def fijar_progreso(self, indice, fraccion):
        self.progreso = (indice, fraccion)
        self._dibujar_ruta()
        self._dibujar_token()

    # ------------------------------------------------------------ dibujo
    def redibujar(self):
        self.delete("all")
        self._dibujar_aristas()
        self._dibujar_alternativa()
        self._dibujar_ruta()
        self._dibujar_pesos()
        self._dibujar_nodos()
        self._dibujar_token()
        self._dibujar_burbujas()
        self._subir_capas()
        self._dibujar_leyenda()

    def _radio(self, base):
        return base * min(max(self.escala / 0.8, 0.85), 1.7)

    def _dibujar_aristas(self):
        for a, b, peso in self.grafo.aristas():
            x1, y1 = self.p(a)
            x2, y2 = self.p(b)
            est = self.grafo.es_estimada(a, b)
            if est:
                self.create_line(x1, y1, x2, y2, fill=C["estimada"], width=2,
                                 dash=(5, 3))
            else:
                self.create_line(x1, y1, x2, y2, fill=C["arista"], width=2)

    def _dibujar_pesos(self):
        self.delete("pesos")
        if not self.mostrar_pesos:
            return
        for a, b, peso in self.grafo.aristas():
            x1, y1 = self.p(a)
            x2, y2 = self.p(b)
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            est = self.grafo.es_estimada(a, b)
            texto = f"{peso}*" if est else str(peso)
            t = self.create_text(mx, my, text=texto, tags="pesos",
                                 font=(self.fuente, 8, "bold" if est else ""),
                                 fill=C["estimada"] if est else C["peso"])
            x0, y0, xx, yy = self.bbox(t)
            r = self.create_rectangle(x0 - 1, y0, xx + 1, yy, tags="pesos",
                                      fill=C["peso_fondo"], outline="")
            self.tag_lower(r, t)

    # -- rutas ------------------------------------------------------------
    def _segmentos_con_desplazamiento(self, ruta):
        """Para cada tramo de la ruta, (x1,y1,x2,y2) en pantalla. Si un camino
        se recorre más de una vez, el 2º recorrido se dibuja paralelo."""
        usados = {}
        segs = []
        for a, b in zip(ruta, ruta[1:]):
            clave = frozenset((a, b))
            k = usados.get(clave, 0)
            usados[clave] = k + 1
            x1, y1 = self.p(a)
            x2, y2 = self.p(b)
            if k:
                dx, dy = x2 - x1, y2 - y1
                n = math.hypot(dx, dy) or 1
                ox, oy = -dy / n * _SEPARACION_PARALELA * k, \
                    dx / n * _SEPARACION_PARALELA * k
                x1, y1, x2, y2 = x1 + ox, y1 + oy, x2 + ox, y2 + oy
            segs.append((x1, y1, x2, y2))
        return segs

    def _dibujar_alternativa(self):
        self.delete("alt")
        if len(self.alternativa) < 2:
            return
        for x1, y1, x2, y2 in self._segmentos_con_desplazamiento(self.alternativa):
            self.create_line(x1, y1, x2, y2, fill=C["alternativa"], width=4,
                             dash=(8, 4), tags="alt")

    def _dibujar_ruta(self):
        self.delete("ruta")
        if len(self.ruta) < 2:
            return
        segs = self._segmentos_con_desplazamiento(self.ruta)
        hecho = None if self.progreso is None else self.progreso[0]
        for i, (x1, y1, x2, y2) in enumerate(segs):
            if hecho is None:                      # ruta estática completa
                color, ancho = C["ruta"], 4
            elif i < hecho:
                color, ancho = C["ruta"], 4
            elif i == hecho:
                f = self.progreso[1]
                mx, my = x1 + (x2 - x1) * f, y1 + (y2 - y1) * f
                self.create_line(mx, my, x2, y2, fill=C["ruta_pendiente"],
                                 width=3, tags="ruta")
                x2, y2 = mx, my
                color, ancho = C["ruta"], 4
            else:
                color, ancho = C["ruta_pendiente"], 3
            self.create_line(x1, y1, x2, y2, fill=color, width=ancho,
                             capstyle="round", tags="ruta",
                             arrow=tk.LAST if (hecho is None or i != hecho)
                             and (x2 - x1) ** 2 + (y2 - y1) ** 2 > 400 else None,
                             arrowshape=(9, 11, 4))
        self._subir_capas()

    def _subir_capas(self):
        """Nodos, mensajero y burbujas siempre por encima de las líneas."""
        for etiqueta in ("pesos", "nodos", "token", "burbuja"):
            if self.find_withtag(etiqueta):
                self.tag_raise(etiqueta)

    def _dibujar_nodos(self):
        antes = set(self.find_all())
        self._trazar_nodos()
        for item in set(self.find_all()) - antes:
            self.addtag_withtag("nodos", item)

    def _trazar_nodos(self):
        r_n = self._radio(5)
        for nodo, _ in self.grafo.posiciones.items():
            if es_facultad(nodo):
                continue
            x, y = self.p(nodo)
            self.create_oval(x - r_n, y - r_n, x + r_n, y + r_n,
                             fill=C["nodo"], outline=C["nodo_borde"])
            if self.mostrar_ids:
                self.create_text(x, y - r_n - 7, text=nodo,
                                 font=(self.fuente, 7), fill=C["texto_suave"])
        r_f = self._radio(13)
        for fac in FACULTADES:
            x, y = self.p(fac)
            if fac == self.origen:
                self.create_oval(x - r_f - 5, y - r_f - 5, x + r_f + 5,
                                 y + r_f + 5, outline=C["origen"], width=3)
            if fac in self.entregados:
                self.create_oval(x - r_f - 5, y - r_f - 5, x + r_f + 5,
                                 y + r_f + 5, outline=C["ok"], width=3)
            if fac == self.pulso:
                self.create_oval(x - r_f - 11, y - r_f - 11, x + r_f + 11,
                                 y + r_f + 11, outline=C["burbuja_borde"],
                                 width=3, dash=(3, 3))
            self.create_oval(x - r_f, y - r_f, x + r_f, y + r_f,
                             fill=C["facultad"], outline=C["facultad_borde"],
                             width=2)
            self.create_text(x, y, text=fac, fill="white",
                             font=(self.fuente, int(self._radio(10)), "bold"))
            ox, oy, ancla = _ETIQUETA[fac]
            oy = oy * min(max(self.escala / 0.8, 0.9), 1.4)
            self.create_text(x + ox, y + oy, text=nombre_corto(fac),
                             anchor=ancla if ancla != "center" else "center",
                             font=(self.fuente, 10, "bold"), fill=C["texto"])
            etiqueta = None
            if fac == self.origen:
                etiqueta = ("Origen", C["origen"])
            if fac in self.destinos:
                orden, op = self.destinos[fac]
                etiqueta = (f"{orden}º destino · {op.capitalize()}",
                            C["acento_osc"])
            if etiqueta:
                self.create_text(x + ox, y + oy + 14, text=etiqueta[0],
                                 anchor=ancla if ancla != "center" else "center",
                                 font=(self.fuente, 8, "bold"),
                                 fill=etiqueta[1])

    # -- mensajero, burbujas, leyenda ------------------------------------
    def _posicion_token(self):
        if self.progreso is None or len(self.ruta) < 2:
            return self.p(self.ruta[0]) if self.ruta else None
        segs = self._segmentos_con_desplazamiento(self.ruta)
        i, f = self.progreso
        if i >= len(segs):
            x1, y1, x2, y2 = segs[-1]
            return x2, y2
        x1, y1, x2, y2 = segs[i]
        return x1 + (x2 - x1) * f, y1 + (y2 - y1) * f

    def _dibujar_token(self):
        self.delete("token")
        if self.progreso is None:
            return
        pos = self._posicion_token()
        if not pos:
            return
        x, y = pos
        r = self._radio(10)
        self.create_oval(x - r - 3, y - r - 3, x + r + 3, y + r + 3,
                         fill="white", outline=C["token"], width=2,
                         tags="token")
        self.create_oval(x - r, y - r, x + r, y + r, fill=C["token"],
                         outline="", tags="token")
        self.create_text(x, y, text="M", fill="white",
                         font=(self.fuente, int(self._radio(9)), "bold"),
                         tags="token")
        if self.lleva_sobre:
            self.create_rectangle(x + r - 2, y - r - 9, x + r + 11, y - r + 1,
                                  fill="#fde68a", outline="#b45309", tags="token")
            self.create_line(x + r - 2, y - r - 9, x + r + 4.5, y - r - 4,
                             x + r + 11, y - r - 9, fill="#b45309", tags="token")

    def _dibujar_burbujas(self):
        for fac, texto in self.burbujas.items():
            x, y = self.p(fac)
            t = self.create_text(x, y - self._radio(13) - 40 if fac not in
                                 ("H", "D") else y + self._radio(13) + 40,
                                 text=texto, font=(self.fuente, 9, "bold"),
                                 fill=C["texto"], width=190, justify="center",
                                 tags="burbuja")
            x0, y0, x1, y1 = self.bbox(t)
            r = self.create_rectangle(x0 - 8, y0 - 5, x1 + 8, y1 + 5,
                                      fill=C["burbuja"],
                                      outline=C["burbuja_borde"], width=2,
                                      tags="burbuja")
            self.tag_lower(r, t)

    def _dibujar_leyenda(self):
        h = self.winfo_height()
        x, y = 14, h - 14
        items = [("oval", C["facultad"], "Decanato"),
                 ("oval", C["nodo"], "Intersección"),
                 ("line", C["ruta"], "Ruta"),
                 ("dash", C["estimada"], "Peso estimado (*)"),
                 ("dash", C["alternativa"], "Alternativa")]
        self.create_rectangle(8, h - 28 - 20 * (len(items) - 1) - 4, 150, h - 6,
                              fill="white", outline=C["borde"])
        for i, (tipo, color, texto) in enumerate(reversed(items)):
            yy = y - 20 * i - 6
            if tipo == "oval":
                self.create_oval(x, yy - 5, x + 11, yy + 6, fill=color,
                                 outline="")
            elif tipo == "line":
                self.create_line(x - 2, yy, x + 13, yy, fill=color, width=4)
            else:
                self.create_line(x - 2, yy, x + 13, yy, fill=color, width=3,
                                 dash=(4, 2))
            self.create_text(x + 22, yy, text=texto, anchor="w",
                             font=(self.fuente, 8), fill=C["texto"])
