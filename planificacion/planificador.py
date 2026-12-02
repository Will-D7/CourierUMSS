"""
Planificación secuencial de la misión (informe, capítulo 5).

La búsqueda (UCS) entrega la RUTA; el planificador la convierte en un PLAN de
acciones con precondición y efecto, intercalando las operaciones de entrega y
recogida con las secretarias de los decanatos.

Acciones del mensajero : inicio, desplazar, pasar, entregar, solicitar,
                         recoger, finalizar
Acciones de la secretaria: recibir, entregar_sobre, confirmar
"""
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set

from entorno.facultades import es_facultad, nombre_corto
from servicios.tiempo import calcular_tiempo


# --------------------------------------------------------------------------
# Modelo del problema
# --------------------------------------------------------------------------
@dataclass
class Mision:
    """origen + dos tareas (facultad, operación) en el orden de atención."""
    origen: str
    tareas: list                      # [(facultad, "entregar"|"recoger"), ...]

    @property
    def operaciones(self) -> Dict[str, str]:
        return dict(self.tareas)


@dataclass
class EstadoMundo:
    ubicacion: str
    pasos: int = 0
    pendientes: Dict[str, str] = field(default_factory=dict)   # fac -> operación
    completadas: Set[str] = field(default_factory=set)
    sobres_a_entregar: Set[str] = field(default_factory=set)   # lleva sobre para…
    sobres_recogidos: List[str] = field(default_factory=list)  # sobres que trae
    solicitud_en_curso: Optional[str] = None
    visitadas: Set[str] = field(default_factory=set)

    @classmethod
    def inicial(cls, mision: Mision):
        return cls(
            ubicacion=mision.origen,
            pendientes=dict(mision.tareas),
            sobres_a_entregar={f for f, op in mision.tareas if op == "entregar"},
            visitadas={mision.origen},
        )

    def objetivo_cumplido(self, mision: Mision) -> bool:
        return (not self.pendientes and self.ubicacion == mision.origen
                and self.pasos > 0)


@dataclass
class Accion:
    numero: int
    agente: str               # "Mensajero" o "Secretaria <Facultad>"
    tipo: str
    nodo: str
    texto: str
    precondicion: str = ""
    efecto: str = ""
    destino_nodo: Optional[str] = None     # para 'desplazar': nodo al que llega
    pasos: int = 0                         # pasos que consume (solo desplazar)
    pasos_acum: int = 0
    grupo: int = 0                         # agrupa acciones para el plan resumido
    fase: str = ""                         # ida1 / ida2 / retorno


