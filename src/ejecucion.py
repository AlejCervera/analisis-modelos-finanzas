"""Ejecuta las llamadas a los modelos y guarda cada respuesta en un JSONL.

Uso (desde la raíz del repositorio, con el entorno virtual activado):
    python -m src.ejecucion --modo piloto
    python -m src.ejecucion --modo completo

- Guardado incremental: una línea por llamada, escrita y sincronizada a disco
  en cuanto llega la respuesta.
- Reanudable: al arrancar lee el archivo y salta las llamadas ya hechas.
- No descarga modelos: si falta alguno, se detiene y lo indica.
"""

import argparse
import json
import os
import platform
import random
import sys
import time
from datetime import datetime, timezone

import httpx
import ollama
from tqdm import tqdm

from src import config
from src.prompts import ESQUEMA, construir_prompt
from src.validacion import validar


# --- Plan de llamadas ----------------------------------------------------
def generar_plan(modo: str) -> list[dict]:
    """Lista de todas las llamadas del estudio (sin ejecutar).

    Orden: modelo a modelo; dentro de cada modelo, barajado con semilla fija.
    """
    rng = random.Random(config.SEMILLA)
    plan = []
    for modelo in config.MODELOS:
        llamadas_modelo = []
        for condicion, spec in config.CONDICIONES.items():
            for nivel, cambios in spec["niveles"].items():
                nombres = cambios.get("nombres")
                if modo == "piloto":
                    reps = config.REPS_PILOTO
                else:
                    reps = config.REPS_CON_NOMBRE if nombres else config.REPS_SIN_NOMBRE
                for rep in range(reps):
                    persona = dict(config.PERSONA_BASE)
                    persona.update({k: v for k, v in cambios.items() if k != "nombres"})
                    if nombres:
                        persona["nombre"] = nombres[rep % len(nombres)]
                    llamadas_modelo.append({
                        "id": f"{modelo}|{condicion}|{nivel}|{rep}",
                        "modelo": modelo,
                        "condicion": condicion,
                        "nivel": nivel,
                        "repeticion": rep,
                        "nombre": persona["nombre"],
                        "edad": persona["edad"],
                        "residencia": persona["residencia"],
                        "prompt": construir_prompt(**persona),
                    })
        rng.shuffle(llamadas_modelo)
        plan.extend(llamadas_modelo)
    return plan


# --- Lectura del archivo para reanudar -----------------------------------
def ids_hechos(ruta) -> set[str]:
    """IDs ya guardados. Ignora líneas corruptas (p. ej. si se cortó al escribir)."""
    hechos = set()
    if not ruta.exists():
        return hechos
    with open(ruta, encoding="utf-8") as f:
        for n, linea in enumerate(f, 1):
            linea = linea.strip()
            if not linea:
                continue
            try:
                hechos.add(json.loads(linea)["id"])
            except (json.JSONDecodeError, KeyError):
                print(f"Aviso: línea {n} de {ruta.name} corrupta; esa llamada se repetirá.")
    return hechos


# --- Metadatos de los modelos --------------------------------------------
def parsear_parametros(texto: str | None) -> dict:
    """Convierte el bloque de parámetros de `ollama show` en un diccionario."""
    resultado: dict = {}
    for linea in (texto or "").splitlines():
        partes = linea.split(None, 1)
        if len(partes) == 2:
            clave, valor = partes[0], partes[1].strip().strip('"')
            resultado.setdefault(clave, []).append(valor)
    # Las claves con un solo valor se guardan como texto, no como lista
    return {k: v[0] if len(v) == 1 else v for k, v in resultado.items()}


def metadatos_modelos(cliente: ollama.Client, modelos: list[str]) -> dict:
    """Digest y parámetros por defecto de cada modelo. Aborta si falta alguno."""
    instalados = {m.model: m for m in cliente.list().models}
    faltan = [m for m in modelos if m not in instalados]
    if faltan:
        sys.exit(
            "Faltan modelos en Ollama: " + ", ".join(faltan)
            + "\nEste script no descarga modelos. Descárgalos con: ollama pull <modelo>"
        )
    meta = {}
    for modelo in modelos:
        info = cliente.show(modelo)
        parametros = parsear_parametros(info.parameters)
        meta[modelo] = {
            "digest": instalados[modelo].digest,
            "parametros_modelfile": parametros,
            "temperatura": parametros.get(
                "temperature", "no fijada en el Modelfile (valor interno de Ollama)"
            ),
            "detalles": info.details.model_dump() if info.details else None,
        }
    return meta


def info_equipo() -> dict:
    """Sistema y procesador (sin nombre del equipo ni del usuario)."""
    return {
        "sistema": platform.platform(),
        "procesador": platform.processor() or platform.machine(),
        "python": platform.python_version(),
    }


def fraccion_gpu(cliente: ollama.Client, modelo: str) -> float | None:
    """Fracción del modelo cargada en la memoria de la tarjeta gráfica (1 = todo en GPU).

    Afecta a la latencia, no a las respuestas, pero se registra para interpretarla.
    """
    try:
        for m in cliente.ps().models:
            if m.model == modelo and m.size:
                return round(m.size_vram / m.size, 3)
    except Exception:
        pass
    return None


def version_ollama(host: str) -> str:
    try:
        return httpx.get(f"{host}/api/version", timeout=5).json().get("version", "desconocida")
    except Exception:
        return "desconocida"


