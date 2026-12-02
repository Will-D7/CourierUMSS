"""
Agente SECRETARIA del decano: AGENTE REACTIVO SIMPLE.

Decide únicamente con la percepción actual mediante reglas condición-acción;
no guarda historia ni planifica (informe, sección 3.2).

    Percepción            Acción
    ------------------    ------------------------------------------
    sin solicitud      -> esperar
    solicitud entregar -> recibir sobre   + confirmar operación
    solicitud recoger  -> entregar sobre  + confirmar operación
"""
from entorno.facultades import nombre_corto


class AgenteSecretaria:
    # Tabla de reglas condición -> acción (se evalúan en orden)
    REGLAS = [
        (lambda p: p is None,       "esperar"),
        (lambda p: p == "entregar", "recibir"),
        (lambda p: p == "recoger",  "entregar_sobre"),
    ]

    def __init__(self, facultad):
        self.facultad = facultad
        self.percepcion = None
        self.sobres_recibidos = 0
        self.sobres_entregados = 0

    @property
    def nombre(self):
        return f"Secretaria {nombre_corto(self.facultad)}"

    # ciclo percepción -> decisión -> acción
    def percibir(self, solicitud):
        self.percepcion = solicitud

    def decidir(self):
        for condicion, accion in self.REGLAS:
            if condicion(self.percepcion):
                return accion
        return "esperar"

    def actuar(self):
        accion = self.decidir()
        if accion == "esperar":
            return [("esperar", "Permanece disponible para atender")]
        if accion == "recibir":
            self.sobres_recibidos += 1
            texto = "Recibe el sobre del mensajero"
        else:
            self.sobres_entregados += 1
            texto = "Entrega el sobre disponible al mensajero"
        return [(accion, texto),
                ("confirmar", "Operación confirmada al mensajero")]

    def atender_solicitud(self, operacion):
        """Atajo: percibe la solicitud y ejecuta el ciclo completo."""
        self.percibir(operacion)
        acciones = self.actuar()
        self.percibir(None)
        return acciones


def crear_secretarias():
    from entorno.facultades import FACULTADES
    return {codigo: AgenteSecretaria(codigo) for codigo in FACULTADES}
