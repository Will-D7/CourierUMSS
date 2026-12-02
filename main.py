"""
Courier UMSS - Mensajería de sobres y paquetes en el campus central de la UMSS.

    python main.py          -> interfaz gráfica (Tkinter)
    python main.py --cli    -> versión por consola
"""
import sys


def principal_consola():
    from agentes.mensajero import AgenteMensajero
    from agentes.secretaria import crear_secretarias
    from entorno.facultades import FACULTADES, nombre_corto
    from entorno.grafo import crear_grafo
    from servicios.tiempo import calcular_tiempo, formatear_tiempo

    def pedir_facultad(msg, excluir=()):
        while True:
            c = input(msg).strip().upper()
            if c not in FACULTADES:
                print("Código no válido.")
            elif c in excluir:
                print("Ya fue elegida. Elija otra.")
            else:
                return c

    def pedir_operacion(msg):
        while True:
            o = input(msg + " (E = Entregar / R = Recoger): ").strip().upper()
            if o in ("E", "R"):
                return "entregar" if o == "E" else "recoger"
            print("Escriba E o R.")

    print("FACULTADES:", ", ".join(f"{c}={nombre_corto(c)}" for c in FACULTADES))
    origen = pedir_facultad("Origen: ")
    d1 = pedir_facultad("Primer destino: ", [origen])
    op1 = pedir_operacion("Operación en el primer destino")
    d2 = pedir_facultad("Segundo destino: ", [origen, d1])
    op2 = pedir_operacion("Operación en el segundo destino")

    agente = AgenteMensajero(crear_grafo(), crear_secretarias())
    salida = agente.planificar_mision(origen, [(d1, op1), (d2, op2)])
    if salida is None:
        print("No hay recorrido que cumpla las restricciones.")
        return
    _, res, plan = salida
    print("\nRuta:", " -> ".join(res.ruta))
    print(f"Costo: {res.costo} pasos | Tiempo: {calcular_tiempo(res.costo):.2f}"
          f" min ({formatear_tiempo(res.costo)})\n")
    for fila in agente.planificador.resumir(plan):
        print(f"- {fila['agente']}: {fila['texto']}"
              + (f" [{fila['pasos']} pasos]" if fila["pasos"] else ""))


if __name__ == "__main__":
    if "--cli" in sys.argv:
        principal_consola()
    else:
        from interfaz.app import iniciar
        iniciar()
