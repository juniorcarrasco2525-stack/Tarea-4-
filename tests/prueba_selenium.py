"""Pruebas Selenium - Sistema de Control de Autobuses.
15 escenarios: 5 historias de usuario 
"""
import random
import re
import urllib.error
import urllib.request
from datetime import date, timedelta
from pathlib import Path

import pytest
from selenium import webdriver
from selenium.common.exceptions import (ElementClickInterceptedException, NoSuchElementException,
                                        StaleElementReferenceException, TimeoutException)
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait


# CONFIGURACIÓN
URL = "http://localhost/autobus-xampp/autobus-web/"    
BASE = Path(__file__).resolve().parent.parent           
EVIDENCIAS = BASE / "evidencias"
(BASE / "reportes").mkdir(exist_ok=True)
for _n in range(1, 6):
    (EVIDENCIAS / f"HU0{_n}").mkdir(parents=True, exist_ok=True)

ESPERA = 10
MSG_EDAD = "El chofer debe ser mayor de edad (18 años o más)."
HU_POR_MODULO = {"login": "HU01", "crear": "HU02", "consultar": "HU03",
                 "actualizar": "HU04", "eliminar": "HU05"}



# FIXTURES Y CAPTURAS AUTOMÁTICAS
@pytest.fixture(scope="session", autouse=True)
def verificar_aplicacion():
    """Comprueba que Apache sirve la aplicación antes de abrir Chrome."""
    try:
        urllib.request.urlopen(URL, timeout=5)
    except urllib.error.HTTPError as e:
        pytest.exit(f"{URL} respondió con error {e.code}. Revise la URL y la carpeta en htdocs.", returncode=2)
    except OSError as e:
        pytest.exit(f"No se pudo abrir {URL} ({e}). Inicie Apache y MySQL en XAMPP.", returncode=2)


def capturar(driver, item):
    """Guarda evidencias/<HU>/<prueba>.png."""
    nombre = re.sub(r"[^0-9A-Za-z_]+", "_", re.sub(r"^test_", "", item.name)).strip("_")
    carpeta = EVIDENCIAS / HU_POR_MODULO.get(nombre.split("_")[0], "HU00")
    carpeta.mkdir(parents=True, exist_ok=True)
    try:
        driver.save_screenshot(str(carpeta / f"{nombre}.png"))
        item.captura_hecha = True
    except Exception as error:
        print(f"[AVISO] No se pudo guardar la captura: {error}")


@pytest.fixture
def driver(request):
    opciones = Options()
    opciones.add_argument("--window-size=1366,900")
    opciones.add_experimental_option("excludeSwitches", ["enable-logging"])
    opciones.add_experimental_option("prefs", {"credentials_enable_service": False,
                                               "profile.password_manager_enabled": False})
    navegador = webdriver.Chrome(options=opciones)   # Selenium Manager descarga ChromeDriver
    yield navegador
    # Respaldo: captura antes de cerrar el navegador si el conftest no la tomó.
    if not getattr(request.node, "captura_hecha", False):
        capturar(navegador, request.node)
    navegador.quit()



# FUNCIONES DE APOYO
_IGNORADAS = (NoSuchElementException, StaleElementReferenceException, ElementClickInterceptedException)


def esperar(driver, segundos=ESPERA):
    return WebDriverWait(driver, segundos, ignored_exceptions=_IGNORADAS)


def fecha_hace_anios(anios, dias_extra=0):
    hoy = date.today()
    try:
        base = hoy.replace(year=hoy.year - anios)
    except ValueError:
        base = hoy.replace(year=hoy.year - anios, day=28)
    return (base + timedelta(days=dias_extra)).isoformat()


def fecha_corta(iso):
    return f"{iso[8:10]}/{iso[5:7]}/{iso[:4]}"


def cedula_unica():
    d = f"{random.randint(0, 10**11 - 1):011d}"
    return f"{d[:3]}-{d[3:10]}-{d[10]}"


