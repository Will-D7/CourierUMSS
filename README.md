# Courier UMSS — Mensajería de sobres y paquetes en el campus central

Proyecto de Inteligencia Artificial I (segundo parcial). El usuario elige, desde
una interfaz gráfica, la facultad de origen y dos facultades de destino (con la
operación *entregar* o *recoger* en cada una). El **agente mensajero** calcula la
ruta válida más corta sobre el grafo real del campus (Figura 15 del informe),
planifica sus acciones, y las **secretarias** de cada decanato atienden la
entrega/recojo. El sistema muestra el recorrido animado y el tiempo total.

## Cómo ejecutarlo

Solo necesita **Python 3.9 o superior** (probado en 3.11 y 3.12). No hay que
instalar librerías: usa Tkinter, que ya viene con Python en Windows y macOS.

```bash
python main.py            # interfaz gráfica
python main.py --cli      # versión por consola
python -m unittest discover -s pruebas -t . -v     # 21 pruebas
python pruebas/tabla_resultados.py                  # genera resultados_pruebas.csv
```

En Linux, si falta Tkinter: `sudo apt install python3-tk`.

## Cómo se usa la interfaz

1. Elija **origen**, **1er destino** y **2º destino** (las listas no permiten
   repetir facultades) y la operación de cada destino.
2. Opcional: *«Dejar que el agente elija el orden de visita»* prueba ambos
   órdenes y se queda con el más corto.
3. **Calcular ruta más corta** → se dibuja la ruta en el mapa, con los pasos
   totales y el tiempo (`T = pasos / 70` minutos).
4. **Animar**: el mensajero (M) recorre la ruta; al llegar a un decanato la
   secretaria responde (burbuja en el mapa y registro en *Agentes*). Se puede
   pausar, reiniciar, saltar al final y cambiar la velocidad.
5. Pestañas inferiores:
   * **Plan** – acciones de ambos agentes (casilla *Detalle por nodo* = una fila por tramo).
   * **Agentes** – diálogo mensajero ↔ secretarias durante la ejecución.
   * **Restricciones** – verificación de R1…R7 sobre la ruta obtenida (sección 7.2).
   * **Comparación** – todos los órdenes de facultades válidos, de menor a mayor
     costo; al elegir una fila se dibuja en el mapa (sección 7.4).
   * **Búsqueda UCS** – primeras expansiones y cola de prioridad (sección 4.2).
6. Mapa: rueda del mouse = zoom, arrastrar = mover. Se pueden mostrar los pesos
   y los nombres de los nodos (N1…).

## Estructura (y sección del informe que implementa)

| Carpeta / archivo | Contenido | Informe |
|---|---|---|
| `entorno/campus.py` | **Datos reales** del grafo: 50 nodos, 58 aristas con pesos | 2.4 – 2.7 |
| `entorno/grafo.py`, `facultades.py` | Clase `Grafo`, nombres de facultades | 6.3.1 |
| `agentes/mensajero.py` | Agente **basado en objetivos** | 3.1, 6.3.2 |
| `agentes/secretaria.py` | Agente **reactivo simple** (reglas condición-acción) | 3.2, 6.3.2 |
| `busqueda/ucs.py` | Búsqueda de costo uniforme con restricciones | 4, 6.3.3 |
| `busqueda/restricciones.py` | Comprobación de R1–R7 | 7.2 |
| `busqueda/alternativas.py` | Órdenes de facultades alternativos (menor/mayor costo) | 7.4 |
| `planificacion/planificador.py` | Plan secuencial con precondición/efecto | 5, 6.3.4 |
| `servicios/tiempo.py` | `T = P × 1 / 70` | 2.8, 6.3.5 |
| `interfaz/` | Ventana Tkinter, mapa interactivo, animación | 6.4 |
| `pruebas/` | Pruebas automáticas y tabla de los 60 casos | 7.1, 7.3 |

## ⚠ Tres pesos estimados — hay que medirlos

En la Figura 14/15 del informe, tres aristas **no tienen escrito su número de
pasos**. Se les puso un valor estimado según la longitud dibujada; en el mapa se
ven punteadas en naranja y con asterisco (`18*`). Mídalas en el campus y corrija
el número en `entorno/campus.py` (lista `ARISTAS`, líneas marcadas `ESTIMADA`):

| Arista | Valor usado | Efecto |
|---|---|---|
| N11 – N12 | 18 | **Importante**: si mide menos de 13 pasos, cambia la ruta elegida en casi todos los casos (el corredor por N11–N10 pasa a ser más corto que el de N9–N8–N7). |
| N35 – N38 | 15 | Suma directamente al costo de toda ruta que pase por Arquitectura; con 7 o 30 pasos las rutas no cambian. |
| N4 – N43 | 10 | Con 5 o 20 pasos las rutas no cambian. |

## Reglas implementadas

R1 parte de cualquier facultad · R2 atiende dos facultades distintas ·
R3 pasa antes por otra facultad (≠ destino) · R4 no pasa dos veces por una
facultad (los nodos amarillos sí pueden repetirse, RF5) · R5 regresa al origen
(RF6: sin exigir otra facultad) · R6 ruta más corta (UCS) · R7 tiempo total a
70 pasos/min. El primer destino cuenta como facultad intermedia para el segundo (RF3).

## Nota sobre el informe

La sección 6.1 del informe menciona NetworkX y Matplotlib. Esta versión no los
necesita: el grafo es una clase propia, la cola de prioridad usa `heapq` y el
mapa se dibuja directamente con Tkinter (permite zoom y animación). Actualice
6.1 o pídame la variante con NetworkX/Matplotlib.
