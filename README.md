# lector-web

Abre una página con un Chromium sin ventana y te devuelve el texto que se ve, el HTML final, una captura, el resultado de una expresión de JavaScript o la lista de peticiones que hizo.

Sirve para las páginas que arman su contenido con JavaScript, donde `curl` o `requests` te devuelven la página vacía. Corre en un proceso aparte, así que si una página se cuelga no se lleva tu navegador.

## Instalación

```bash
pip install -r requirements.txt
python -m playwright install chromium
```

## Uso

```bash
python lector_web.py texto https://example.com
python lector_web.py html https://example.com --espera networkidle
python lector_web.py foto https://example.com --movil --completa
python lector_web.py js https://example.com "document.title"
python lector_web.py red https://example.com
```

Las capturas quedan en la carpeta `capturas/` junto al script, o donde digas con `--out`.

## Licencia

MIT (archivo LICENSE).

*English: a headless Chromium page reader for JavaScript-heavy pages: rendered text, final HTML, screenshots, JS evaluation and a network log.*
