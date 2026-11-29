# -*- coding: utf-8 -*-
"""lector_web: abre cualquier página con un Chromium sin ventana y te devuelve lo que se ve.

Sirve para leer páginas que arman su contenido con JavaScript (donde curl o un requests
devuelven la página vacía), para sacar capturas y para depurar qué peticiones hace una página.
Corre en un proceso aparte y sin interfaz, así que no se cuelga junto con tu navegador.

    python lector_web.py <comando> <url>

Comandos:
    texto  <url>              texto visible de la pagina, ya renderizado
    html   <url>              HTML final, despues de que corrio el JS
    foto   <url>              PNG a la carpeta capturas/ junto al archivo
    js     <url> <expresion>  evalua JS en la pagina y devuelve JSON
    red    <url>              cada peticion con su status, para depurar

Opciones:
    --espera load|domcontentloaded|networkidle   (default: load)
    --timeout <ms>            default 30000
    --movil                   viewport 390x844 con user agent de celular
    --ancho N / --alto N      viewport (default 1440x900)
    --completa                la foto toma la pagina entera
    --out <ruta>              destino del PNG
    --max <n>                 corta la salida de texto/html en n caracteres

Requiere: pip install playwright && python -m playwright install chromium
"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

from playwright.sync_api import sync_playwright

ARTEFACTOS = Path(__file__).resolve().parent / "capturas"
UA_ESCRITORIO = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                 "(KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36")
UA_MOVIL = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
            "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")


def opcion(argv, nombre, default=None):
    if nombre in argv:
        i = argv.index(nombre)
        if i + 1 < len(argv):
            valor = argv[i + 1]
            del argv[i:i + 2]
            return valor
        del argv[i]
    return default


def bandera(argv, nombre):
    if nombre in argv:
        argv.remove(nombre)
        return True
    return False


def nombre_archivo(url):
    limpio = re.sub(r"[^a-zA-Z0-9]+", "-", url.split("://")[-1])[:60].strip("-")
    return "{}-{}.png".format(datetime.now().strftime("%Y%m%d-%H%M%S"), limpio or "pagina")


def main():
    argv = sys.argv[1:]
    if not argv or argv[0] in ("-h", "--help", "ayuda"):
        print(__doc__)
        return 0

    espera = opcion(argv, "--espera", "load")
    timeout = int(opcion(argv, "--timeout", "30000"))
    ancho = int(opcion(argv, "--ancho", "1440"))
    alto = int(opcion(argv, "--alto", "900"))
    salida = opcion(argv, "--out")
    maximo = int(opcion(argv, "--max", "0"))
    movil = bandera(argv, "--movil")
    completa = bandera(argv, "--completa")

    if len(argv) < 2:
        print("faltan argumentos. Corre con --help", file=sys.stderr)
        return 2
    comando, url = argv[0], argv[1]
    extra = argv[2] if len(argv) > 2 else None
    if "://" not in url:
        url = "https://" + url

    if movil:
        ancho, alto = 390, 844

    with sync_playwright() as p:
        # El 27-sep-2026 a las 20:46 se vació la carpeta chromium_headless_shell-1234 y la
        # herramienta quedó muerta. Si falta ese binario, usa el Chromium completo en modo
        # headless (channel="chromium"), que viene en la misma instalación de Playwright.
        try:
            navegador = p.chromium.launch(headless=True)
        except Exception:
            navegador = p.chromium.launch(headless=True, channel="chromium")
        contexto = navegador.new_context(
            viewport={"width": ancho, "height": alto},
            user_agent=UA_MOVIL if movil else UA_ESCRITORIO,
            locale="es-CO",
            ignore_https_errors=True,
        )
        pagina = contexto.new_page()
        trafico = []
        if comando == "red":
            pagina.on("response", lambda r: trafico.append(
                {"status": r.status, "metodo": r.request.method, "url": r.url[:180]}))

        try:
            respuesta = pagina.goto(url, wait_until=espera, timeout=timeout)
        except Exception as e:
            print("no cargo: {}".format(e), file=sys.stderr)
            navegador.close()
            return 1

        codigo = respuesta.status if respuesta else 0

        if comando == "texto":
            texto = pagina.evaluate(
                "() => (document.querySelector('main') || document.body).innerText")
            texto = re.sub(r"\n{3,}", "\n\n", texto or "")
            print("[{}] {}\n".format(codigo, pagina.url))
            print(texto[:maximo] if maximo else texto)

        elif comando == "html":
            contenido = pagina.content()
            print(contenido[:maximo] if maximo else contenido)

        elif comando == "foto":
            destino = Path(salida) if salida else ARTEFACTOS / nombre_archivo(url)
            destino.parent.mkdir(parents=True, exist_ok=True)
            pagina.screenshot(path=str(destino), full_page=completa)
            print(str(destino))

        elif comando == "js":
            if not extra:
                print("falta la expresion JS", file=sys.stderr)
                navegador.close()
                return 2
            valor = pagina.evaluate(extra)
            print(json.dumps(valor, ensure_ascii=False, indent=2, default=str))

        elif comando == "red":
            pagina.wait_for_timeout(1500)
            for t in trafico:
                print("{status:>4}  {metodo:<6} {url}".format(**t))

        else:
            print("comando desconocido: {}".format(comando), file=sys.stderr)
            navegador.close()
            return 2

        navegador.close()
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