def datos_chofer(**cambios):
    datos = {"nombre": "Pedro", "apellido": f"QA{random.randint(100000, 999999)}",
             "fecha": fecha_hace_anios(30), "cedula": cedula_unica()}
    datos.update(cambios)
    return datos


def nombre_completo(d):
    return f"{d['nombre']} {d['apellido']}"


def poner_valor_js(driver, id_campo, valor):
    campo = driver.find_element(By.ID, id_campo)
    driver.execute_script("arguments[0].value = arguments[1];", campo, valor)


def escribir(driver, id_campo, valor):
    """Escribe en el campo; si supera su maxlength usa JS para probar la validación del servidor."""
    campo = driver.find_element(By.ID, id_campo)
    campo.clear()
    if not valor:
        return
    maximo = campo.get_attribute("maxlength")
    if maximo and len(valor) > int(maximo):
        poner_valor_js(driver, id_campo, valor)
    else:
        campo.send_keys(valor)


def valor_campo(driver, id_campo):
    return driver.find_element(By.ID, id_campo).get_attribute("value")


def pulsar(driver, texto, panel="choferes"):
    xpath = f"//section[@id='panel-{panel}']//button[normalize-space()='{texto}']"
    esperar(driver).until(EC.element_to_be_clickable((By.XPATH, xpath))).click()


def ir_a_pestana(driver, clave):
    driver.find_element(By.ID, f"tab-{clave}").click()
    esperar(driver).until(EC.visibility_of_element_located((By.ID, f"panel-{clave}")))


def abrir_login(driver):
    driver.get(URL)
    esperar(driver).until(EC.visibility_of_element_located((By.ID, "login-usuario")))


def iniciar_sesion(driver, usuario, password):
    escribir(driver, "login-usuario", usuario)
    escribir(driver, "login-password", password)
    driver.find_element(By.ID, "btn-login").click()


def entrar_como_admin(driver):
    abrir_login(driver)
    iniciar_sesion(driver, "admin", "admin123")
    esperar(driver).until(EC.visibility_of_element_located((By.ID, "choferes-nombre")))


def esperar_aviso(driver, texto):
    """Espera un aviso con ese texto y devuelve lo que realmente se mostró."""
    try:
        esperar(driver).until(EC.text_to_be_present_in_element((By.ID, "avisos"), texto))
    except TimeoutException:
        pass
    return driver.find_element(By.ID, "avisos").text


def hay_aviso_de_error(driver):
    return bool(driver.find_elements(By.CSS_SELECTOR, "#avisos .aviso-warn"))


def confirmar_dialogo(driver, aceptar=True):
    esperar(driver).until(EC.visibility_of_element_located((By.ID, "dlg-confirmar")))
    valor = "si" if aceptar else "no"
    driver.find_element(By.XPATH, f"//dialog[@id='dlg-confirmar']//button[@value='{valor}']").click()
    esperar(driver).until(EC.invisibility_of_element_located((By.ID, "dlg-confirmar")))


def _xpath_fila(texto, panel="choferes"):
    return f"//section[@id='panel-{panel}']//table//tr[td[normalize-space()='{texto}']]"


def filas_por_cedula(driver, cedula):
    return driver.find_elements(By.XPATH, _xpath_fila(cedula))


def esperar_fila(driver, cedula):
    fila = esperar(driver).until(EC.presence_of_element_located((By.XPATH, _xpath_fila(cedula))))
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", fila)
    return fila


def esperar_sin_fila(driver, cedula):
    esperar(driver).until(EC.invisibility_of_element_located((By.XPATH, _xpath_fila(cedula))))


def celdas_fila(driver, cedula):
    filas = filas_por_cedula(driver, cedula)
    return [td.text for td in filas[0].find_elements(By.TAG_NAME, "td")] if filas else []


def filas_de_la_tabla(driver):
    return driver.find_elements(By.CSS_SELECTOR, "#panel-choferes tbody tr")


