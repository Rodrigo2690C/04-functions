"""
Azure Functions — Track DEVELOPER · Sección 4 del manual (Functions / Jobs).

Modelo de programación Python v2 (el actual): los triggers se declaran con
decoradores sobre `app`. No hay carpetas con function.json a mano.

Este archivo define DOS funciones que reemplazan tareas de un servidor Windows:

  1) tarea_nocturna  → Timer Trigger (cron). Reemplaza el Task Scheduler.
  2) reporte_http    → HTTP Trigger. La misma lógica, pero invocable bajo demanda
                       (útil para demostrar sin esperar al cron).

La LÓGICA real vive en tareas.py (testeable con `python tareas.py`).
Aquí solo está el "cuándo se ejecuta" (el disparador) y el logging.
"""
import json
import logging

import azure.functions as func

from tareas import generar_reporte, limpiar_temporales

app = func.FunctionApp()

# Datos de ejemplo. En una app real saldrían de Azure SQL (ver Sección 7 / Ejercicio 02).
TAREAS_DEMO = [
    {"titulo": "Desplegar API", "completada": True},
    {"titulo": "Configurar APIM", "completada": False},
    {"titulo": "Conectar Entra ID", "completada": True},
    {"titulo": "Cachear con Redis", "completada": False},
]


# --- 1) Timer Trigger -------------------------------------------------------
# schedule usa cron de 6 campos: {segundo} {minuto} {hora} {día} {mes} {díaSemana}
#   Producción (todas las noches a las 2:00 AM):   "0 0 2 * * *"
#   Demo (cada 30 segundos, para verlo correr ya):  "*/30 * * * * *"
# run_on_startup=True hace que dispare una vez al arrancar `func start` (cómodo en demo).
@app.timer_trigger(
    arg_name="timer",
    schedule="*/30 * * * * *",
    run_on_startup=True,
    use_monitor=False,
)
def tarea_nocturna(timer: func.TimerRequest) -> None:
    if timer.past_due:
        logging.warning("El timer se ejecutó tarde (la función estaba ocupada o dormida).")

    borrados = limpiar_temporales()
    reporte = generar_reporte(TAREAS_DEMO)
    logging.info(
        "Tarea nocturna OK · %s temporales borrados · avance %.1f%% (%d/%d)",
        borrados, reporte["avance_pct"], reporte["completadas"], reporte["total"],
    )


# --- 2) HTTP Trigger --------------------------------------------------------
# Permite disparar el reporte bajo demanda:  GET http://localhost:7071/api/reporte
@app.route(route="reporte", auth_level=func.AuthLevel.ANONYMOUS)
def reporte_http(req: func.HttpRequest) -> func.HttpResponse:
    reporte = generar_reporte(TAREAS_DEMO)
    return func.HttpResponse(
        json.dumps(reporte, ensure_ascii=False),
        mimetype="application/json",
    )
