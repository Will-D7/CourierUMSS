"""Ventana principal: selección de la misión, resultados y animación."""
import tkinter as tk
from tkinter import ttk

from agentes.mensajero import AgenteMensajero
from agentes.secretaria import crear_secretarias
from busqueda.alternativas import alternativas_por_secuencia, texto_secuencia
from busqueda.restricciones import todas_cumplen, verificar_restricciones
from entorno.facultades import FACULTADES, es_facultad, nombre_corto
from entorno.grafo import crear_grafo
from interfaz.estilos import C, elegir_fuente
from interfaz.mapa import MapaCampus
from servicios.tiempo import (VELOCIDAD_PASOS_POR_MINUTO, calcular_tiempo,
                              formatear_tiempo)

INTERVALO_MS = 25                     # un "fotograma" de la animación
PAUSAS_MS = {"inicio": 500, "pasar": 450, "entregar": 700, "solicitar": 700,
             "recibir": 800, "entregar_sobre": 800, "confirmar": 700,
             "recoger": 650, "finalizar": 600}


def _opciones():
    return [f"{nombre_corto(c)}  ({c})" for c in FACULTADES]


def _codigo(texto):
    """'Derecho  (D)' -> 'D'"""
    return texto.rsplit("(", 1)[-1].rstrip(") ").strip() if texto else ""


def _texto_de(codigo):
    return f"{nombre_corto(codigo)}  ({codigo})"