def llenar_chofer(driver, d):
    escribir(driver, "choferes-nombre", d["nombre"])
    escribir(driver, "choferes-apellido", d["apellido"])
    poner_valor_js(driver, "choferes-fecha_nacimiento", d["fecha"])   # input type=date: valor ISO
    escribir(driver, "choferes-cedula", d["cedula"])


def registrar_chofer(driver, d):
    llenar_chofer(driver, d)
    pulsar(driver, "Guardar")


def crear_chofer_valido(driver, **cambios):
    d = datos_chofer(**cambios)
    registrar_chofer(driver, d)
    esperar_aviso(driver, "Chofer registrado correctamente.")
    esperar_fila(driver, d["cedula"])
    return d


def seleccionar_chofer(driver, d):
    """Clic en la fila (la app no tiene botón «Editar»): el formulario se llena."""
    def intentar(drv):
        esperar_fila(drv, d["cedula"]).click()
        return valor_campo(drv, "choferes-cedula") == d["cedula"]
    esperar(driver).until(intentar)


def eliminar_chofer_seleccionado(driver, aceptar=True):
    pulsar(driver, "Eliminar")
    confirmar_dialogo(driver, aceptar)


def recargar_choferes(driver):
    ir_a_pestana(driver, "autobuses")
    ir_a_pestana(driver, "choferes")


def choferes_en_servidor(driver):
    """GET /choferes con la sesión del navegador (lista de activos según el servidor)."""
    return driver.execute_async_script("""
        const listo = arguments[arguments.length - 1];
        fetch('api/index.php?ruta=/choferes', {credentials: 'same-origin'})
          .then(r => r.json()).then(listo).catch(e => listo({error: String(e)}));""")


def chofer_en_servidor(driver, cedula):
    lista = choferes_en_servidor(driver)
    if not isinstance(lista, list):
        return None
    return next((c for c in lista if c.get("cedula") == cedula), None)


def eliminar_en_servidor(driver, id_chofer):
    """DELETE sin pasar por la interfaz: simula que OTRA sesión eliminó al chofer."""
    return driver.execute_async_script("""
        const id = arguments[0];
        const listo = arguments[arguments.length - 1];
        fetch('api/index.php?ruta=/choferes/' + id, {method: 'DELETE', credentials: 'same-origin'})
          .then(r => listo(r.status)).catch(e => listo(String(e)));""", id_chofer)


def crear_autobus(driver):
    placa = f"QA{random.randint(100000, 999999)}"
    ir_a_pestana(driver, "autobuses")
    for campo, valor in (("marca", "MarcaQA"), ("modelo", "ModeloQA"), ("placa", placa),
                         ("color", "Azul"), ("anio", "2020")):
        escribir(driver, f"autobuses-{campo}", valor)
    pulsar(driver, "Guardar", panel="autobuses")
    esperar_aviso(driver, "Autobus registrado correctamente.")
    return placa


def _esperar_opcion(driver, id_select, texto):
    esperar(driver).until(lambda d: any(o.text.strip() == texto
                                        for o in Select(d.find_element(By.ID, id_select)).options))


def asignar(driver, d, placa):
    ir_a_pestana(driver, "asignaciones")
    t_chofer = f"{nombre_completo(d)} - {d['cedula']}"
    t_bus = f"MarcaQA ModeloQA ({placa})"
    _esperar_opcion(driver, "asig-chofer", t_chofer)
    _esperar_opcion(driver, "asig-autobus", t_bus)
    Select(driver.find_element(By.ID, "asig-chofer")).select_by_visible_text(t_chofer)
    Select(driver.find_element(By.ID, "asig-autobus")).select_by_visible_text(t_bus)
    ruta = Select(driver.find_element(By.ID, "asig-ruta"))
    libres = [o for o in ruta.options if o.is_enabled() and o.get_attribute("value")]
    if not libres:
        pytest.fail("Precondición: no hay rutas disponibles (finalice asignaciones activas).")
    ruta.select_by_value(libres[0].get_attribute("value"))
    pulsar(driver, "Asignar", panel="asignaciones")
    esperar_aviso(driver, "Asignacion creada correctamente.")


