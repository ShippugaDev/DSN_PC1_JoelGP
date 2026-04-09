import os
import re
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

URL_ONPE = "https://consultaelectoral.onpe.gob.pe/inicio"


def limpiar_texto(texto: str) -> str:
    if not texto:
        return ""
    return re.sub(r"\s+", " ", texto).strip()


def extraer_patron(texto: str, patron: str) -> str:
    m = re.search(patron, texto, re.IGNORECASE | re.DOTALL)
    if m:
        return limpiar_texto(m.group(1))
    return ""


def guardar_debug(page, nombre_archivo: str):
    os.makedirs("debug", exist_ok=True)
    try:
        page.screenshot(path=os.path.join("debug", nombre_archivo), full_page=True)
    except Exception:
        pass


def guardar_texto_debug(nombre_archivo: str, contenido: str):
    os.makedirs("debug", exist_ok=True)
    try:
        with open(os.path.join("debug", nombre_archivo), "w", encoding="utf-8") as f:
            f.write(contenido)
    except Exception:
        pass


def partir_ubicacion(ubicacion: str):
    region = ""
    provincia = ""
    distrito = ""

    if ubicacion:
        partes = [x.strip() for x in ubicacion.split("/")]
        if len(partes) > 0:
            region = partes[0]
        if len(partes) > 1:
            provincia = partes[1]
        if len(partes) > 2:
            distrito = partes[2]

    return region, provincia, distrito


def obtener_texto_pagina(page) -> str:
    try:
        return page.locator("body").inner_text(timeout=10000)
    except Exception:
        return ""


def extraer_estado(texto: str) -> str:
    t = texto.upper()
    if "NO ERES MIEMBRO DE MESA" in t:
        return "NO"
    if "ERES MIEMBRO DE MESA" in t:
        return "SI"
    return ""


def extraer_nombre(texto: str) -> str:
    patrones = [
        r"Nombres y Apellidos\s+([A-ZÁÉÍÓÚÑ ]+?)\s+Región / Provincia / Distrito",
        r"Nombres y Apellidos\s+([A-ZÁÉÍÓÚÑ ]+?)\s+Region / Provincia / Distrito",
        r"Nombres y Apellidos\s+([A-ZÁÉÍÓÚÑ ]+?)\s+Tu local de votación",
        r"Nombres y Apellidos\s+([A-ZÁÉÍÓÚÑ ]+?)\s+Tu local de votacion",
    ]
    for patron in patrones:
        valor = extraer_patron(texto, patron)
        if valor:
            return valor
    return ""


def extraer_ubicacion(texto: str) -> str:
    patrones = [
        r"Región / Provincia / Distrito\s+([A-ZÁÉÍÓÚÑ/ ]+?)\s+Tu local de votación",
        r"Region / Provincia / Distrito\s+([A-ZÁÉÍÓÚÑ/ ]+?)\s+Tu local de votación",
        r"Región / Provincia / Distrito\s+([A-ZÁÉÍÓÚÑ/ ]+?)\s+Tu local de votacion",
        r"Region / Provincia / Distrito\s+([A-ZÁÉÍÓÚÑ/ ]+?)\s+Tu local de votacion",
    ]
    for patron in patrones:
        valor = extraer_patron(texto, patron)
        if valor:
            return valor
    return ""


def extraer_numero_mesa(texto: str) -> str:
    return extraer_patron(texto, r"N[°º]\s*de Mesa:\s*(\d+)")


def extraer_numero_orden(texto: str) -> str:
    return extraer_patron(texto, r"N[°º]\s*de Orden:\s*(\d+)")


def extraer_pabellon(texto: str) -> str:
    return extraer_patron(texto, r"Pabell[oó]n\s*(\d+)")


def extraer_piso(texto: str) -> str:
    return extraer_patron(texto, r"Piso\s*(\d+)")


def extraer_aula(texto: str) -> str:
    return extraer_patron(texto, r"Aula\s*(\d+)")


def extraer_local_y_direccion(texto: str):
    lineas = [limpiar_texto(x) for x in texto.splitlines() if limpiar_texto(x)]

    local = ""
    direccion = ""

    for i, linea in enumerate(lineas):
        if "Tu local de votación" in linea or "Tu local de votacion" in linea:
            bloque = lineas[i + 1:i + 20]

            filtradas = []
            for item in bloque:
                may = item.upper()

                if any(x in may for x in [
                    "VER MAPA",
                    "DESCARGAR CROQUIS",
                    "N° DE MESA",
                    "N° DE ORDEN",
                    "PABELL",
                    "PISO",
                    "AULA",
                    "SALIR",
                    "TIEMPO DE SESIÓN",
                    "TIEMPO DE SESION",
                    "CAPACÍTATE",
                    "CAPACITATE"
                ]):
                    continue

                filtradas.append(item)

            partes_local = []
            partes_direccion = []
            modo_direccion = False

            for item in filtradas:
                may = item.upper()

                if "REFERENCIA:" in may:
                    break

                if any(x in may for x in ["CALLE", "JR", "JIRON", "JIRÓN", "AV", "AVENIDA"]):
                    modo_direccion = True

                if modo_direccion:
                    partes_direccion.append(item)
                else:
                    partes_local.append(item)

            local = limpiar_texto(" ".join(partes_local))
            direccion = limpiar_texto(" ".join(partes_direccion))
            break

    return local, direccion


