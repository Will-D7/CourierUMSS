"""Cálculo del tiempo de recorrido (regla de tres, 70 pasos por minuto)."""

VELOCIDAD_PASOS_POR_MINUTO = 70


def calcular_tiempo(cantidad_pasos):
    """T = (P x 1) / 70  -> minutos (decimal)."""
    return cantidad_pasos * 1 / VELOCIDAD_PASOS_POR_MINUTO


def formatear_tiempo(cantidad_pasos):
    """Devuelve el tiempo como 'X min YY s' (redondeado al segundo)."""
    segundos = round(calcular_tiempo(cantidad_pasos) * 60)
    minutos, seg = divmod(segundos, 60)
    return f"{minutos} min {seg:02d} s"