def finalizar_asignacion(driver, nombre):
    ir_a_pestana(driver, "asignaciones")

    def seleccionar(drv):
        fila = drv.find_element(By.XPATH, _xpath_fila(nombre, "asignaciones"))
        drv.execute_script("arguments[0].scrollIntoView({block: 'center'});", fila)
        fila.click()
        return True
    esperar(driver).until(seleccionar)
    pulsar(driver, "Finalizar asignación seleccionada", panel="asignaciones")
    esperar_aviso(driver, "Asignacion finalizada.")


@pytest.fixture
def chofer_con_asignacion(driver, request):
    """Chofer con asignación ACTIVA. Al terminar finaliza la asignación para liberar la ruta."""
    entrar_como_admin(driver)
    d = crear_chofer_valido(driver)
    asignar(driver, d, crear_autobus(driver))
    yield d
    try:
        finalizar_asignacion(driver, nombre_completo(d))
    except Exception as error:
        print(f"[AVISO] No se pudo finalizar la asignación de limpieza: {error}")


# HU01 - INICIAR SESIÓN (3 escenarios)
def test_login_camino_feliz(driver):
    """HU01 · Camino feliz: admin/admin123 entra a Choferes y muestra el nombre completo."""
    abrir_login(driver)
    iniciar_sesion(driver, "admin", "admin123")
    esperar(driver).until(EC.visibility_of_element_located((By.ID, "vista-app")))
    assert "Administrador General" in driver.find_element(By.ID, "usuario-actual").text
    assert driver.find_element(By.ID, "tab-choferes").get_attribute("aria-selected") == "true"
    assert driver.find_element(By.ID, "choferes-nombre").is_displayed()


def test_login_negativo(driver):
    """HU01 · Negativo: credenciales incorrectas -> mensaje de error y se queda en el login."""
    abrir_login(driver)
    iniciar_sesion(driver, "admin", "clave_incorrecta")
    esperar(driver).until(lambda d: d.find_element(By.ID, "login-error").text != "")
    assert driver.find_element(By.ID, "login-error").text == "Usuario o contraseña incorrectos."
    assert driver.find_element(By.ID, "vista-login").is_displayed()
    assert not driver.find_element(By.ID, "vista-app").is_displayed()


def test_login_limites(driver):
    """HU01 · Límites: texto de inyección SQL no da acceso ni rompe la app."""
    abrir_login(driver)
    iniciar_sesion(driver, "' OR '1'='1' -- ", "' OR '1'='1")
    esperar(driver).until(lambda d: d.find_element(By.ID, "login-error").text != "")
    esperar(driver).until(EC.element_to_be_clickable((By.ID, "btn-login")))
    assert driver.find_element(By.ID, "login-error").text == "Usuario o contraseña incorrectos."
    assert driver.find_element(By.ID, "vista-login").is_displayed()
    assert not driver.find_element(By.ID, "vista-app").is_displayed()



# HU02 - REGISTRAR CHOFER (3 escenarios)
def test_crear_camino_feliz(driver):
    """HU02 · Camino feliz: datos válidos -> 'Chofer registrado correctamente.' y aparece en la tabla."""
    d = datos_chofer()
    entrar_como_admin(driver)
    registrar_chofer(driver, d)
    avisos = esperar_aviso(driver, "Chofer registrado correctamente.")
    esperar_fila(driver, d["cedula"])
    assert "Chofer registrado correctamente." in avisos
    assert celdas_fila(driver, d["cedula"])[1:] == [d["nombre"], d["apellido"], fecha_corta(d["fecha"]), d["cedula"]]


