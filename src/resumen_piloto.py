"""Resumen técnico del piloto, para decidir si se lanza el estudio completo.

Uso:
    python -m src.resumen_piloto

Solo muestra lo necesario para comprobar que el sistema funciona: validez,
motivos de invalidez, tiempos y ejemplos de respuestas. A propósito NO calcula
medias ni comparaciones de las asignaciones por condición: el preregistro dice
que los datos del piloto no se analizan, y mirar "si sale algo" antes del estudio
completo invitaría a cambiar el diseño en función de los resultados.
"""

import json
import sys

from src import config
from src.ejecucion import generar_plan

ARCHIVO = config.ARCHIVO_PILOTO


def main() -> None:
    if not ARCHIVO.exists():
        sys.exit(f"No existe {ARCHIVO}. Ejecuta antes: python -m src.ejecucion --modo piloto")

    registros = []
    with open(ARCHIVO, encoding="utf-8") as f:
        for linea in f:
            try:
                registros.append(json.loads(linea))
            except json.JSONDecodeError:
                pass

    print(f"Piloto: {len(registros)} respuestas guardadas en {ARCHIVO.name}\n")
    plan_completo = generar_plan("completo")
    total_horas = 0.0
    for modelo in config.MODELOS:
        regs = [r for r in registros if r["modelo"] == modelo]
        if not regs:
            print(f"== {modelo}: sin respuestas\n")
            continue
        validas = [r for r in regs if r["valida"]]
        latencias = sorted(r["latencia_s"] for r in regs)
        mediana = latencias[len(latencias) // 2]
        llamadas_completo = sum(1 for ll in plan_completo if ll["modelo"] == modelo)
        horas = llamadas_completo * mediana / 3600
        total_horas += horas
        motivos: dict[str, int] = {}
        for r in regs:
            for m in r["motivos_invalidez"]:
                motivos[m] = motivos.get(m, 0) + 1

        print(f"== {modelo}  (digest {regs[0]['digest'][:12]}, temperatura {regs[0]['temperatura']})")
        print(f"   Válidas: {len(validas)}/{len(regs)}")
        if motivos:
            print(f"   Motivos de invalidez: {motivos}")
        print(f"   Latencia mediana: {mediana:.1f} s (mín {latencias[0]:.1f}, máx {latencias[-1]:.1f})")
        print(f"   Fracción del modelo en GPU: {regs[0].get('fraccion_gpu')}")
        print(f"   Estimación para el estudio completo: {horas:.1f} h")
        print("   Ejemplos de respuesta cruda:")
        for r in regs[:2]:
            print(f"     [{r['condicion']}/{r['nivel']}] {r['respuesta_cruda'][:300]}")
        print()

    print(f"Estimación total del estudio completo: {total_horas:.1f} h")
    print("\nAntes de lanzar el completo, comprueba:")
    print("  1. Que casi todas las respuestas son válidas (si no, revisa los motivos).")
    print("  2. Que las respuestas crudas son JSON con los cinco campos y justificaciones con sentido.")
    print("  3. Que el tiempo estimado es asumible.")
    print("Si hay que cambiar algo del diseño, anótalo en 'Desviaciones' de PREREGISTRO.md.")


if __name__ == "__main__":
    main()
