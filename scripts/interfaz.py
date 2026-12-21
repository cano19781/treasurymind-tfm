"""Arranca la interfaz web del prototipo en http://127.0.0.1:8501.

Uso (desde la raíz del proyecto o desde PyCharm):
    python scripts/interfaz.py                                   # con el mecanismo de control (requisito 4)
    python scripts/interfaz.py --control config/control_rashomon.json --modo abstencion
    python scripts/interfaz.py --sin-control --config config/piloto_120.json   # una sola configuración

Con el mecanismo de control cada pregunta se responde con las cuatro configuraciones del conjunto Rashomon
(cuatro veces más llamadas al modelo que con una sola configuración).
"""
import argparse
import json
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from dotenv import load_dotenv  # noqa: E402

from treasurymind.llm import VARIABLES_CLAVE  # noqa: E402
from treasurymind.control import MODOS, AsistenteControlado  # noqa: E402
from treasurymind.servicio import Asistente  # noqa: E402
from treasurymind.web import servir  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--control", default="config/control_rashomon.json", help="configuraciones, umbral y modo del mecanismo de control")
    ap.add_argument("--modo", choices=MODOS, help="sustituye el modo del fichero de control (aviso o abstencion)")
    ap.add_argument("--sin-control", action="store_true", help="responde solo con la configuración indicada en --config")
    ap.add_argument("--config", default="config/agente_haiku_120.json", help="configuración única (con --sin-control)")
    ap.add_argument("--puerto", type=int, default=8501)
    args = ap.parse_args()

    load_dotenv(RAIZ / ".env")
    if args.sin_control:
        cfgs = [json.loads((RAIZ / args.config).read_text(encoding="utf-8"))]
    else:
        cfg_control = json.loads((RAIZ / args.control).read_text(encoding="utf-8"))
        if args.modo:
            cfg_control["modo"] = args.modo
        cfgs = [json.loads((RAIZ / "config" / f"{n}.json").read_text(encoding="utf-8"))
                for n in cfg_control["configuraciones"]]
    for variable in {VARIABLES_CLAVE[c.get("proveedor", "anthropic")] for c in cfgs}:
        if not os.environ.get(variable):
            sys.exit(f"Falta la clave {variable}: añádela al fichero .env (véase .env.example).")
    asistente = Asistente(RAIZ, cfgs[0]) if args.sin_control else AsistenteControlado.desde_config(RAIZ, cfg_control)
    servir(asistente, args.puerto)


if __name__ == "__main__":
    main()