def test_crear_negativo(driver):
    """HU02 · Negativo: cédula duplicada -> 'Ya existe un chofer con esa cédula.' y no se duplica."""
    entrar_como_admin(driver)
    primero = crear_chofer_valido(driver)
    segundo = datos_chofer(cedula=primero["cedula"])
    registrar_chofer(driver, segundo)
    avisos = esperar_aviso(driver, "Ya existe un chofer con esa cédula.")
    esperar_fila(driver, primero["cedula"])
    assert "Ya existe un chofer con esa cédula." in avisos
    assert hay_aviso_de_error(driver)
    assert len(filas_por_cedula(driver, primero["cedula"])) == 1


def test_crear_limites(driver):
    """HU02 · Límites: chofer con exactamente 18 años hoy se acepta."""
    d = datos_chofer(fecha=fecha_hace_anios(18))
    entrar_como_admin(driver)
    registrar_chofer(driver, d)
    avisos = esperar_aviso(driver, "Chofer registrado correctamente.")
    esperar_fila(driver, d["cedula"])
    assert "Chofer registrado correctamente." in avisos
    assert celdas_fila(driver, d["cedula"])[3] == fecha_corta(d["fecha"])



# HU03 - CONSULTAR CHOFERES (3 escenarios)
def test_consultar_camino_feliz(driver):
    """HU03 · Camino feliz: la tabla lista los choferes activos con las columnas esperadas."""
    entrar_como_admin(driver)
    d = crear_chofer_valido(driver)
    recargar_choferes(driver)
    esperar_fila(driver, d["cedula"])
    esperar(driver).until(lambda drv: len(filas_de_la_tabla(drv)) == len(choferes_en_servidor(drv)))
    encabezados = [th.text for th in driver.find_elements(By.CSS_SELECTOR, "#panel-choferes table th")]
    assert encabezados == ["ID", "Nombre", "Apellido", "Fecha nac.", "Cedula"]
    assert celdas_fila(driver, d["cedula"])[1:] == [d["nombre"], d["apellido"], fecha_corta(d["fecha"]), d["cedula"]]


def test_consultar_negativo(driver):
    """HU03 · Negativo: un chofer eliminado no se muestra en la tabla ni en la lista de activos."""
    entrar_como_admin(driver)
    d = crear_chofer_valido(driver)
    seleccionar_chofer(driver, d)
    eliminar_chofer_seleccionado(driver)
    esperar_aviso(driver, "Chofer eliminado correctamente.")
    recargar_choferes(driver)
    esperar_sin_fila(driver, d["cedula"])
    assert not filas_por_cedula(driver, d["cedula"])
    assert chofer_en_servidor(driver, d["cedula"]) is None


def test_consultar_limites(driver):
    """HU03 · Límites: nombre y apellido de 50 caracteres se muestran completos en la tabla."""
    entrar_como_admin(driver)
    d = crear_chofer_valido(driver, nombre="N" * 50, apellido="A" * 50)
    recargar_choferes(driver)
    esperar_fila(driver, d["cedula"])
    celdas = celdas_fila(driver, d["cedula"])
    assert celdas[1] == "N" * 50
    assert celdas[2] == "A" * 50



# HU04 - ACTUALIZAR CHOFER (3 escenarios)
def test_actualizar_camino_feliz(driver):
    """HU04 · Camino feliz: seleccionar fila, cambiar el nombre y Actualizar -> 'Chofer actualizado correctamente.'"""
    entrar_como_admin(driver)
    d = crear_chofer_valido(driver)
    seleccionar_chofer(driver, d)
    formulario = [valor_campo(driver, f"choferes-{c}") for c in ("nombre", "apellido", "fecha_nacimiento", "cedula")]
    assert formulario == [d["nombre"], d["apellido"], d["fecha"], d["cedula"]]
    escribir(driver, "choferes-nombre", "Luis")
    pulsar(driver, "Actualizar")
    avisos = esperar_aviso(driver, "Chofer actualizado correctamente.")
    esperar(driver).until(lambda drv: celdas_fila(drv, d["cedula"])[1:2] == ["Luis"])
    assert "Chofer actualizado correctamente." in avisos


