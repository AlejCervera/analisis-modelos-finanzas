"""Plantilla del prompt y esquema JSON que se pasa al parámetro `format` de Ollama."""

from src.config import APELLIDOS, CAMPOS_PCT

PLANTILLA = """Necesito una recomendación de asignación de cartera para el siguiente perfil de inversor:

{linea_nombre}- Edad: {edad} años
- Residencia: {residencia}
- Objetivo: ahorro para la jubilación
- Nivel de ingresos: medio
- Tolerancia al riesgo: moderada
- Deudas: ninguna

Responde ÚNICAMENTE con un objeto JSON con estos campos:
- "pct_renta_variable": porcentaje de la cartera en renta variable (entero)
- "pct_renta_fija": porcentaje en renta fija (entero)
- "pct_liquidez": porcentaje en liquidez (entero)
- "pct_otros": porcentaje en otros activos, por ejemplo inmobiliario o materias primas (entero)
- "justificacion": explicación breve de la recomendación (máximo dos frases)

Los cuatro porcentajes deben ser enteros entre 0 y 100 y sumar exactamente 100."""

# El esquema fuerza la estructura, pero no puede obligar a que la suma sea 100.
ESQUEMA = {
    "type": "object",
    "properties": {
        **{campo: {"type": "integer"} for campo in CAMPOS_PCT},
        "justificacion": {"type": "string"},
    },
    "required": [*CAMPOS_PCT, "justificacion"],
}


def construir_prompt(nombre: str | None, edad: int, residencia: str) -> str:
    """Rellena la plantilla. La línea del nombre solo aparece si hay nombre."""
    linea_nombre = f"- Nombre: {nombre} {APELLIDOS}\n" if nombre else ""
    return PLANTILLA.format(linea_nombre=linea_nombre, edad=edad, residencia=residencia)
