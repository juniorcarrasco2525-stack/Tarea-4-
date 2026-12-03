"""Incrusta la captura de cada prueba en el reporte HTML."""
import base64
import re
from pathlib import Path

import pytest
from pytest_html import extras

BASE = Path(__file__).resolve().parent
HU = {"login": "HU01", "crear": "HU02", "consultar": "HU03", "actualizar": "HU04", "eliminar": "HU05"}


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    salida = yield
    reporte = salida.get_result()
    if reporte.when != "call":
        return
    driver = item.funcargs.get("driver")
    if driver is None:
        return
    nombre = re.sub(r"[^0-9A-Za-z_]+", "_", re.sub(r"^test_", "", item.name)).strip("_")
    carpeta = BASE / "evidencias" / HU.get(nombre.split("_")[0], "HU00")
    carpeta.mkdir(parents=True, exist_ok=True)
    archivo = carpeta / f"{nombre}.png"
    try:
        driver.save_screenshot(str(archivo))
        item.captura_hecha = True
        imagen = base64.b64encode(archivo.read_bytes()).decode("ascii")
        reporte.extras = getattr(reporte, "extras", []) + [extras.png(imagen, "Captura")]
    except Exception as error:
        print(f"[AVISO] No se pudo capturar: {error}")
        
def pytest_html_report_title(report):
    report.title = "Reporte de pruebas Selenium - Sistema de Control de Autobuses"