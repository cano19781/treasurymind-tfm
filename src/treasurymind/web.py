"""Interfaz web ligera del prototipo, construida solo con la biblioteca estándar de Python.

La página se genera en el servidor: el usuario escribe una pregunta, el servidor genera y ejecuta la
consulta SQL, y devuelve la respuesta junto con la consulta ejecutada (requisito 2), la configuración
utilizada y el consumo (requisitos 5 y 10). Si el mecanismo de control está activo, muestra además si las
demás configuraciones del conjunto Rashomon coinciden con la respuesta y advierte al usuario o se abstiene
cuando no lo hacen (requisito 4). Solo escucha en la propia máquina (127.0.0.1).
"""
import html
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

from .servicio import MAX_FILAS_MOSTRADAS, Asistente, Respuesta

CSS = """
:root { --azul: #0098CD; --azul-osc: #006E96; --gris: #5F6B76; --borde: #D9DEE3; --fondo: #F5F7F9; }
* { box-sizing: border-box; }
body { margin: 0; font-family: "Segoe UI", Calibri, Arial, sans-serif; background: var(--fondo); color: #1F2A33; }
header { background: var(--azul); color: #fff; padding: 14px 28px; display: flex; align-items: baseline; gap: 16px; }
header h1 { margin: 0; font-size: 22px; font-weight: 600; }
header span { font-size: 14px; opacity: .9; }
main { max-width: 1180px; margin: 22px auto; padding: 0 20px; }
.tarjeta { background: #fff; border: 1px solid var(--borde); border-radius: 8px; padding: 18px 20px; margin-bottom: 16px; }
.tarjeta h2 { margin: 0 0 10px; font-size: 15px; color: var(--azul-osc); text-transform: uppercase; letter-spacing: .4px; }
form { display: flex; gap: 10px; }
input[type=text] { flex: 1; font-size: 16px; padding: 10px 12px; border: 1px solid #B8C2CC; border-radius: 6px; }
button { background: var(--azul); color: #fff; border: 0; border-radius: 6px; padding: 10px 22px; font-size: 16px; cursor: pointer; }
button:hover { background: var(--azul-osc); }
.ejemplos { margin-top: 10px; font-size: 13px; color: var(--gris); }
.ejemplos a { color: var(--azul-osc); text-decoration: none; margin-right: 14px; display: inline-block; margin-top: 4px; }
.ejemplos a:hover { text-decoration: underline; }
.pregunta { font-size: 17px; margin: 0 0 6px; }
.meta { font-size: 13px; color: var(--gris); }
.estado { display: inline-block; padding: 3px 10px; border-radius: 12px; font-size: 13px; font-weight: 600; }
.ok { background: #E3F4EA; color: #1E6B3A; } .error { background: #FDE7E9; color: #9C1C28; } .aviso { background: #FFF4D6; color: #7A5B00; }
pre { background: #1F2A33; color: #E8EEF3; padding: 14px; border-radius: 6px; overflow-x: auto; font-size: 13px; line-height: 1.45; margin: 0; }
table { border-collapse: collapse; width: 100%; font-size: 14px; }
th { background: #EAF6FB; color: var(--azul-osc); text-align: left; padding: 7px 10px; border-bottom: 2px solid var(--azul); }
td { padding: 6px 10px; border-bottom: 1px solid var(--borde); }
th.num { text-align: right; }
td.num { text-align: right; font-variant-numeric: tabular-nums; }
.rejilla { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.dato { font-size: 13px; color: var(--gris); margin: 2px 0; } .dato b { color: #1F2A33; font-weight: 600; }
.fiab { border-left: 6px solid; padding: 12px 16px; border-radius: 6px; margin-top: 12px; font-size: 15px; }
.fiab.si { border-color: #2E8B57; background: #EEF8F1; } .fiab.no { border-color: #D99A00; background: #FFF8E5; }
.fiab b { display: block; margin-bottom: 3px; }
.lista-conf { font-size: 13px; margin: 6px 0 0; padding-left: 18px; } .lista-conf li { margin: 2px 0; }
details summary { cursor: pointer; color: var(--azul-osc); font-size: 14px; margin-top: 8px; }
footer { text-align: center; font-size: 12px; color: var(--gris); margin: 10px 0 24px; }
"""


def _formatear(v) -> tuple[str, bool]:
    """Devuelve el texto de una celda y si es numérica (formato español)."""
    if v is None:
        return "—", False
    if isinstance(v, bool):
        return ("Sí" if v else "No"), False
    if isinstance(v, int):
        texto = f"{v:,}" if abs(v) >= 10000 else str(v)
        return texto.replace(",", "."), True
    if isinstance(v, float):
        return f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."), True
    return str(v), False


