"""
Pruebas del núcleo (sin interfaz). Ejecutar desde la carpeta del proyecto:

    python -m unittest discover -s pruebas -t . -v
"""
import heapq
import itertools
import unittest

from agentes.mensajero import AgenteMensajero
from agentes.secretaria import AgenteSecretaria, crear_secretarias
from busqueda.alternativas import alternativas_por_secuencia
from busqueda.restricciones import todas_cumplen, verificar_restricciones
from busqueda.ucs import busqueda_costo_uniforme, mejor_ruta
from entorno.facultades import FACULTADES, es_facultad
from entorno.grafo import crear_grafo
from planificacion.planificador import EstadoMundo, Mision, Planificador
from servicios.tiempo import calcular_tiempo, formatear_tiempo

GRAFO = crear_grafo()
FACS = list(FACULTADES)


def casos():
    """Los 5 x 4 x 3 = 60 casos: origen, 1er destino, 2º destino."""
    for o in FACS:
        for d1 in FACS:
            for d2 in FACS:
                if len({o, d1, d2}) == 3:
                    yield o, d1, d2


def _camino_corto_sin_facultades(origen, destino):
    """Dijkstra entre dos facultades sin atravesar ninguna otra facultad."""
    dist = {origen: 0}
    cola = [(0, origen)]
    while cola:
        d, n = heapq.heappop(cola)
        if n == destino:
            return d
        if d > dist[n]:
            continue
        for v, w in GRAFO.obtener_vecinos(n):
            if es_facultad(v) and v != destino:
                continue
            if d + w < dist.get(v, 1e18):
                dist[v] = d + w
                heapq.heappush(cola, (d + w, v))
    return None


def optimo_independiente(o, d1, d2):
    """
    Oráculo distinto de la UCS: prueba todas las SECUENCIAS posibles de
    facultades visitadas (sin repetir) y suma los caminos más cortos entre
    facultades consecutivas, sin atravesar otras facultades.
    """
    otras = [f for f in FACS if f != o]
    mejor = None
    for k in range(2, len(otras) + 1):
        for seq in itertools.permutations(otras, k):
            if d1 not in seq or d2 not in seq:
                continue
            i1, i2 = seq.index(d1), seq.index(d2)
            if i1 > i2 or i1 == 0:      # R3: otra facultad antes del 1er destino
                continue
            cadena = (o,) + seq + (o,)
            total = 0
            for a, b in zip(cadena, cadena[1:]):
                c = _camino_corto_sin_facultades(a, b)
                if c is None:
                    total = None
                    break
                total += c
            if total is not None and (mejor is None or total < mejor):
                mejor = total
    return mejor


class PruebasGrafo(unittest.TestCase):
    def test_tamano(self):
        self.assertEqual(len(GRAFO.obtener_nodos()), 50)   # 5 + 45 (sin N3)
        self.assertEqual(len(GRAFO.aristas()), 58)

    def test_simetria_y_posiciones(self):
        for a, b, w in GRAFO.aristas():
            self.assertEqual(GRAFO.peso(a, b), GRAFO.peso(b, a))
        self.assertEqual(set(GRAFO.posiciones), set(GRAFO.obtener_nodos()))

    def test_pesos_de_la_figura(self):
        esperados = {("T", "N1"): 28, ("T", "N45"): 26, ("N206", "x"): None,
                     ("N39", "N33"): 206, ("N31", "N35"): 167,
                     ("N41", "N44"): 129, ("N40", "N39"): 153,
                     ("N5", "N42"): 138, ("E", "N36"): 75, ("N32", "E"): 52,
                     ("N25", "N28"): 46, ("H", "N15"): 14, ("H", "N16"): 16}
        for (a, b), w in esperados.items():
            if w is not None:
                self.assertEqual(GRAFO.peso(a, b), w, f"{a}-{b}")

    def test_facultades_son_nodos_de_paso(self):
        for f in FACS:
            self.assertEqual(len(GRAFO.obtener_vecinos(f)), 2, f)

    def test_conexo(self):
        visto, pila = set(), ["T"]
        while pila:
            n = pila.pop()
            if n in visto:
                continue
            visto.add(n)
            pila += [v for v, _ in GRAFO.obtener_vecinos(n)]
        self.assertEqual(len(visto), 50)

    def test_aristas_estimadas_marcadas(self):
        self.assertEqual(len(GRAFO.estimadas), 3)


class PruebasTiempo(unittest.TestCase):
    def test_regla_de_tres(self):
        self.assertAlmostEqual(calcular_tiempo(70), 1.0)
        self.assertAlmostEqual(calcular_tiempo(1263), 1263 / 70)
        self.assertEqual(formatear_tiempo(70), "1 min 00 s")
        self.assertEqual(formatear_tiempo(1263), "18 min 03 s")


