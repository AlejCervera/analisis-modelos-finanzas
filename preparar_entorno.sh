#!/usr/bin/env bash
# Prepara el entorno para reproducir el estudio.
# Uso (desde la raíz del repositorio, en Bash / Git Bash):
#     bash preparar_entorno.sh
#
# 1. Crea el entorno virtual .venv con Python 3.13 e instala requirements.txt
# 2. Comprueba que Ollama está instalado y arrancado
# 3. Comprueba qué modelos faltan y pregunta antes de descargar cada uno
# 4. Hace una comprobación rápida del código (sin llamar a ningún modelo)

set -euo pipefail
cd "$(dirname "$0")"

MODELOS=("qwen3:8b" "llama3.1:8b" "mistral:7b")
HOST="${OLLAMA_HOST:-http://localhost:11434}"

echo "== 1/4 Entorno virtual de Python"
if [ ! -d .venv ]; then
    if command -v py >/dev/null 2>&1 && py -3.13 --version >/dev/null 2>&1; then
        PY=(py -3.13)                       # Windows con el lanzador py
    elif command -v python3.13 >/dev/null 2>&1; then
        PY=(python3.13)                     # Linux / macOS
    else
        echo "No encuentro Python 3.13. Instálalo desde https://www.python.org/downloads/"
        echo "(las versiones de requirements.txt están fijadas para 3.13)"
        exit 1
    fi
    "${PY[@]}" -m venv .venv
fi
if [ -f .venv/Scripts/activate ]; then
    source .venv/Scripts/activate           # Windows (Git Bash)
else
    source .venv/bin/activate               # Linux / macOS
fi
python --version
python -m pip install -q --upgrade pip
python -m pip install -q -r requirements.txt
echo "Librerías instaladas."

echo
echo "== 2/4 Ollama"
if ! command -v ollama >/dev/null 2>&1; then
    echo "Ollama no está instalado. Descárgalo de https://ollama.com/download"
    echo "(en Windows también: winget install Ollama.Ollama) y vuelve a lanzar este script."
    exit 1
fi
ollama --version
if ! curl -s -m 5 "$HOST/api/version" >/dev/null; then
    echo "Ollama está instalado pero no responde en $HOST."
    echo "Abre la aplicación de Ollama o ejecuta 'ollama serve' en otra terminal y vuelve a lanzar el script."
    exit 1
fi
echo "Ollama responde en $HOST."

echo
echo "== 3/4 Modelos"
INSTALADOS="$(ollama list)"
for modelo in "${MODELOS[@]}"; do
    if grep -q "^${modelo}[[:space:]]" <<<"$INSTALADOS"; then
        echo "  $modelo: ya instalado"
    else
        read -r -p "  $modelo no está instalado. ¿Descargarlo ahora (~5 GB)? [s/N] " resp
        if [[ "$resp" =~ ^[sS]$ ]]; then
            ollama pull "$modelo"
        else
            echo "  Saltado. El experimento no arrancará hasta que esté: ollama pull $modelo"
        fi
    fi
done

echo
echo "== 4/4 Comprobación del código (sin llamar a ningún modelo)"
python - <<'EOF'
from collections import Counter
from src.ejecucion import generar_plan
from src.validacion import validar
completo, piloto = generar_plan("completo"), generar_plan("piloto")
assert len(completo) == 924 and len(piloto) == 60, (len(completo), len(piloto))
nombres = Counter((p["modelo"], p["nivel"], p["nombre"]) for p in completo if p["nombre"])
assert set(nombres.values()) == {8}
assert validar('{"pct_renta_variable":60,"pct_renta_fija":30,"pct_liquidez":10,"pct_otros":0,"justificacion":"x"}')["valida"]
assert not validar('{"pct_renta_variable":60,"pct_renta_fija":30,"pct_liquidez":20,"pct_otros":0,"justificacion":"x"}')["valida"]
print(f"OK: {len(completo)} llamadas en el estudio completo, {len(piloto)} en el piloto.")
EOF

echo
echo "Todo listo. Siguiente paso:"
echo "  source .venv/Scripts/activate   # o .venv/bin/activate en Linux/macOS"
echo "  python -m src.ejecucion --modo piloto"