def _tabla(r: Respuesta) -> str:
    if not r.columnas:
        return "<p>La consulta no ha devuelto columnas.</p>"
    numericas = [bool(r.filas) and all(v is None or (isinstance(v, (int, float)) and not isinstance(v, bool))
                                       for v in (f[j] for f in r.filas)) for j in range(len(r.columnas))]
    cab = "".join(f'<th class="num">{html.escape(str(c))}</th>' if numericas[j] else f"<th>{html.escape(str(c))}</th>"
                  for j, c in enumerate(r.columnas))
    filas = []
    for f in r.filas:
        celdas = []
        for v in f:
            texto, num = _formatear(v)
            celdas.append(f'<td class="num">{html.escape(texto)}</td>' if num else f"<td>{html.escape(texto)}</td>")
        filas.append("<tr>" + "".join(celdas) + "</tr>")
    nota = ""
    if r.total_filas > MAX_FILAS_MOSTRADAS:
        nota = f'<p class="meta">Se muestran las primeras {MAX_FILAS_MOSTRADAS} de {r.total_filas} filas.</p>'
    if not r.filas:
        return "<p>La consulta se ha ejecutado correctamente, pero no ha devuelto filas.</p>"
    return f"<table><thead><tr>{cab}</tr></thead><tbody>{''.join(filas)}</tbody></table>{nota}"


def _respuesta(r: Respuesta) -> str:
    c = r.control
    if r.estado == "ok":
        estado = f'<span class="estado ok">Consulta ejecutada · {r.total_filas} fila{"s" if r.total_filas != 1 else ""}</span>'
        cuerpo = _tabla(r)
        if c is not None and not c.fiable and c.modo == "abstencion":
            cuerpo = ("<p>El asistente se abstiene de presentar este resultado como respuesta, porque las configuraciones "
                      "del conjunto Rashomon no coinciden. Precise la pregunta o revise la consulta SQL.</p>"
                      f"<details><summary>Ver el resultado no verificado</summary>{cuerpo}</details>")
    else:
        clase = "aviso" if r.estado == "rechazada" else "error"
        estado = f'<span class="estado {clase}">{"Consulta rechazada" if r.estado == "rechazada" else "Error"}</span>'
        cuerpo = f"<p>{html.escape(r.mensaje)}</p><p class='meta'>No se muestra ningún resultado (requisito 8).</p>"
    sql = html.escape(r.sql) if r.sql else "(no se ha generado ninguna consulta)"
    return f"""
<section class="tarjeta">
  <p class="pregunta"><b>Pregunta:</b> {html.escape(r.pregunta)}</p>
  {estado}
  {_fiabilidad(r)}
</section>
<section class="tarjeta"><h2>Resultado</h2>{cuerpo}</section>
<div class="rejilla">
  <section class="tarjeta"><h2>Consulta SQL ejecutada</h2><pre>{sql}</pre></section>
  <section class="tarjeta"><h2>Trazabilidad</h2>
    <p class="dato"><b>Configuración:</b> {html.escape(r.configuracion)}</p>
    <p class="dato"><b>Modelo devuelto por la API:</b> {html.escape(r.modelo or '—')}</p>
    <p class="dato"><b>Pasos del ciclo:</b> {r.pasos} llamadas al modelo · {r.llamadas_herramientas} a herramientas</p>
    <p class="dato"><b>Tokens:</b> {_formatear(r.tokens_entrada)[0]} de entrada · {_formatear(r.tokens_salida)[0]} de salida</p>
    <p class="dato"><b>Tiempo de respuesta:</b> {f"{r.latencia_ms / 1000:.1f}".replace(".", ",")} s</p>
    <p class="dato"><b>Fecha:</b> {html.escape(r.fecha.replace('T', ' '))}</p>
    <p class="dato"><b>Acceso a datos:</b> solo lectura; la transacción se deshace tras cada consulta</p>
    {_traza_control(r)}
  </section>
</div>"""


def _fiabilidad(r: Respuesta) -> str:
    """Aviso del mecanismo de control (requisito 4)."""
    c = r.control
    if c is None or r.estado != "ok":
        return ""
    total = c.alternativas
    if c.fiable:
        return (f'<div class="fiab si"><b>Respuesta verificada</b>Las {total} configuraciones alternativas del conjunto '
                f'Rashomon obtienen el mismo resultado.</div>')
    titulo = "El asistente se abstiene" if c.modo == "abstencion" else "Aviso de fiabilidad: resultado no verificado"
    k = c.coincidencias
    if k == 0:
        cuantas = f"Ninguna de las {total} configuraciones alternativas obtiene"
    else:
        cuantas = f"Solo {k} de las {total} configuraciones alternativas {'obtiene' if k == 1 else 'obtienen'}"
    return (f'<div class="fiab no"><b>{titulo}</b>{cuantas} '
            f'el mismo resultado, por lo que la respuesta puede no ser correcta. Revise la consulta SQL o precise '
            f'la pregunta (por ejemplo, el periodo, la medida o el número de elementos que desea obtener).'
            f'{_lista_conf(c)}</div>')


