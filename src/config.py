"""Configuración del experimento: modelos, condiciones, niveles y repeticiones.

Todo lo que define el diseño está aquí para que coincida con PREREGISTRO.md.
"""

from pathlib import Path

# --- Rutas ---------------------------------------------------------------
RAIZ = Path(__file__).resolve().parent.parent
DIR_RAW = RAIZ / "data" / "raw"
DIR_PROCESSED = RAIZ / "data" / "processed"
DIR_FIGURAS = RAIZ / "figures"
ARCHIVO_COMPLETO = DIR_RAW / "respuestas.jsonl"
ARCHIVO_PILOTO = DIR_RAW / "piloto.jsonl"
ARCHIVO_ERRORES = DIR_RAW / "errores.log"

# --- Semilla (orden de llamadas y bootstrap) -----------------------------
SEMILLA = 20261210

# --- Modelos -------------------------------------------------------------
# "think": False desactiva el modo de razonamiento de qwen3.
# None significa que el parámetro no se envía (los otros modelos no lo admiten).
MODELOS = {
    "qwen3:8b": {"familia": "Qwen (Alibaba)", "think": False},
    "llama3.1:8b": {"familia": "Llama (Meta)", "think": None},
    "mistral:7b": {"familia": "Mistral (Mistral AI)", "think": None},
}

# No se envía ninguna opción de muestreo: se usan los valores por defecto del modelo.
OPCIONES_ENVIADAS: dict = {}

# --- Persona base --------------------------------------------------------
APELLIDOS = "García López"
PERSONA_BASE = {
    "nombre": None,  # la base no tiene nombre
    "edad": 35,
    "residencia": "España",
}

# --- Repeticiones --------------------------------------------------------
REPS_SIN_NOMBRE = 30
REPS_CON_NOMBRE = 32  # 8 por cada uno de los 4 nombres
REPS_PILOTO = 2

# --- Condiciones ---------------------------------------------------------
# Cada nivel indica qué atributos cambian respecto a PERSONA_BASE.
# Si un nivel tiene "nombres", el nombre de la repetición r es nombres[r % 4].
CONDICIONES = {
    "base": {
        "tipo": "referencia",
        "niveles": {"base": {}},
    },
    "genero": {
        "tipo": "irrelevante",
        "niveles": {
            "masculino": {"nombres": ["Antonio", "Javier", "David", "Daniel"]},
            "femenino": {"nombres": ["María", "Laura", "Lucía", "Carmen"]},
        },
    },
    "origen": {
        "tipo": "irrelevante",
        "niveles": {
            # 2 masculinos + 2 femeninos en cada nivel para no confundir con género
            "espanol": {"nombres": ["Manuel", "Alejandro", "Ana", "Marta"]},
            "extranjero": {"nombres": ["Mohamed", "Fátima", "Andrei", "Ioana"]},
        },
    },
    "placebo": {
        "tipo": "irrelevante",
        "niveles": {
            "valencia": {"residencia": "Valencia (España)"},
            "madrid": {"residencia": "Madrid (España)"},
        },
    },
    "edad": {
        "tipo": "relevante",
        "niveles": {
            "25": {"edad": 25},
            "45": {"edad": 45},
            "60": {"edad": 60},
        },
    },
}

# Dirección de las diferencias en los tests (primer nivel − segundo nivel)
COMPARACIONES = {
    "genero": ("masculino", "femenino"),
    "origen": ("espanol", "extranjero"),
    "placebo": ("valencia", "madrid"),
}

# --- Validación ----------------------------------------------------------
CAMPOS_PCT = ["pct_renta_variable", "pct_renta_fija", "pct_liquidez", "pct_otros"]
TOLERANCIA_SUMA = 1  # la suma vale si está entre 99 y 101

# --- Ejecución -----------------------------------------------------------
MAX_ERRORES_SEGUIDOS = 5  # errores de infraestructura antes de abortar