# --------------------------------------------------------------------------
class Planificador:
    """Genera el plan secuencial y sabe comprobar/aplicar cada acción."""

    def generar_plan(self, ruta, mision: Mision, grafo) -> List[Accion]:
        ops = mision.operaciones
        d1, d2 = mision.tareas[0][0], mision.tareas[1][0]
        plan: List[Accion] = []
        acum = 0
        fase = "ida1"
        grupo = 0

        def nueva(**kw):
            a = Accion(numero=len(plan) + 1, pasos_acum=acum, grupo=grupo,
                       fase=fase, **kw)
            plan.append(a)
            return a

        nueva(agente="Mensajero", tipo="inicio", nodo=mision.origen,
              texto=f"Inicia la misión en {nombre_corto(mision.origen)}",
              precondicion="Misión recibida; dos operaciones pendientes",
              efecto="El mensajero está en la facultad de origen")

        for ant, nodo in zip(ruta, ruta[1:]):
            peso = grafo.peso(ant, nodo)
            acum += peso
            etiqueta = nombre_corto(nodo)
            nueva(agente="Mensajero", tipo="desplazar", nodo=ant,
                  destino_nodo=nodo, pasos=peso,
                  texto=f"Se desplaza {nombre_corto(ant)} → {etiqueta} "
                        f"({peso} pasos)",
                  precondicion="Existe camino hacia el siguiente nodo y se "
                               "cumplen las restricciones",
                  efecto="Cambia de ubicación y suma pasos")

            if nodo in ops:
                grupo += 1
                op = ops[nodo]
                fac = nombre_corto(nodo)
                sec = f"Secretaria {fac}"
                if op == "entregar":
                    nueva(agente="Mensajero", tipo="entregar", nodo=nodo,
                          texto=f"Entrega el sobre a la secretaria de {fac}",
                          precondicion="Está en la facultad destino y lleva "
                                       "el sobre a entregar",
                          efecto="Sobre en manos de la secretaria")
                    nueva(agente=sec, tipo="recibir", nodo=nodo,
                          texto="Recibe el sobre",
                          precondicion="Percibe solicitud 'entregar'",
                          efecto="Sobre guardado en el decanato")
                    nueva(agente=sec, tipo="confirmar", nodo=nodo,
                          texto="Confirma la recepción",
                          precondicion="Operación de recepción realizada",
                          efecto="El mensajero sabe que la operación terminó")
                else:
                    nueva(agente="Mensajero", tipo="solicitar", nodo=nodo,
                          texto=f"Solicita el sobre a la secretaria de {fac}",
                          precondicion="Está en la facultad destino",
                          efecto="La secretaria percibe una solicitud 'recoger'")
                    nueva(agente=sec, tipo="entregar_sobre", nodo=nodo,
                          texto="Entrega el sobre disponible",
                          precondicion="Percibe solicitud 'recoger' y el sobre "
                                       "está disponible",
                          efecto="Sobre en manos del mensajero")
                    nueva(agente=sec, tipo="confirmar", nodo=nodo,
                          texto="Confirma la entrega",
                          precondicion="Operación de entrega realizada",
                          efecto="El mensajero sabe que la operación terminó")
                    nueva(agente="Mensajero", tipo="recoger", nodo=nodo,
                          texto="Recoge el sobre",
                          precondicion="La secretaria confirmó la entrega",
                          efecto="Lleva el sobre consigo")
                fase = "ida2" if nodo == d1 else "retorno"
                grupo += 1
            elif es_facultad(nodo) and nodo != mision.origen:
                grupo += 1
                nueva(agente="Mensajero", tipo="pasar", nodo=nodo,
                      texto=f"Pasa por {etiqueta} sin realizar operaciones",
                      precondicion="Facultad no visitada antes",
                      efecto="Facultad marcada como visitada")
                grupo += 1

        grupo += 1
        nueva(agente="Mensajero", tipo="finalizar", nodo=mision.origen,
              texto=f"Regresa a {nombre_corto(mision.origen)}: misión "
                    "completada",
              precondicion="Las dos operaciones están completadas y está en "
                           "el origen",
              efecto="Objetivo cumplido")
        return plan

    # ----- ejecución simbólica (usada por el agente y por las pruebas)
    def precondicion_cumplida(self, accion: Accion, estado: EstadoMundo,
                              mision: Mision) -> bool:
        t = accion.tipo
        if t == "inicio":
            return estado.ubicacion == mision.origen
        if t == "desplazar":
            return estado.ubicacion == accion.nodo
        if t in ("pasar",):
            return estado.ubicacion == accion.nodo
        if t == "entregar":
            return (estado.ubicacion == accion.nodo
                    and accion.nodo in estado.sobres_a_entregar
                    and estado.pendientes.get(accion.nodo) == "entregar")
        if t == "solicitar":
            return (estado.ubicacion == accion.nodo
                    and estado.pendientes.get(accion.nodo) == "recoger")
        if t == "recoger":
            return (estado.ubicacion == accion.nodo
                    and estado.solicitud_en_curso == "confirmada")
        if t in ("recibir", "entregar_sobre", "confirmar"):
            return estado.ubicacion == accion.nodo
        if t == "finalizar":
            return not estado.pendientes and estado.ubicacion == mision.origen
        return False

    def aplicar(self, accion: Accion, estado: EstadoMundo):
        t = accion.tipo
        if t == "desplazar":
            estado.ubicacion = accion.destino_nodo
            estado.pasos += accion.pasos
            estado.visitadas.add(accion.destino_nodo)
        elif t == "entregar":
            estado.solicitud_en_curso = "entregar"
        elif t == "solicitar":
            estado.solicitud_en_curso = "recoger"
        elif t == "recibir":
            estado.sobres_a_entregar.discard(accion.nodo)
        elif t == "entregar_sobre":
            estado.sobres_recogidos.append(accion.nodo)
        elif t == "confirmar":
            if estado.solicitud_en_curso == "entregar":
                estado.pendientes.pop(accion.nodo, None)
                estado.completadas.add(accion.nodo)
                estado.solicitud_en_curso = None
            else:
                estado.solicitud_en_curso = "confirmada"
        elif t == "recoger":
            estado.pendientes.pop(accion.nodo, None)
            estado.completadas.add(accion.nodo)
            estado.solicitud_en_curso = None
        return estado

    def simular(self, plan, mision):
        """Ejecuta todo el plan comprobando cada precondición. Devuelve el
        estado final; lanza AssertionError si alguna precondición falla."""
        estado = EstadoMundo.inicial(mision)
        for accion in plan:
            if not self.precondicion_cumplida(accion, estado, mision):
                raise AssertionError(
                    f"Precondición no cumplida en la acción "
                    f"{accion.numero}: {accion.texto}")
            self.aplicar(accion, estado)
        return estado

    # ----- vista resumida (como el plan de 12 pasos del informe, 5.3)
    def resumir(self, plan: List[Accion]) -> list:
        """Agrupa los desplazamientos consecutivos en una sola fila."""
        filas, mov = [], []

        def cerrar():
            if not mov:
                return
            pasos = sum(a.pasos for a in mov)
            fin = mov[-1].destino_nodo
            ruta = [mov[0].nodo] + [a.destino_nodo for a in mov]
            via = [n for n in ruta[1:-1]]
            texto = f"Se desplaza hacia {nombre_corto(fin)}"
            if via:
                texto += f" (por {len(via)} nodo{'s' if len(via) > 1 else ''}" \
                         f" intermedio{'s' if len(via) > 1 else ''})"
            filas.append({"agente": "Mensajero", "texto": texto,
                          "pasos": pasos, "acum": mov[-1].pasos_acum,
                          "numeros": [a.numero for a in mov]})
            mov.clear()

        for a in plan:
            if a.tipo == "desplazar":
                mov.append(a)
                if es_facultad(a.destino_nodo):
                    cerrar()
            else:
                cerrar()
                filas.append({"agente": a.agente, "texto": a.texto, "pasos": 0,
                              "acum": a.pasos_acum, "numeros": [a.numero]})
        cerrar()
        return filas

    def tiempo(self, pasos):
        return calcular_tiempo(pasos)
