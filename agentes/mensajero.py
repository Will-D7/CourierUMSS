"""
Agente MENSAJERO: AGENTE BASADO EN OBJETIVOS (informe, sección 3.1).

Ciclo del agente
    1. percibir   -> ubicación y estado de sus operaciones
    2. objetivo   -> completar las dos operaciones y volver al origen
    3. modelo     -> grafo ponderado del campus
    4. planificar -> búsqueda UCS + plan de acciones
    5. actuar     -> desplazarse, entregar y recoger con las secretarias
"""
from busqueda.ucs import mejor_ruta
from entorno.facultades import nombre_corto
from planificacion.planificador import EstadoMundo, Mision, Planificador


class AgenteMensajero:
    nombre = "Mensajero"

    def __init__(self, grafo, secretarias):
        self.grafo = grafo                  # modelo del entorno
        self.secretarias = secretarias
        self.planificador = Planificador()
        self.mision = None
        self.estado = None
        self.resultado = None               # ResultadoBusqueda
        self.plan = []

    # ---- 1-4: formular objetivo y planificar
    def planificar_mision(self, origen, tareas, optimizar_orden=False):
        """
        tareas: [(facultad1, op1), (facultad2, op2)] en el orden pedido.
        Devuelve (mision_efectiva, resultado, plan) o None si no hay ruta.
        """
        (f1, op1), (f2, op2) = tareas
        resultado = mejor_ruta(self.grafo, origen, f1, f2, optimizar_orden)
        if resultado is None:
            return None
        ops = {f1: op1, f2: op2}
        # Si el agente cambió el orden, la misión efectiva lo refleja.
        tareas_efectivas = [(resultado.destino1, ops[resultado.destino1]),
                            (resultado.destino2, ops[resultado.destino2])]
        self.mision = Mision(origen, tareas_efectivas)
        self.resultado = resultado
        self.plan = self.planificador.generar_plan(
            resultado.ruta, self.mision, self.grafo)
        self.reiniciar()
        return self.mision, resultado, self.plan

    def reiniciar(self):
        self.estado = EstadoMundo.inicial(self.mision)
        for s in self.secretarias.values():
            s.percibir(None)

    # ---- 5: actuar (un paso del plan por llamada)
    def ejecutar_accion(self, accion):
        """
        Aplica una acción del plan. Devuelve lista de eventos
        (agente, texto) para el registro de la interfaz.
        """
        if not self.planificador.precondicion_cumplida(
                accion, self.estado, self.mision):
            raise RuntimeError(f"Precondición no cumplida: {accion.texto}")
        eventos = []
        sec = self.secretarias.get(accion.nodo)

        if accion.tipo == "entregar":
            sec.percibir("entregar")
            eventos.append((self.nombre,
                            f"Llegué a {nombre_corto(accion.nodo)}: "
                            "entrego el sobre."))
        elif accion.tipo == "solicitar":
            sec.percibir("recoger")
            eventos.append((self.nombre,
                            f"Llegué a {nombre_corto(accion.nodo)}: "
                            "solicito el sobre."))
        elif accion.tipo in ("recibir", "entregar_sobre"):
            for tipo, texto in sec.actuar():
                if tipo == accion.tipo:
                    eventos.append((sec.nombre, texto))
        elif accion.tipo == "confirmar":
            eventos.append((sec.nombre, "Operación confirmada al mensajero."))
            sec.percibir(None)
        elif accion.tipo == "recoger":
            eventos.append((self.nombre, "Recojo el sobre y continúo."))
        elif accion.tipo == "pasar":
            eventos.append((self.nombre,
                            f"Paso por {nombre_corto(accion.nodo)} sin "
                            "operaciones."))
        elif accion.tipo == "inicio":
            eventos.append((self.nombre,
                            f"Objetivo: atender "
                            f"{nombre_corto(self.mision.tareas[0][0])} y "
                            f"{nombre_corto(self.mision.tareas[1][0])} y "
                            f"volver a {nombre_corto(self.mision.origen)}."))
        elif accion.tipo == "finalizar":
            eventos.append((self.nombre, "Misión completada."))

        self.planificador.aplicar(accion, self.estado)
        return eventos

    @property
    def objetivo_cumplido(self):
        return self.estado.objetivo_cumplido(self.mision)