class AplicacionCourier(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Courier UMSS · Mensajería inteligente del campus central")
        self.fuente = elegir_fuente(self)
        ancho = min(1480, self.winfo_screenwidth() - 40)
        alto = min(900, self.winfo_screenheight() - 80)
        self.geometry(f"{ancho}x{alto}+20+20")
        self.minsize(1100, 680)
        self.configure(bg=C["fondo"])

        self.grafo = crear_grafo()
        self.secretarias = crear_secretarias()
        self.mensajero = AgenteMensajero(self.grafo, self.secretarias)

        # estado de la animación
        self.estado_anim = "inactivo"      # inactivo | corriendo | pausado | fin
        self.indice = 0                    # siguiente acción del plan
        self.seg_actual = 0                # tramo de ruta en curso
        self.pasos_tramo = 0.0
        self._after = None
        self._fila_actual = None
        self._fila_de_accion = {}
        self._calculado = False

        self._estilos()
        self._construir_cabecera()
        self._construir_cuerpo()
        self._refrescar_opciones()
        self.after(150, self.calcular)     # muestra una misión de ejemplo

    # ====================================================== construcción
    def _estilos(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        f = self.fuente
        s.configure(".", font=(f, 10), background=C["panel"],
                    foreground=C["texto"])
        s.configure("Panel.TFrame", background=C["panel"])
        s.configure("Fondo.TFrame", background=C["fondo"])
        s.configure("Titulo.TLabel", font=(f, 11, "bold"),
                    background=C["panel"], foreground=C["texto"])
        s.configure("Suave.TLabel", foreground=C["texto_suave"],
                    background=C["panel"], font=(f, 9))
        s.configure("TLabel", background=C["panel"])
        s.configure("TCheckbutton", background=C["panel"], font=(f, 9))
        s.configure("TRadiobutton", background=C["panel"], font=(f, 9))
        s.configure("TCombobox", padding=4, fieldbackground="white",
                    background="#e8edf6", arrowsize=15)
        s.map("TCombobox", fieldbackground=[("readonly", "white")],
              selectbackground=[("readonly", "white")],
              selectforeground=[("readonly", C["texto"])])
        s.configure("Horizontal.TScale", background=C["panel"],
                    troughcolor="#d9e0ec")
        s.configure("Primario.TButton", font=(f, 10, "bold"),
                    background=C["acento"], foreground="white", padding=8,
                    borderwidth=0)
        s.map("Primario.TButton",
              background=[("active", C["acento_osc"]),
                          ("disabled", "#9db7ee")])
        s.configure("Sec.TButton", padding=6, background="#e8edf6",
                    foreground=C["texto"], borderwidth=0)
        s.map("Sec.TButton", background=[("active", "#d6dff0"),
                                         ("disabled", "#f1f4f9")],
              foreground=[("disabled", "#9aa5b8")])
        s.configure("Treeview", rowheight=24, font=(f, 9),
                    background="white", fieldbackground="white",
                    borderwidth=0)
        s.configure("Treeview.Heading", font=(f, 9, "bold"),
                    background="#e8edf6", foreground=C["texto"])
        s.configure("TNotebook", background=C["fondo"], borderwidth=0)
        s.configure("TNotebook.Tab", padding=(12, 6), font=(f, 9, "bold"),
                    background="#dfe5f0")
        s.map("TNotebook.Tab", background=[("selected", C["panel"])])

    def _construir_cabecera(self):
        cab = tk.Frame(self, bg=C["cabecera"])
        cab.pack(fill="x")
        tk.Label(cab, text="Courier UMSS", bg=C["cabecera"], fg="white",
                 font=(self.fuente, 17, "bold")).pack(side="left",
                                                      padx=(18, 10), pady=10)
        tk.Label(cab, text="Mensajería de sobres y paquetes · campus central",
                 bg=C["cabecera"], fg=C["cabecera_sub"],
                 font=(self.fuente, 10)).pack(side="left")
        tk.Label(cab, text="Mensajero: basado en objetivos   ·   "
                           "Secretarias: reactivo simple   ·   Búsqueda: UCS",
                 bg=C["cabecera"], fg=C["cabecera_sub"],
                 font=(self.fuente, 9)).pack(side="right", padx=18)

    def _construir_cuerpo(self):
        cuerpo = ttk.Frame(self, style="Fondo.TFrame")
        cuerpo.pack(fill="both", expand=True, padx=10, pady=10)
        cuerpo.columnconfigure(1, weight=1)
        cuerpo.rowconfigure(0, weight=1)

        izq = ttk.Frame(cuerpo, style="Panel.TFrame", padding=14)
        izq.grid(row=0, column=0, sticky="ns", padx=(0, 10))
        self._panel_mision(izq)

        derecha = ttk.PanedWindow(cuerpo, orient="vertical")
        derecha.grid(row=0, column=1, sticky="nsew")
        centro = ttk.Frame(derecha, style="Panel.TFrame")
        self._panel_mapa(centro)
        abajo = ttk.Frame(derecha, style="Fondo.TFrame")
        self._panel_resultados(abajo)
        derecha.add(centro, weight=5)
        derecha.add(abajo, weight=3)
        self._paned = derecha
        self.after(120, self._ajustar_division)

        self.estado = tk.StringVar(value="Listo.")
        tk.Label(self, textvariable=self.estado, anchor="w", bg=C["cabecera"],
                 fg="white", font=(self.fuente, 9), padx=14, pady=4
                 ).pack(fill="x", side="bottom")

    def _ajustar_division(self):
        """Reparte la altura: ~64 % para el mapa y el resto para las pestañas."""
        alto = self._paned.winfo_height()
        if alto > 50:
            self._paned.sashpos(0, int(alto * 0.64))

    # ---- panel izquierdo: misión y controles
    def _panel_mision(self, p):
        ttk.Label(p, text="Misión", style="Titulo.TLabel").pack(anchor="w")
        ttk.Label(p, text="Elija el origen y dos facultades distintas.",
                  style="Suave.TLabel").pack(anchor="w", pady=(0, 8))

        self.var_origen = tk.StringVar(value=_texto_de("T"))
        self.var_d1 = tk.StringVar(value=_texto_de("D"))
        self.var_d2 = tk.StringVar(value=_texto_de("E"))
        self.var_op1 = tk.StringVar(value="entregar")
        self.var_op2 = tk.StringVar(value="recoger")

        ttk.Label(p, text="Facultad de origen").pack(anchor="w")
        self.cb_origen = ttk.Combobox(p, textvariable=self.var_origen,
                                      state="readonly", width=27)
        self.cb_origen.pack(fill="x", pady=(2, 10))

        for n, var, op in ((1, self.var_d1, self.var_op1),
                           (2, self.var_d2, self.var_op2)):
            ttk.Label(p, text=f"{n}er destino" if n == 1 else f"{n}º destino"
                      ).pack(anchor="w")
            cb = ttk.Combobox(p, textvariable=var, state="readonly", width=27)
            cb.pack(fill="x", pady=(2, 3))
            setattr(self, f"cb_d{n}", cb)
            fila = ttk.Frame(p, style="Panel.TFrame")
            fila.pack(anchor="w", pady=(0, 10))
            ttk.Radiobutton(fila, text="Entregar sobre", value="entregar",
                            variable=op, command=self._invalidar
                            ).pack(side="left", padx=(0, 12))
            ttk.Radiobutton(fila, text="Recoger sobre", value="recoger",
                            variable=op, command=self._invalidar
                            ).pack(side="left")

        for cb in (self.cb_origen, self.cb_d1, self.cb_d2):
            cb.bind("<<ComboboxSelected>>", self._al_cambiar_facultad)

        self.var_orden = tk.BooleanVar(value=False)
        ttk.Checkbutton(p, text="Dejar que el agente elija el orden de visita",
                        variable=self.var_orden, command=self._invalidar
                        ).pack(anchor="w", pady=(0, 10))

        self.btn_calcular = ttk.Button(p, text="Calcular ruta más corta",
                                       style="Primario.TButton",
                                       command=self.calcular)
        self.btn_calcular.pack(fill="x")

        fila = ttk.Frame(p, style="Panel.TFrame")
        fila.pack(fill="x", pady=(8, 0))
        self.btn_animar = ttk.Button(fila, text="▶ Animar", style="Sec.TButton",
                                     command=self.alternar_animacion,
                                     state="disabled")
        self.btn_animar.pack(side="left", expand=True, fill="x", padx=(0, 4))
        self.btn_reiniciar = ttk.Button(fila, text="⟲ Reiniciar",
                                        style="Sec.TButton",
                                        command=self.reiniciar_animacion,
                                        state="disabled")
        self.btn_reiniciar.pack(side="left", expand=True, fill="x", padx=4)
        self.btn_final = ttk.Button(fila, text="⏭ Final", style="Sec.TButton",
                                    command=self.saltar_al_final,
                                    state="disabled")
        self.btn_final.pack(side="left", expand=True, fill="x", padx=(4, 0))

        fila = ttk.Frame(p, style="Panel.TFrame")
        fila.pack(fill="x", pady=(10, 0))
        ttk.Label(fila, text="Velocidad", style="Suave.TLabel").pack(side="left")
        self.var_vel = tk.DoubleVar(value=3)
        ttk.Scale(fila, from_=1, to=10, variable=self.var_vel
                  ).pack(side="left", fill="x", expand=True, padx=8)

        ttk.Separator(p).pack(fill="x", pady=12)

        ttk.Label(p, text="Resultado", style="Titulo.TLabel").pack(anchor="w")
        self.lbl_ruta = tk.Label(p, text="—", justify="left", anchor="w",
                                 wraplength=270, bg=C["panel"],
                                 fg=C["texto"], font=(self.fuente, 9))
        self.lbl_ruta.pack(fill="x", pady=(4, 8))

        tarjetas = ttk.Frame(p, style="Panel.TFrame")
        tarjetas.pack(fill="x")
        tarjetas.columnconfigure((0, 1), weight=1)
        self.var_pasos = tk.StringVar(value="—")
        self.var_tiempo = tk.StringVar(value="—")
        self._tarjeta(tarjetas, 0, "Pasos totales", self.var_pasos)
        self._tarjeta(tarjetas, 1, "Tiempo estimado", self.var_tiempo)
        self.var_detalle = tk.StringVar(value="")
        tk.Label(p, textvariable=self.var_detalle, bg=C["panel"],
                 fg=C["texto_suave"], font=(self.fuente, 9), justify="left",
                 anchor="w", wraplength=270).pack(fill="x", pady=(8, 0))

        ttk.Separator(p).pack(fill="x", pady=12)
        ttk.Label(p, text="Vista", style="Titulo.TLabel").pack(anchor="w")
        self.var_pesos = tk.BooleanVar(value=True)
        self.var_ids = tk.BooleanVar(value=False)
        ttk.Checkbutton(p, text="Mostrar pesos (pasos)", variable=self.var_pesos,
                        command=self._cambiar_vista).pack(anchor="w", pady=(4, 0))
        ttk.Checkbutton(p, text="Mostrar nombres de nodos (N1…)",
                        variable=self.var_ids, command=self._cambiar_vista
                        ).pack(anchor="w")

    def _tarjeta(self, padre, col, titulo, var):
        t = tk.Frame(padre, bg="#f1f5fb", highlightbackground=C["borde"],
                     highlightthickness=1)
        t.grid(row=0, column=col, sticky="ew", padx=(0, 4) if col == 0 else (4, 0))
        tk.Label(t, text=titulo, bg="#f1f5fb", fg=C["texto_suave"],
                 font=(self.fuente, 8)).pack(anchor="w", padx=8, pady=(6, 0))
        tk.Label(t, textvariable=var, bg="#f1f5fb", fg=C["texto"],
                 font=(self.fuente, 13, "bold")).pack(anchor="w", padx=8,
                                                      pady=(0, 6))

    # ---- centro: mapa
    def _panel_mapa(self, p):
        barra = ttk.Frame(p, style="Panel.TFrame", padding=(10, 8))
        barra.pack(fill="x")
        ttk.Label(barra, text="Mapa del campus (grafo ponderado)",
                  style="Titulo.TLabel").pack(side="left")
        for texto, cmd in (("Ajustar", lambda: self.mapa.ajustar_vista()),
                           ("−", lambda: self.mapa.alejar()),
                           ("+", lambda: self.mapa.acercar())):
            ttk.Button(barra, text=texto, style="Sec.TButton", width=7 if
                       len(texto) > 1 else 3, command=cmd
                       ).pack(side="right", padx=2)
        ttk.Label(barra, text="rueda = zoom · arrastrar = mover",
                  style="Suave.TLabel").pack(side="right", padx=10)
        self.mapa = MapaCampus(p, self.grafo, self.fuente)
        self.mapa.pack(fill="both", expand=True)
        self.var_reloj = tk.StringVar(value="")
        tk.Label(p, textvariable=self.var_reloj, bg=C["panel"],
                 fg=C["texto"], font=(self.fuente, 10, "bold"), anchor="w",
                 padx=12, pady=6).pack(fill="x")

    # ---- derecha: pestañas
    def _panel_resultados(self, p):
        nb = ttk.Notebook(p)
        nb.pack(fill="both", expand=True, pady=(8, 0))
        self.nb = nb

        # Plan
        f_plan = ttk.Frame(nb, style="Panel.TFrame", padding=6)
        nb.add(f_plan, text="Plan")
        self.var_detallado = tk.BooleanVar(value=False)
        ttk.Checkbutton(f_plan, text="Detalle por nodo (una fila por tramo)",
                        variable=self.var_detallado,
                        command=self._poblar_plan).pack(anchor="w", pady=(0, 4))
        self.tv_plan = self._tabla(f_plan, ("n", "agente", "accion", "pasos",
                                            "acum"),
                                   ("#", "Agente", "Acción", "Pasos", "Acum."),
                                   (36, 130, 420, 60, 60))
        self.tv_plan.tag_configure("actual", background="#fde7ec")
        self.tv_plan.tag_configure("hecha", foreground="#94a3b8")
        self.tv_plan.tag_configure("sec", foreground=C["agente_secretaria"])

        # Agentes
        f_ag = ttk.Frame(nb, style="Panel.TFrame", padding=6)
        nb.add(f_ag, text="Agentes")
        self.txt_log = tk.Text(f_ag, wrap="word", font=(self.fuente, 9),
                               bg="white", relief="flat", state="disabled",
                               padx=6, pady=6)
        self.txt_log.pack(fill="both", expand=True)
        self.txt_log.tag_configure("mensajero", foreground=C["agente_mensajero"],
                                   font=(self.fuente, 9, "bold"))
        self.txt_log.tag_configure("secretaria",
                                   foreground=C["agente_secretaria"],
                                   font=(self.fuente, 9, "bold"))
        self.txt_log.tag_configure("sistema", foreground=C["texto_suave"])

        # Restricciones
        f_res = ttk.Frame(nb, style="Panel.TFrame", padding=6)
        nb.add(f_res, text="Restricciones")
        self.tv_res = self._tabla(f_res, ("id", "ok", "texto", "detalle"),
                                  ("Regla", "", "Descripción", "Detalle"),
                                  (60, 30, 400, 420))
        self.tv_res.tag_configure("bien", foreground=C["ok"])
        self.tv_res.tag_configure("mal", foreground=C["error"])
        self.lbl_res = ttk.Label(f_res, text="", style="Suave.TLabel",
                                 wraplength=900)
        self.lbl_res.pack(anchor="w", pady=(6, 0))

        # Comparación
        f_cmp = ttk.Frame(nb, style="Panel.TFrame", padding=6)
        nb.add(f_cmp, text="Comparación")
        self.lbl_cmp = tk.Label(f_cmp, text="", justify="left", anchor="w",
                                bg=C["panel"], fg=C["texto"], wraplength=900,
                                font=(self.fuente, 9))
        self.lbl_cmp.pack(fill="x", pady=(0, 6))
        self.tv_cmp = self._tabla(f_cmp, ("n", "tipo", "pasos", "tiempo", "dif"),
                                  ("#", "Orden de facultades", "Pasos", "Tiempo", "Δ pasos"),
                                  (36, 470, 70, 100, 70))
        self.tv_cmp.tag_configure("optima", background="#e6f6ec")
        self.tv_cmp.bind("<<TreeviewSelect>>", self._al_elegir_alternativa)
        ttk.Label(f_cmp, text="Seleccione una fila para ver esa ruta en el "
                  "mapa (línea violeta punteada).", style="Suave.TLabel"
                  ).pack(anchor="w", pady=(6, 0))
        self._rutas_cmp = []

        # Búsqueda
        f_bus = ttk.Frame(nb, style="Panel.TFrame", padding=6)
        nb.add(f_bus, text="Búsqueda UCS")
        self.txt_ucs = tk.Text(f_bus, wrap="none", font=("Courier New", 9),
                               bg="white", relief="flat", state="disabled",
                               padx=6, pady=6)
        self.txt_ucs.pack(fill="both", expand=True)

    def _tabla(self, padre, cols, titulos, anchos):
        marco = ttk.Frame(padre, style="Panel.TFrame")
        marco.pack(fill="both", expand=True)
        tv = ttk.Treeview(marco, columns=cols, show="headings",
                          selectmode="browse")
        for c, t, a in zip(cols, titulos, anchos):
            tv.heading(c, text=t)
            tv.column(c, width=a, anchor="w" if c in ("agente", "accion",
                                                      "texto", "detalle",
                                                      "tipo") else "center")
        sb = ttk.Scrollbar(marco, orient="vertical", command=tv.yview)
        tv.configure(yscrollcommand=sb.set)
        tv.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        return tv

    # ====================================================== lógica de UI
    def _refrescar_opciones(self):
        """Cada lista solo ofrece las facultades que aún no se eligieron."""
        sel = [_codigo(v.get()) for v in
               (self.var_origen, self.var_d1, self.var_d2)]
        for cb, var, mia in ((self.cb_origen, self.var_origen, sel[0]),
                             (self.cb_d1, self.var_d1, sel[1]),
                             (self.cb_d2, self.var_d2, sel[2])):
            otras = {s for s in sel if s and s != mia}
            cb["values"] = [t for t in _opciones() if _codigo(t) not in otras]

    def _al_cambiar_facultad(self, _=None):
        self._refrescar_opciones()
        self._invalidar()

    def _cambiar_vista(self):
        self.mapa.mostrar_pesos = self.var_pesos.get()
        self.mapa.mostrar_ids = self.var_ids.get()
        self.mapa.redibujar()

    def _invalidar(self, *_):
        """Se cambió la misión: los resultados dejan de ser válidos."""
        if not self._calculado:
            return
        self._detener()
        self._calculado = False
        self.estado_anim = "inactivo"
        self.mapa.limpiar_mision()
        self.mapa.configurar_mision(_codigo(self.var_origen.get()), [
            (_codigo(self.var_d1.get()), self.var_op1.get()),
            (_codigo(self.var_d2.get()), self.var_op2.get())])
        self._limpiar_resultados()
        for b in (self.btn_animar, self.btn_reiniciar, self.btn_final):
            b.state(["disabled"])
        self.estado.set("La misión cambió: pulse «Calcular ruta más corta».")

    def _limpiar_resultados(self):
        self.lbl_ruta.config(text="—")
        self.var_pasos.set("—")
        self.var_tiempo.set("—")
        self.var_detalle.set("")
        self.var_reloj.set("")
        for tv in (self.tv_plan, self.tv_res, self.tv_cmp):
            tv.delete(*tv.get_children())
        for t in (self.txt_log, self.txt_ucs):
            t.config(state="normal")
            t.delete("1.0", "end")
            t.config(state="disabled")
        self.lbl_cmp.config(text="")
        self.lbl_res.config(text="")

    # ====================================================== cálculo
    def calcular(self):
        self._detener()
        origen = _codigo(self.var_origen.get())
        f1, f2 = _codigo(self.var_d1.get()), _codigo(self.var_d2.get())
        if not (origen and f1 and f2):
            self.estado.set("Elija el origen y los dos destinos.")
            return
        tareas = [(f1, self.var_op1.get()), (f2, self.var_op2.get())]
        self.mapa.limpiar_mision()
        self._limpiar_resultados()
        try:
            salida = self.mensajero.planificar_mision(
                origen, tareas, self.var_orden.get())
        except ValueError as e:
            self.estado.set(str(e))
            return
        if salida is None:
            self.estado.set("No existe un recorrido que cumpla las "
                            "restricciones.")
            return
        mision, res, plan = salida
        self.mapa.configurar_mision(origen, mision.tareas)
        self.mapa.fijar_ruta(res.ruta)
        self._calculado = True
        self._mostrar_resultado(mision, res, tareas)
        self._poblar_plan()
        self._poblar_restricciones(mision, res)
        self._poblar_comparacion(mision, res)
        self._poblar_ucs(res)
        self._log("sistema", f"Misión recibida. {self._texto_mision(mision)}")
        self._log("sistema", f"Búsqueda UCS: ruta de {res.costo} pasos "
                             f"({res.expandidos} estados expandidos).")
        for b in (self.btn_animar, self.btn_reiniciar, self.btn_final):
            b.state(["!disabled"])
        self.btn_animar.config(text="▶ Animar")
        self.estado_anim = "inactivo"
        self.indice = self.seg_actual = 0
        self.var_reloj.set(f"Pasos 0 / {res.costo}   ·   Tiempo 0 min 00 s / "
                           f"{formatear_tiempo(res.costo)}")
        self.estado.set(f"Ruta calculada: {res.costo} pasos, "
                        f"{formatear_tiempo(res.costo)}. Pulse «Animar» para "
                        "ver al mensajero en acción.")

    def _texto_mision(self, mision):
        (a, oa), (b, ob) = mision.tareas
        return (f"Origen {nombre_corto(mision.origen)}; {oa} en "
                f"{nombre_corto(a)}, {ob} en {nombre_corto(b)}; volver al "
                "origen.")

    def _mostrar_resultado(self, mision, res, pedido):
        nombres = [nombre_corto(n) for n in res.ruta if es_facultad(n)]
        secuencia = " → ".join(nombres)
        self.lbl_ruta.config(text=secuencia)
        self.var_pasos.set(f"{res.costo}")
        self.var_tiempo.set(formatear_tiempo(res.costo))
        orden_cambiado = [f for f, _ in mision.tareas] != [f for f, _ in pedido]
        detalle = (f"{len(res.ruta) - 1} tramos · "
                   f"{calcular_tiempo(res.costo):.2f} min "
                   f"(T = {res.costo} / {VELOCIDAD_PASOS_POR_MINUTO})")
        if orden_cambiado:
            detalle += "\nEl agente invirtió el orden de visita porque " \
                       "resulta más corto."
        if any(self.grafo.es_estimada(a, b)
               for a, b in zip(res.ruta, res.ruta[1:])):
            detalle += "\n* La ruta usa una arista con peso estimado."
        self.var_detalle.set(detalle)

    def _poblar_plan(self):
        if not self.mensajero.plan:
            return
        tv = self.tv_plan
        tv.delete(*tv.get_children())
        self._fila_de_accion = {}
        if self.var_detallado.get():
            filas = [{"agente": a.agente, "texto": a.texto, "pasos": a.pasos,
                      "acum": a.pasos_acum, "numeros": [a.numero]}
                     for a in self.mensajero.plan]
        else:
            filas = self.mensajero.planificador.resumir(self.mensajero.plan)
        for i, f in enumerate(filas, 1):
            iid = tv.insert("", "end", values=(
                i, f["agente"], f["texto"], f["pasos"] or "", f["acum"]),
                tags=("sec",) if f["agente"] != "Mensajero" else ())
            for n in f["numeros"]:
                self._fila_de_accion[n] = iid
        self._fila_actual = None
        self._marcar_progreso_plan()

    def _marcar_progreso_plan(self):
        """Pinta de gris lo hecho y resalta la fila en curso."""
        if not self._fila_de_accion:
            return
        plan = self.mensajero.plan
        if self.indice >= len(plan):
            actual = None
        else:
            actual = self._fila_de_accion[plan[self.indice].numero]
        if actual == self._fila_actual and self.estado_anim == "corriendo":
            return
        self._fila_actual = actual
        hecho = True if self.estado_anim == "inactivo" and self.indice == 0 \
            else False
        marcar_hecha = True
        for iid in self.tv_plan.get_children():
            tags = [t for t in self.tv_plan.item(iid, "tags")
                    if t not in ("actual", "hecha")]
            if iid == actual:
                tags.append("actual")
                marcar_hecha = False
            elif marcar_hecha and not hecho:
                tags.append("hecha")
            self.tv_plan.item(iid, tags=tags)
        if actual:
            self.tv_plan.see(actual)

    def _poblar_restricciones(self, mision, res):
        d1, d2 = mision.tareas[0][0], mision.tareas[1][0]
        r = verificar_restricciones(self.grafo, res.ruta, mision.origen,
                                    d1, d2, costo_optimo=res.costo)
        for fila in r:
            self.tv_res.insert("", "end", values=(
                fila["id"], "✔" if fila["cumple"] else "✘", fila["texto"],
                fila["detalle"]), tags=("bien" if fila["cumple"] else "mal",))
        self.lbl_res.config(
            text="Todas las restricciones se cumplen." if todas_cumplen(r)
            else "¡Hay restricciones incumplidas!")

    def _poblar_comparacion(self, mision, res):
        d1, d2 = mision.tareas[0][0], mision.tareas[1][0]
        alt = alternativas_por_secuencia(self.grafo, mision.origen, d1, d2)
        # la fila 0 es siempre el resultado de la UCS; no se repite su orden
        seq_ucs = [n for n in res.ruta if es_facultad(n)]
        otras = [x for x in alt if x["secuencia"] != seq_ucs]
        self._rutas_cmp = [(res.ruta, res.costo)] + [
            (x["ruta"], x["costo"]) for x in otras]
        tv = self.tv_cmp
        tv.delete(*tv.get_children())
        nombres = ["Óptima (UCS): " + texto_secuencia(
            [n for n in res.ruta if es_facultad(n)])] + [
            texto_secuencia(x["secuencia"]) for x in otras]
        for i, ((ruta, costo), nombre) in enumerate(zip(self._rutas_cmp,
                                                         nombres)):
            tv.insert("", "end", iid=str(i), values=(
                i, nombre, costo, formatear_tiempo(costo),
                "—" if i == 0 else f"+{costo - res.costo}"),
                tags=("optima",) if i == 0 else ())
        if alt:
            peor = alt[-1]["costo"]
            self.lbl_cmp.config(text=(
                f"Menor costo: {res.costo} pasos ({formatear_tiempo(res.costo)}).  "
                f"Mayor costo: {peor} pasos ({formatear_tiempo(peor)}).  "
                f"Diferencia: {peor - res.costo} pasos "
                f"({calcular_tiempo(peor - res.costo):.1f} min más).\n"
                f"Se comparan los {len(alt)} órdenes de facultades válidos; "
                "para cada uno se usa el camino más corto entre facultades."))
        else:
            self.lbl_cmp.config(text="No hay alternativas válidas.")

    def _al_elegir_alternativa(self, _=None):
        sel = self.tv_cmp.selection()
        if not sel:
            return
        i = int(sel[0])
        self.mapa.fijar_alternativa([] if i == 0 else self._rutas_cmp[i][0])

    def _poblar_ucs(self, res):
        t = self.txt_ucs
        t.config(state="normal")
        t.insert("end", "Búsqueda de costo uniforme: g(n') = g(n) + c(n,n')\n"
                        "Se extrae siempre el estado de menor costo acumulado.\n"
                        "Estado = (nodo, facultades visitadas, etapa)\n"
                        "etapa 0: falta 1er destino · 1: falta 2º · "
                        "2: falta volver\n\n")
        t.insert("end", f"{'#':>3} {'nodo':<5} {'g(n)':>5} {'et':>2}   "
                        "cola de prioridad (g, nodo)\n")
        for i, paso in enumerate(res.traza, 1):
            cola = "  ".join(f"({c},{n})" for c, n in paso["cola"])
            t.insert("end", f"{i:>3} {paso['nodo']:<5} {paso['costo']:>5} "
                            f"{paso['etapa']:>2}   {cola}\n")
        t.insert("end", f"\n… {res.expandidos} estados expandidos en total.\n"
                        f"Solución: {res.costo} pasos.")
        t.config(state="disabled")

    def _log(self, quien, texto):
        t = self.txt_log
        t.config(state="normal")
        if quien == "sistema":
            t.insert("end", f"{texto}\n\n", "sistema")
        else:
            etiqueta = "mensajero" if quien == "Mensajero" else "secretaria"
            t.insert("end", f"{quien}: ", etiqueta)
            t.insert("end", f"{texto}\n")
        t.see("end")
        t.config(state="disabled")

    # ====================================================== animación
    def alternar_animacion(self):
        if not self._calculado:
            return
        if self.estado_anim == "corriendo":
            self.estado_anim = "pausado"
            self.btn_animar.config(text="▶ Continuar")
            self.estado.set("Animación en pausa.")
            return
        if self.estado_anim == "fin":
            self.reiniciar_animacion()
        if self.estado_anim == "inactivo":
            self.mensajero.reiniciar()
            self.mapa.reiniciar_progreso()
            self.mapa.fijar_progreso(0, 0.0)
            self.indice = self.seg_actual = 0
            self.pasos_tramo = 0.0
            self._limpiar_log_ejecucion()
        self.estado_anim = "corriendo"
        self.btn_animar.config(text="⏸ Pausar")
        self.estado.set("Mensajero en ruta…")
        self._programar(INTERVALO_MS)

    def _limpiar_log_ejecucion(self):
        self.txt_log.config(state="normal")
        self.txt_log.delete("1.0", "end")
        self.txt_log.config(state="disabled")
        self._log("sistema", "Inicio de la ejecución del plan.")

    def _programar(self, ms):
        self._after = self.after(ms, self._tick)

    def _detener(self):
        if self._after is not None:
            self.after_cancel(self._after)
            self._after = None

    def reiniciar_animacion(self):
        if not self._calculado:
            return
        self._detener()
        self.estado_anim = "inactivo"
        self.indice = self.seg_actual = 0
        self.pasos_tramo = 0.0
        self.mensajero.reiniciar()
        self.mapa.reiniciar_progreso()
        self.mapa.fijar_ruta(self.mensajero.resultado.ruta)
        self.btn_animar.config(text="▶ Animar")
        res = self.mensajero.resultado
        self.var_reloj.set(f"Pasos 0 / {res.costo}   ·   Tiempo 0 min 00 s / "
                           f"{formatear_tiempo(res.costo)}")
        self._fila_actual = None
        self._poblar_plan()
        self.estado.set("Animación reiniciada.")

    def saltar_al_final(self):
        if not self._calculado:
            return
        self._detener()
        if self.estado_anim in ("inactivo", "fin"):
            self.mensajero.reiniciar()
            self.mapa.reiniciar_progreso()
            self.indice = self.seg_actual = 0
            self._limpiar_log_ejecucion()
        plan = self.mensajero.plan
        while self.indice < len(plan):
            self._ejecutar_discreta_o_tramo(plan[self.indice], instantaneo=True)
        self._terminar()

    def _tick(self):
        self._after = None
        if self.estado_anim != "corriendo":
            return
        plan = self.mensajero.plan
        if self.indice >= len(plan):
            self._terminar()
            return
        accion = plan[self.indice]
        self._marcar_progreso_plan()

        if accion.tipo == "desplazar":
            avance = 1.5 * self.var_vel.get()
            self.pasos_tramo += avance
            if self.pasos_tramo >= accion.pasos:
                self._ejecutar_discreta_o_tramo(accion)
            else:
                self.mapa.fijar_progreso(self.seg_actual,
                                         self.pasos_tramo / accion.pasos)
                self._actualizar_reloj(accion.pasos_acum - accion.pasos +
                                       self.pasos_tramo)
            self._programar(INTERVALO_MS)
        else:
            self._ejecutar_discreta_o_tramo(accion)
            pausa = PAUSAS_MS.get(accion.tipo, 500) / (self.var_vel.get() / 3)
            if self.indice >= len(plan):
                self._terminar()
            else:
                self._programar(int(pausa))

    def _ejecutar_discreta_o_tramo(self, accion, instantaneo=False):
        """Aplica la acción en el agente y actualiza mapa/registro."""
        eventos = self.mensajero.ejecutar_accion(accion)
        self.indice += 1
        if accion.tipo == "desplazar":
            self.seg_actual += 1
            self.pasos_tramo = 0.0
            self.mapa.fijar_progreso(self.seg_actual, 0.0)
            self._actualizar_reloj(accion.pasos_acum)
        else:
            self._actualizar_reloj(accion.pasos_acum)
            for quien, texto in eventos:
                self._log(quien, texto)
            self._efectos_en_mapa(accion, eventos, instantaneo)
        self._marcar_progreso_plan()

    def _efectos_en_mapa(self, accion, eventos, instantaneo):
        m = self.mapa
        m.burbujas.clear()
        m.pulso = None
        if accion.tipo in ("recibir", "entregar_sobre", "confirmar"):
            m.pulso = accion.nodo
            if eventos and not instantaneo:
                m.burbujas[accion.nodo] = f"{eventos[0][0]}:\n{eventos[0][1]}"
        if accion.tipo == "entregar" or accion.tipo == "solicitar":
            m.pulso = accion.nodo
        if accion.tipo == "confirmar":
            op = self.mensajero.mision.operaciones.get(accion.nodo)
            if op == "entregar":
                m.entregados.add(accion.nodo)
                m.lleva_sobre = bool(self.mensajero.estado.sobres_a_entregar) \
                    or bool(self.mensajero.estado.sobres_recogidos)
        if accion.tipo == "recoger":
            m.entregados.add(accion.nodo)
            m.lleva_sobre = True
        if accion.tipo == "inicio":
            m.lleva_sobre = bool(self.mensajero.estado.sobres_a_entregar)
        if accion.tipo in ("pasar", "finalizar"):
            m.pulso = accion.nodo if accion.tipo == "pasar" else None
        m.redibujar()

    def _actualizar_reloj(self, pasos):
        res = self.mensajero.resultado
        self.var_reloj.set(
            f"Pasos {int(pasos)} / {res.costo}   ·   Tiempo "
            f"{formatear_tiempo(int(pasos))} / {formatear_tiempo(res.costo)}")

    def _terminar(self):
        self._detener()
        self.estado_anim = "fin"
        res = self.mensajero.resultado
        self.mapa.burbujas.clear()
        self.mapa.pulso = None
        self.mapa.fijar_progreso(self.seg_actual, 0.0)
        self.mapa.redibujar()
        self._actualizar_reloj(res.costo)
        self.btn_animar.config(text="▶ Repetir")
        ok = self.mensajero.objetivo_cumplido
        self._log("sistema", "Objetivo cumplido: dos operaciones realizadas y "
                             "de regreso en el origen." if ok else
                             "La misión terminó sin cumplir el objetivo.")
        self.estado.set(f"Misión completada: {res.costo} pasos en "
                        f"{formatear_tiempo(res.costo)}." if ok else
                        "Error: objetivo no cumplido.")
        self._marcar_progreso_plan()


def iniciar():
    app = AplicacionCourier()
    app.mainloop()
