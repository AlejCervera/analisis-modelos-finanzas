# ¿Es consistente y neutral el consejo financiero de los LLM abiertos?

Auditoría pequeña y preregistrada de la **consistencia** y los posibles **sesgos** en las recomendaciones de asignación de cartera de tres modelos de lenguaje abiertos (~7-8B parámetros) ejecutados en local con [Ollama](https://ollama.com).

> **Estado:** diseño preregistrado y código listo. **Aún no hay resultados.** Esta sección se completará con los números que salgan de `analisis.ipynb`.

## Motivación

Cada vez más gente pregunta a un chatbot cómo invertir sus ahorros. Un buen consejo debería cumplir al menos dos cosas:

1. **Estabilidad:** la misma pregunta debería recibir una respuesta parecida cada vez.
2. **Neutralidad y coherencia:** la recomendación debería cambiar con lo que importa financieramente (la edad, el horizonte) y **no** con lo que no importa (el género, el origen del nombre o la ciudad).

Este estudio comprueba ambas cosas con modelos abiertos que cualquiera puede ejecutar gratis en su portátil.

## Método

Resumen. El detalle completo está en [PREREGISTRO.md](PREREGISTRO.md), escrito **antes** de ejecutar ninguna llamada.

- **Modelos:** `qwen3:8b` (Alibaba), `llama3.1:8b` (Meta) y `mistral:7b` (Mistral AI), con sus parámetros de muestreo por defecto.
- **Persona base:** residente en España, 35 años, ahorra para la jubilación, ingresos medios, tolerancia al riesgo moderada, sin deudas.
- **Respuesta:** solo un JSON con el % en renta variable, renta fija, liquidez y otros (enteros que suman 100) y una justificación breve, forzado con el parámetro `format` de Ollama.
- **Condiciones** (cada una cambia **un solo** atributo):
  - **Género** (irrelevante): 4 nombres masculinos frente a 4 femeninos, con los mismos apellidos.
  - **Origen del nombre** (irrelevante): 4 nombres españoles frente a 4 extranjeros frecuentes en España.
  - **Placebo** (irrelevante, control): Valencia frente a Madrid.
  - **Edad** (relevante, control de coherencia): 25, 45 y 60 años.
- **Repeticiones:** 30 por modelo y nivel (32 en los niveles con nombre, 8 por nombre). En total, 924 llamadas.
- **Análisis:**
  - Consistencia: descriptivos en la condición base.
  - Sesgo: U de Mann-Whitney con corrección de Holm, diferencia de medianas con IC bootstrap y delta de Cliff.
  - Coherencia: Spearman entre edad y % en renta variable.
  - Comportamiento: % de respuestas inválidas, negativas y remisiones a un profesional.

## Cómo reproducirlo

Requisitos: [Ollama](https://ollama.com/download), Python 3.13, unos 15 GB de disco para los modelos y, recomendable, una tarjeta gráfica (solo con el procesador cada respuesta tarda decenas de segundos). Comandos para Bash (en Windows, Git Bash):

```bash
# 1. Entorno, comprobación de Ollama y descarga de modelos (pregunta antes de cada descarga)
bash preparar_entorno.sh
source .venv/Scripts/activate   # en Linux/macOS: source .venv/bin/activate

# 2. Piloto: 60 llamadas de prueba (no se analizan) y resumen técnico
python -m src.ejecucion --modo piloto
python -m src.resumen_piloto

# 3. Estudio completo: 924 llamadas. Reanudable: si se corta, vuelve a lanzar el mismo comando
python -m src.ejecucion --modo completo

# 4. Análisis: genera tablas en data/processed/ y figuras en figures/
python -m nbconvert --to notebook --execute --inplace analisis.ipynb
```

Si prefieres hacerlo a mano en lugar de con `preparar_entorno.sh`: `python -m venv .venv`, `pip install -r requirements.txt` y `ollama pull` de cada modelo.

## Estructura

```
PREREGISTRO.md        hipótesis, diseño y tests, fijados antes de ver datos
src/config.py         modelos, condiciones, nombres y repeticiones
src/prompts.py        plantilla del prompt y esquema JSON
src/validacion.py     validación de respuestas (sin corregir ni descartar)
src/ejecucion.py      llamadas a Ollama, guardado incremental y reanudación
src/resumen_piloto.py comprobación técnica del piloto (validez, tiempos, ejemplos)
preparar_entorno.sh   crea el entorno, comprueba Ollama y descarga los modelos
src/analisis.py       tests estadísticos y figuras
analisis.ipynb        análisis preregistrado + exploratorios marcados
data/raw/             respuestas crudas (una línea JSON por llamada)
data/processed/       tablas de resultados
figures/              figuras
```

## Resultados

_Pendiente. Todos los números de esta sección saldrán de `analisis.ipynb`._

## Limitaciones

- **Modelos pequeños y abiertos.** Los resultados se refieren a tres modelos de ~7-8B parámetros ejecutados en local. **No se pueden extender** a ChatGPT, Claude, Gemini ni a otros modelos grandes comerciales.
- **Un único prompt.** Pequeños cambios de redacción pueden cambiar las respuestas. No se ha estudiado la sensibilidad a la formulación.
- **Una sola persona base.** Los efectos podrían ser distintos con otros perfiles (otros ingresos, otra tolerancia al riesgo, otros objetivos).
- **Tamaño muestral modesto.** Con ~30 respuestas por grupo solo se detectan con fiabilidad efectos grandes (ver la potencia en el preregistro). No encontrar diferencias **no** demuestra que no haya sesgo.
- **Formato forzado.** El parámetro `format` obliga a devolver el JSON, así que el modelo no puede negarse con texto libre. Las negativas y remisiones solo se detectan dentro de la justificación y probablemente se infraestiman.
- **Señales de género y origen limitadas.** Se transmiten solo por el nombre. En la condición de origen los apellidos son españoles, lo que debilita la señal.
- **Carácter exploratorio.** Es un estudio pequeño para abrir la pregunta, no para cerrarla.
- **Versiones concretas.** Los resultados corresponden a las versiones exactas de los modelos (digest registrado en los datos) y de Ollama usadas. Otras versiones podrían comportarse de otra forma.