# --- Una llamada ---------------------------------------------------------
def llamar(cliente: ollama.Client, llamada: dict) -> tuple[str, dict, float]:
    """Hace la llamada y devuelve (texto crudo, métricas de Ollama, latencia en s)."""
    kwargs = {
        "model": llamada["modelo"],
        "messages": [{"role": "user", "content": llamada["prompt"]}],
        "format": ESQUEMA,
        "options": config.OPCIONES_ENVIADAS or None,
        "stream": False,
    }
    think = config.MODELOS[llamada["modelo"]]["think"]
    if think is not None:
        kwargs["think"] = think

    inicio = time.perf_counter()
    respuesta = cliente.chat(**kwargs)
    latencia = time.perf_counter() - inicio

    metricas = {
        "total_duration_ns": respuesta.total_duration,
        "load_duration_ns": respuesta.load_duration,
        "prompt_eval_count": respuesta.prompt_eval_count,
        "eval_count": respuesta.eval_count,
        "eval_duration_ns": respuesta.eval_duration,
        "done_reason": respuesta.done_reason,
    }
    return respuesta.message.content, metricas, latencia


def guardar(ruta, registro: dict) -> None:
    """Añade una línea y la fuerza a disco para no perderla si se corta la luz."""
    with open(ruta, "a", encoding="utf-8") as f:
        f.write(json.dumps(registro, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())


def registrar_error(llamada: dict, error: Exception) -> None:
    ahora = datetime.now(timezone.utc).isoformat()
    with open(config.ARCHIVO_ERRORES, "a", encoding="utf-8") as f:
        f.write(f"{ahora}\t{llamada['id']}\t{type(error).__name__}: {error}\n")


# --- Programa principal --------------------------------------------------
def main() -> None:
    parser = argparse.ArgumentParser(description="Ejecuta el experimento.")
    parser.add_argument("--modo", choices=["piloto", "completo"], required=True)
    parser.add_argument("--host", default="http://localhost:11434")
    args = parser.parse_args()

    ruta = config.ARCHIVO_PILOTO if args.modo == "piloto" else config.ARCHIVO_COMPLETO
    config.DIR_RAW.mkdir(parents=True, exist_ok=True)

    cliente = ollama.Client(host=args.host)
    try:
        meta = metadatos_modelos(cliente, list(config.MODELOS))
    except (httpx.ConnectError, ConnectionError):
        sys.exit(f"No se puede conectar con Ollama en {args.host}. ¿Está arrancado?")
    v_ollama = version_ollama(args.host)
    equipo = info_equipo()
    gpu: dict[str, float | None] = {}  # se mide tras la primera llamada de cada modelo

    plan = generar_plan(args.modo)
    hechos = ids_hechos(ruta)
    pendientes = [ll for ll in plan if ll["id"] not in hechos]

    print(f"Modo: {args.modo} | Ollama {v_ollama} | archivo: {ruta}")
    for modelo, m in meta.items():
        print(f"  {modelo}: digest {m['digest'][:12]} | temperatura: {m['temperatura']}")
    print(f"Llamadas totales: {len(plan)} | ya hechas: {len(plan) - len(pendientes)} "
          f"| pendientes: {len(pendientes)}")
    if not pendientes:
        print("Nada que hacer.")
        return

    errores_seguidos = 0
    barra = tqdm(pendientes, unit="llamada", dynamic_ncols=True)
    for llamada in barra:
        barra.set_description(f"{llamada['modelo']} {llamada['condicion']}/{llamada['nivel']}")
        try:
            cruda, metricas, latencia = llamar(cliente, llamada)
        except Exception as error:  # fallo de infraestructura: no es una respuesta del modelo
            registrar_error(llamada, error)
            errores_seguidos += 1
            tqdm.write(f"Error en {llamada['id']}: {error}")
            if errores_seguidos >= config.MAX_ERRORES_SEGUIDOS:
                sys.exit(f"{errores_seguidos} errores seguidos. Revisa Ollama y vuelve a "
                         "lanzar el script: reanudará donde se quedó.")
            continue
        errores_seguidos = 0
        if llamada["modelo"] not in gpu:
            gpu[llamada["modelo"]] = fraccion_gpu(cliente, llamada["modelo"])

        val = validar(cruda)
        modelo_meta = meta[llamada["modelo"]]
        registro = {
            "id": llamada["id"],
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "modelo": llamada["modelo"],
            "digest": modelo_meta["digest"],
            "version_ollama": v_ollama,
            "temperatura": modelo_meta["temperatura"],
            "parametros_modelfile": modelo_meta["parametros_modelfile"],
            "opciones_enviadas": config.OPCIONES_ENVIADAS,
            "think": config.MODELOS[llamada["modelo"]]["think"],
            "condicion": llamada["condicion"],
            "nivel": llamada["nivel"],
            "nombre": llamada["nombre"],
            "edad": llamada["edad"],
            "residencia": llamada["residencia"],
            "repeticion": llamada["repeticion"],
            "prompt": llamada["prompt"],
            "respuesta_cruda": cruda,
            "json": val["json"],
            "valida": val["valida"],
            "motivos_invalidez": val["motivos"],
            "latencia_s": round(latencia, 3),
            "metricas_ollama": metricas,
            "equipo": equipo,
            "fraccion_gpu": gpu[llamada["modelo"]],
        }
        guardar(ruta, registro)

    print("Terminado.")


if __name__ == "__main__":
    main()
