"""
Lógica de negocio del ejercicio de Azure Functions — Track DEVELOPER.

Idea pedagógica: la LÓGICA va aquí, separada del "disparador" (trigger).
Así el mismo código que antes vivía en una "tarea programada de Windows"
se puede probar en local con un assert, sin Azure y sin esperar al cron.

El trigger (cuándo se ejecuta) vive en function_app.py.
Esto (qué hace) vive aquí y es testeable.
"""
import os
import time
import tempfile


def limpiar_temporales(carpeta: str | None = None, antiguedad_horas: int = 24) -> int:
    """
    Borra archivos .tmp más viejos que `antiguedad_horas` de una carpeta.
    Reemplaza la típica tarea de Windows que limpiaba la carpeta temp cada noche.

    Devuelve cuántos archivos borró (útil para loguear y para testear).
    """
    carpeta = carpeta or tempfile.gettempdir()
    limite_segundos = antiguedad_horas * 3600
    ahora = time.time()
    borrados = 0
    for nombre in os.listdir(carpeta):
        if not nombre.endswith(".tmp"):
            continue
        ruta = os.path.join(carpeta, nombre)
        try:
            if ahora - os.path.getmtime(ruta) > limite_segundos:
                os.remove(ruta)
                borrados += 1
        except OSError:
            # ponytail: un archivo en uso/sin permiso no debe tumbar la tarea entera
            continue
    return borrados


def generar_reporte(tareas: list[dict]) -> dict:
    """
    Arma el resumen que antes generaba un script nocturno y mandaba por correo.
    Recibe una lista de tareas (dicts con clave 'completada') y resume el avance.
    Función pura: misma entrada → misma salida. Por eso es fácil de testear.
    """
    total = len(tareas)
    completadas = sum(1 for t in tareas if t.get("completada"))
    pendientes = total - completadas
    avance = round(completadas / total * 100, 1) if total else 0.0
    return {
        "total": total,
        "completadas": completadas,
        "pendientes": pendientes,
        "avance_pct": avance,
    }


def demo():
    """Self-check ejecutable: `python tareas.py`. Falla si la lógica se rompe."""
    r = generar_reporte([
        {"titulo": "a", "completada": True},
        {"titulo": "b", "completada": False},
        {"titulo": "c", "completada": True},
        {"titulo": "d", "completada": False},
    ])
    assert r == {"total": 4, "completadas": 2, "pendientes": 2, "avance_pct": 50.0}, r
    assert generar_reporte([]) == {"total": 0, "completadas": 0, "pendientes": 0, "avance_pct": 0.0}

    # limpiar_temporales sobre una carpeta de prueba
    d = tempfile.mkdtemp()
    viejo = os.path.join(d, "viejo.tmp")
    nuevo = os.path.join(d, "nuevo.tmp")
    otro = os.path.join(d, "datos.csv")  # no es .tmp → no se toca
    for f in (viejo, nuevo, otro):
        open(f, "w").close()
    os.utime(viejo, (time.time() - 48 * 3600, time.time() - 48 * 3600))  # 48h atrás
    borrados = limpiar_temporales(d, antiguedad_horas=24)
    assert borrados == 1, f"esperaba 1 borrado, fue {borrados}"
    assert os.path.exists(nuevo) and os.path.exists(otro)

    print("OK — generar_reporte y limpiar_temporales funcionan.")


if __name__ == "__main__":
    demo()