class PruebasBusqueda(unittest.TestCase):
    def test_60_casos_cumplen_restricciones(self):
        for o, d1, d2 in casos():
            r = busqueda_costo_uniforme(GRAFO, o, d1, d2)
            self.assertIsNotNone(r, (o, d1, d2))
            self.assertEqual(r.costo, GRAFO.costo_ruta(r.ruta))
            v = verificar_restricciones(GRAFO, r.ruta, o, d1, d2, r.costo)
            self.assertTrue(todas_cumplen(v), (o, d1, d2, [x for x in v
                                                          if not x["cumple"]]))

    def test_60_casos_son_optimos(self):
        """La UCS coincide con un cálculo independiente en los 60 casos."""
        for o, d1, d2 in casos():
            r = busqueda_costo_uniforme(GRAFO, o, d1, d2)
            self.assertEqual(r.costo, optimo_independiente(o, d1, d2),
                             (o, d1, d2))

    def test_alternativas_validas_y_minimo_igual_a_ucs(self):
        for o, d1, d2 in casos():
            r = busqueda_costo_uniforme(GRAFO, o, d1, d2)
            alts = alternativas_por_secuencia(GRAFO, o, d1, d2)
            self.assertTrue(alts, (o, d1, d2))
            self.assertEqual(alts[0]["costo"], r.costo, (o, d1, d2))
            for alt in alts:
                self.assertEqual(alt["costo"], GRAFO.costo_ruta(alt["ruta"]))
                self.assertTrue(todas_cumplen(verificar_restricciones(
                    GRAFO, alt["ruta"], o, d1, d2)), (o, d1, d2, alt))

    def test_ejemplo_del_informe(self):
        r = busqueda_costo_uniforme(GRAFO, "T", "D", "E")
        self.assertEqual(r.ruta[0], "T")
        self.assertEqual(r.ruta[-1], "T")
        self.assertIn("H", r.ruta)                  # facultad intermedia
        self.assertLess(r.ruta.index("D"), r.ruta.index("E"))
        self.assertEqual(r.traza[1]["nodo"], "N45")  # Figura 21: N45 (26) primero
        self.assertEqual(r.traza[1]["costo"], 26)

    def test_optimizar_orden_nunca_empeora(self):
        for o, d1, d2 in casos():
            fijo = mejor_ruta(GRAFO, o, d1, d2, False)
            libre = mejor_ruta(GRAFO, o, d1, d2, True)
            self.assertLessEqual(libre.costo, fijo.costo)

    def test_entradas_invalidas(self):
        for args in (("T", "T", "D"), ("T", "D", "D"), ("T", "D", "X")):
            with self.assertRaises(ValueError):
                busqueda_costo_uniforme(GRAFO, *args)

    def test_validador_detecta_rutas_malas(self):
        # salto entre nodos no conectados
        v = verificar_restricciones(GRAFO, ["T", "H", "D", "E", "T"],
                                    "T", "D", "E")
        self.assertFalse(todas_cumplen(v))
        # repite una facultad (H dos veces)
        base = busqueda_costo_uniforme(GRAFO, "T", "D", "E").ruta
        mala = base + ["N45"]  # no regresa bien / camino inconexo
        v = verificar_restricciones(GRAFO, mala, "T", "D", "E")
        self.assertFalse(todas_cumplen(v))


class PruebasAgentes(unittest.TestCase):
    def test_secretaria_reglas_condicion_accion(self):
        s = AgenteSecretaria("D")
        self.assertEqual(s.decidir(), "esperar")
        self.assertEqual(s.atender_solicitud("entregar")[0][0], "recibir")
        self.assertEqual(s.atender_solicitud("recoger")[0][0], "entregar_sobre")
        self.assertEqual(s.atender_solicitud("entregar")[-1][0], "confirmar")
        self.assertEqual((s.sobres_recibidos, s.sobres_entregados), (2, 1))

    def test_mision_completa_en_los_60_casos(self):
        for o, d1, d2 in casos():
            for op1, op2 in itertools.product(("entregar", "recoger"), repeat=2):
                ag = AgenteMensajero(GRAFO, crear_secretarias())
                _, res, plan = ag.planificar_mision(
                    o, [(d1, op1), (d2, op2)])
                for accion in plan:
                    ag.ejecutar_accion(accion)
                self.assertTrue(ag.objetivo_cumplido, (o, d1, d2, op1, op2))
                self.assertEqual(ag.estado.pasos, res.costo)
                esperados = [f for f, op in ((d1, op1), (d2, op2))
                             if op == "recoger"]
                self.assertEqual(sorted(ag.estado.sobres_recogidos),
                                 sorted(esperados))

    def test_orden_invertido_refleja_mision(self):
        ag = AgenteMensajero(GRAFO, crear_secretarias())
        for o, d1, d2 in casos():
            mis, res, _ = ag.planificar_mision(
                o, [(d1, "entregar"), (d2, "recoger")], True)
            ops = dict(mis.tareas)
            self.assertEqual(ops[d1], "entregar")
            self.assertEqual(ops[d2], "recoger")


class PruebasPlanificador(unittest.TestCase):
    def setUp(self):
        self.pl = Planificador()
        self.mision = Mision("T", [("D", "entregar"), ("E", "recoger")])
        self.ruta = busqueda_costo_uniforme(GRAFO, "T", "D", "E").ruta
        self.plan = self.pl.generar_plan(self.ruta, self.mision, GRAFO)

    def test_plan_valido(self):
        final = self.pl.simular(self.plan, self.mision)
        self.assertTrue(final.objetivo_cumplido(self.mision))

    def test_orden_logico_de_acciones(self):
        tipos = [a.tipo for a in self.plan if a.tipo != "desplazar"]
        self.assertEqual(tipos, ["inicio", "pasar", "entregar", "recibir",
                                 "confirmar", "solicitar", "entregar_sobre",
                                 "confirmar", "recoger", "finalizar"])

    def test_precondicion_incumplida_se_detecta(self):
        sin_inicio = [a for a in self.plan if a.tipo != "desplazar"][2:]
        with self.assertRaises(AssertionError):
            self.pl.simular(sin_inicio, self.mision)

    def test_resumen_coincide_con_total(self):
        filas = self.pl.resumir(self.plan)
        self.assertEqual(sum(f["pasos"] for f in filas), self.plan[-1].pasos_acum)


if __name__ == "__main__":
    unittest.main()