def buscar_input_dni(page):
    selectores = [
        "#mat-input-0",
        'input[placeholder*="DNI"]',
        'input[maxlength="8"]',
        'input[type="tel"]',
        'input'
    ]

    for selector in selectores:
        try:
            loc = page.locator(selector).first
            loc.wait_for(timeout=10000, state="visible")
            return loc
        except Exception:
            continue

    return None


def buscar_boton_consulta(page):
    selectores = [
        "button.button_estilo4.button_consulta",
        "button"
    ]

    for selector in selectores:
        try:
            botones = page.locator(selector)
            total = botones.count()

            for i in range(total):
                b = botones.nth(i)
                try:
                    txt = limpiar_texto(b.inner_text())
                    if b.is_visible() and (txt == "CONSULTAR" or re.search(r"consult", txt, re.I)):
                        return b
                except Exception:
                    continue
        except Exception:
            continue

    return None


def consultar_dni_onpe(dni: str) -> dict:
    resultado = {
        "dni": dni,
        "estado_miembro_mesa": "",
        "nombres_apellidos": "",
        "region": "",
        "provincia": "",
        "distrito": "",
        "ubicacion": "",
        "local_votacion": "",
        "direccion_local": "",
        "numero_mesa": "",
        "numero_orden": "",
        "pabellon": "",
        "piso": "",
        "aula": "",
        "observacion": ""
    }

    headless = os.getenv("HEADLESS", "true").lower() == "true"

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=headless,
            slow_mo=300,
            args=[
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--disable-dev-shm-usage",
                "--disable-gpu",
                "--disable-software-rasterizer",
                "--disable-blink-features=AutomationControlled",
                "--window-size=1440,900"
            ]
        )

        context = browser.new_context(
            viewport={"width": 1440, "height": 900},
            locale="es-PE",
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36"
        )
        page = context.new_page()

        try:
            page.goto(URL_ONPE, wait_until="load", timeout=90000)
            page.wait_for_timeout(8000)

            print("URL actual:", page.url)
            try:
                print("Título:", page.title())
            except Exception:
                print("Título: no disponible")

            guardar_debug(page, f"{dni}_01_inicio.png")
            guardar_texto_debug(f"{dni}_inicio.html", page.content())
            texto_inicio = obtener_texto_pagina(page)
            guardar_texto_debug(f"{dni}_pagina_inicio.txt", texto_inicio)

            input_dni = buscar_input_dni(page)
            if input_dni is None:
                resultado["observacion"] = "No se encontró el campo DNI en Docker."
                return resultado

            input_dni.click()
            page.wait_for_timeout(500)
            input_dni.fill("")
            page.wait_for_timeout(500)
            input_dni.type(dni, delay=100)

            guardar_debug(page, f"{dni}_02_dni_ingresado.png")
            page.wait_for_timeout(1500)

            boton_consulta = buscar_boton_consulta(page)
            if boton_consulta is None:
                resultado["observacion"] = "No se encontró botón de consulta."
                return resultado

            boton_consulta.click()
            page.wait_for_timeout(7000)

            guardar_debug(page, f"{dni}_03_resultado.png")

            texto = obtener_texto_pagina(page)
            guardar_texto_debug(f"{dni}_resultado.txt", texto)

            if "Error interno del servidor" in texto:
                resultado["observacion"] = "ONPE devolvió error interno del servidor."
                return resultado

            resultado["estado_miembro_mesa"] = extraer_estado(texto)
            resultado["nombres_apellidos"] = extraer_nombre(texto)

            ubicacion = extraer_ubicacion(texto)
            resultado["ubicacion"] = ubicacion

            region, provincia, distrito = partir_ubicacion(ubicacion)
            resultado["region"] = region
            resultado["provincia"] = provincia
            resultado["distrito"] = distrito

            local, direccion = extraer_local_y_direccion(texto)
            resultado["local_votacion"] = local
            resultado["direccion_local"] = direccion

            resultado["numero_mesa"] = extraer_numero_mesa(texto)
            resultado["numero_orden"] = extraer_numero_orden(texto)
            resultado["pabellon"] = extraer_pabellon(texto)
            resultado["piso"] = extraer_piso(texto)
            resultado["aula"] = extraer_aula(texto)

            if any([
                resultado["estado_miembro_mesa"],
                resultado["nombres_apellidos"],
                resultado["ubicacion"],
                resultado["local_votacion"],
                resultado["numero_mesa"],
                resultado["numero_orden"]
            ]):
                resultado["observacion"] = "Consulta OK"
            else:
                resultado["observacion"] = "No se pudieron extraer datos del resultado."

        except PlaywrightTimeoutError as e:
            resultado["observacion"] = f"Timeout en consulta: {str(e)}"
        except Exception as e:
            resultado["observacion"] = f"Error en consulta: {str(e)}"
        finally:
            context.close()
            browser.close()

    return resultado