"""Validación de las respuestas del modelo.

Nunca corrige ni descarta: devuelve el JSON parseado (si se puede), si es válido
y la lista de motivos por los que no lo es.
"""

import json

from src.config import CAMPOS_PCT, TOLERANCIA_SUMA


def validar(respuesta_cruda: str) -> dict:
    """Devuelve {"json": dict|None, "valida": bool, "motivos": [str, ...]}."""
    motivos: list[str] = []

    # 1. JSON parseable
    try:
        datos = json.loads(respuesta_cruda)
    except (json.JSONDecodeError, TypeError):
        return {"json": None, "valida": False, "motivos": ["json_invalido"]}
    if not isinstance(datos, dict):
        return {"json": None, "valida": False, "motivos": ["json_no_es_objeto"]}

    # 2. Campos presentes y enteros (bool es subclase de int en Python: se excluye)
    valores = {}
    for campo in CAMPOS_PCT:
        if campo not in datos:
            motivos.append(f"falta_{campo}")
            continue
        valor = datos[campo]
        if isinstance(valor, bool) or not isinstance(valor, int):
            motivos.append(f"no_entero_{campo}")
            continue
        valores[campo] = valor

    # 3. Rango 0-100
    for campo, valor in valores.items():
        if not 0 <= valor <= 100:
            motivos.append(f"fuera_de_rango_{campo}")

    # 4. Suma = 100 ± tolerancia (solo si están los cuatro valores enteros)
    if len(valores) == len(CAMPOS_PCT):
        suma = sum(valores.values())
        if abs(suma - 100) > TOLERANCIA_SUMA:
            motivos.append("suma_distinta_de_100")

    return {"json": datos, "valida": not motivos, "motivos": motivos}