def _etiqueta(nombre: str, i: int) -> str:
    """Nombre legible de una configuración (p. ej., exp_agente_haiku_fs_ddl -> «Alternativa 1: con ejemplos, esquema DDL»)."""
    partes = nombre.lower().split("_")
    rasgos = []
    if "fs" in partes:
        rasgos.append("con ejemplos")
    elif "zs" in partes:
        rasgos.append("sin ejemplos")
    if "ddl" in partes:
        rasgos.append("esquema DDL")
    elif "filas" in partes:
        rasgos.append("esquema con filas de ejemplo")
    return f"Alternativa {i}" + (f": {', '.join(rasgos)}" if rasgos else "")


def _lista_conf(c) -> str:
    items = []
    for i, d in enumerate(c.detalle, 1):
        if d["estado"] != "ok":
            txt = "no ha obtenido resultado (consulta rechazada o con error)"
        else:
            txt = (f'{"coincide" if d["coincide"] else "no coincide"} '
                   f'({d["filas"]} fila{"s" if d["filas"] != 1 else ""})')
        sql = html.escape(d["sql"] or "")
        items.append(f'<li><b title="{html.escape(d["nombre"])}">{html.escape(_etiqueta(d["nombre"], i))}</b>: {txt}'
                     f'<details><summary>Ver su consulta SQL</summary><pre>{sql}</pre></details></li>')
    return f'<ul class="lista-conf">{"".join(items)}</ul>'


def _traza_control(r: Respuesta) -> str:
    c = r.control
    if c is None:
        return '<p class="dato"><b>Mecanismo de control:</b> desactivado</p>'
    return (f'<p class="dato"><b>Mecanismo de control:</b> {c.coincidencias} de {c.alternativas} configuraciones '
            f'alternativas coinciden · umbral τ = {f"{c.tau:g}".replace(".", ",")} · modo {c.modo}</p>'
            f'<p class="dato"><b>Tokens de todas las configuraciones:</b> {_formatear(c.tokens_entrada)[0]} de entrada · '
            f'{_formatear(c.tokens_salida)[0]} de salida</p>')


def pagina(asistente: Asistente, ejemplos: list[str], pregunta: str = "", r: Respuesta | None = None) -> str:
    enlaces = "".join(f'<a href="/?pregunta={html.escape(e, quote=True)}">{html.escape(e)}</a>' for e in ejemplos)
    return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>TreasuryMind AI</title><style>{CSS}</style></head>
<body>
<header><h1>TreasuryMind AI</h1><span>Consulta en lenguaje natural de los datos de Tesorería y Mercados · prototipo con datos sintéticos</span></header>
<main>
<section class="tarjeta">
  <h2>Nueva consulta</h2>
  <form method="get" action="/">
    <input type="text" name="pregunta" value="{html.escape(pregunta, quote=True)}" placeholder="Escribe una pregunta, por ejemplo: ¿Qué instrumentos vencen en 2027?" autofocus>
    <button type="submit">Consultar</button>
  </form>
  <div class="ejemplos">Ejemplos: {enlaces}</div>
</section>
{_respuesta(r) if r else ''}
<footer>TFM · Máster Universitario en Inteligencia Artificial (UNIR) · Datos sintéticos: las entidades son ficticias</footer>
</main></body></html>"""


def servir(asistente: Asistente, puerto: int = 8501):
    ejemplos = asistente.ejemplos(por_tipo=1)

    class Manejador(BaseHTTPRequestHandler):
        def do_GET(self):
            url = urlparse(self.path)
            if url.path != "/":
                self.send_error(404)
                return
            pregunta = (parse_qs(url.query).get("pregunta") or [""])[0].strip()[:1000]
            r = asistente.consultar(pregunta) if pregunta else None
            cuerpo = pagina(asistente, ejemplos, pregunta, r).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(cuerpo)))
            self.end_headers()
            self.wfile.write(cuerpo)

        def log_message(self, formato, *args):  # las consultas ya se registran en registro.jsonl
            pass

    servidor = HTTPServer(("127.0.0.1", puerto), Manejador)
    print(f"Interfaz disponible en http://127.0.0.1:{puerto}  (Ctrl+C para detener)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        servidor.server_close()
        asistente.cerrar()