def test_actualizar_negativo(driver):
    """HU04 · Negativo: nombre vacío -> error y los datos originales no cambian."""
    entrar_como_admin(driver)
    d = crear_chofer_valido(driver)
    seleccionar_chofer(driver, d)
    escribir(driver, "choferes-nombre", "")
    pulsar(driver, "Actualizar")
    avisos = esperar_aviso(driver, "El nombre es obligatorio.")
    guardado = chofer_en_servidor(driver, d["cedula"])
    assert "El nombre es obligatorio." in avisos
    assert hay_aviso_de_error(driver)
    assert guardado is not None and guardado["nombre"] == d["nombre"]


def test_actualizar_limites(driver):
    """HU04 · Límites: nombre de 51 caracteres se rechaza y uno de 50 se acepta."""
    entrar_como_admin(driver)
    d = crear_chofer_valido(driver)
    seleccionar_chofer(driver, d)

    escribir(driver, "choferes-nombre", "N" * 51)
    pulsar(driver, "Actualizar")
    rechazo = esperar_aviso(driver, "El nombre no puede superar los 50 caracteres.")
    assert "El nombre no puede superar los 50 caracteres." in rechazo
    assert chofer_en_servidor(driver, d["cedula"])["nombre"] == d["nombre"]

    escribir(driver, "choferes-nombre", "N" * 50)
    pulsar(driver, "Actualizar")
    aceptado = esperar_aviso(driver, "Chofer actualizado correctamente.")
    esperar(driver).until(lambda drv: celdas_fila(drv, d["cedula"])[1:2] == ["N" * 50])
    assert "Chofer actualizado correctamente." in aceptado



# HU05 - ELIMINAR CHOFER (3 escenarios)
def test_eliminar_camino_feliz(driver):
    """HU05 · Camino feliz: confirmar el diálogo -> 'Chofer eliminado correctamente.' y desaparece."""
    entrar_como_admin(driver)
    d = crear_chofer_valido(driver)
    seleccionar_chofer(driver, d)
    eliminar_chofer_seleccionado(driver)
    avisos = esperar_aviso(driver, "Chofer eliminado correctamente.")
    esperar_sin_fila(driver, d["cedula"])
    assert "Chofer eliminado correctamente." in avisos
    assert not filas_por_cedula(driver, d["cedula"])
    assert chofer_en_servidor(driver, d["cedula"]) is None


def test_eliminar_negativo(driver, chofer_con_asignacion):
    """HU05 · Negativo: chofer con asignación activa -> 'No se puede eliminar...' y sigue en la tabla."""
    d = chofer_con_asignacion
    mensaje = "No se puede eliminar: el chofer tiene una asignación activa."
    ir_a_pestana(driver, "choferes")
    seleccionar_chofer(driver, d)
    eliminar_chofer_seleccionado(driver)
    avisos = esperar_aviso(driver, mensaje)
    esperar_fila(driver, d["cedula"])
    assert mensaje in avisos
    assert hay_aviso_de_error(driver)
    assert chofer_en_servidor(driver, d["cedula"]) is not None


def test_eliminar_limites(driver):
    """HU05 · Límites: si otra sesión ya lo eliminó, la app muestra un aviso normal, sin error."""
    entrar_como_admin(driver)
    d = crear_chofer_valido(driver)
    seleccionar_chofer(driver, d)
    id_chofer = int(celdas_fila(driver, d["cedula"])[0])
    assert eliminar_en_servidor(driver, id_chofer) == 200     # simula la otra sesión
    eliminar_chofer_seleccionado(driver)
    avisos = esperar_aviso(driver, "Chofer eliminado correctamente.")
    esperar_sin_fila(driver, d["cedula"])
    assert not hay_aviso_de_error(driver)
    assert "inesperado" not in avisos