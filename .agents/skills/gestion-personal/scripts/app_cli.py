#!/usr/bin/env python3
"""
CLI para operar la aplicación de Gestión Personal (Finanzas, Domótica, Tenis,
Partidos, Sueldos y Ahorros) directamente contra el backend de Google Apps Script.

Sin dependencias externas (solo biblioteca estándar de Python 3).
Funciona tanto en Antigravity Remote Agents (Linux cloud) como en local (Windows/macOS/Linux).
"""

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ARG_TZ = timezone(timedelta(hours=-3))
FALLBACK_SCRIPT_URL = (
    "https://script.google.com/macros/s/"
    "AKfycbxjVp8zlxI2HCWrKiKf5Lg8RW_X4pmb49yetQN3lDJiTmTBTnASgtGE4TTvYA-95rpn/exec"
)


def resolve_script_url() -> str:
    env_url = os.environ.get("GESTION_PERSONAL_SCRIPT_URL", "").strip()
    if env_url:
        return env_url

    # Buscar scriptURL en index.html del repositorio para evitar duplicación
    repo_root = Path(__file__).resolve().parents[4]
    index_path = repo_root / "index.html"
    if index_path.is_file():
        try:
            text = index_path.read_text(encoding="utf-8", errors="ignore")
            m = re.search(r"const\s+scriptURL\s*=\s*['\"](https://script\.google\.com/[^'\"]+)['\"]", text)
            if m:
                return m.group(1)
        except OSError:
            pass
    return FALLBACK_SCRIPT_URL


def http_get_json(url: str, params: dict | None = None, timeout: int = 30) -> dict:
    if params:
        sep = "&" if "?" in url else "?"
        url = f"{url}{sep}{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"User-Agent": "GestionPersonalCLI/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
    return json.loads(raw)


def http_post_json(url: str, payload: dict, timeout: int = 30) -> dict:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "Content-Type": "text/plain;charset=utf-8",
            "User-Agent": "GestionPersonalCLI/1.0",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {"raw_response": raw[:500]}


def today_arg() -> datetime:
    return datetime.now(ARG_TZ)


def date_str_to_iso_noon_arg(fecha_str: str | None) -> str:
    """Convierte YYYY-MM-DD a ISO UTC equivalente a las 12:00 hora Argentina (T15:00:00.000Z)."""
    if fecha_str:
        dt = datetime.strptime(fecha_str.strip(), "%Y-%m-%d")
        dt = dt.replace(hour=12, minute=0, second=0, microsecond=0, tzinfo=ARG_TZ)
    else:
        now = today_arg()
        dt = now.replace(hour=12, minute=0, second=0, microsecond=0)
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def parse_row_date(val) -> datetime | None:
    if not val:
        return None
    s = str(val).strip()
    try:
        if s.endswith("Z"):
            return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(ARG_TZ)
        return datetime.fromisoformat(s).astimezone(ARG_TZ)
    except ValueError:
        pass
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(s[:10], fmt).replace(tzinfo=ARG_TZ)
        except ValueError:
            continue
    return None


def match_option(value: str, options: list[str]) -> str | None:
    needle = value.strip().lower()
    for opt in options:
        if opt.strip().lower() == needle:
            return opt
    return None


def fmt_ars(amount: float) -> str:
    sign = "-" if amount < 0 else ""
    formatted = f"{abs(amount):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    if formatted.endswith(",00"):
        formatted = formatted[:-3]
    return f"{sign}${formatted}"


# ─── COMANDOS: FINANZAS ──────────────────────────────────────────────────────

def cmd_config(args, script_url: str):
    data = http_get_json(script_url)
    out = {
        "categorias": data.get("categorias", []),
        "metodos": data.get("metodos", []),
        "tiposActivo": data.get("tiposActivo", []),
        "total_movimientos": len(data.get("historico", [])),
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))


def cmd_registrar(args, script_url: str):
    if args.monto <= 0:
        sys.exit("Error: el monto debe ser mayor a 0.")

    # Validar contra categorías y métodos existentes en Config
    cfg = http_get_json(script_url)
    categorias = cfg.get("categorias", [])
    metodos = cfg.get("metodos", [])

    categoria_final = match_option(args.categoria, categorias)
    if not categoria_final:
        if args.nueva_categoria:
            categoria_final = args.categoria.strip()
        else:
            sys.exit(
                f"Error: la categoría '{args.categoria}' no existe en Config.\n"
                f"Categorías válidas: {', '.join(categorias)}\n"
                f"(Usá una de las existentes o pasá --nueva-categoria si el usuario pidió crearla.)"
            )

    metodo_final = ""
    if args.metodo:
        matched_m = match_option(args.metodo, metodos)
        metodo_final = matched_m if matched_m else args.metodo.strip()

    fecha_iso = date_str_to_iso_noon_arg(args.fecha)
    payload = {
        "tipo": args.tipo,
        "categoria": categoria_final,
        "concepto": args.concepto.strip(),
        "monto": float(args.monto),
        "metodo_pago": metodo_final,
        "recurrente": bool(args.recurrente),
        "fecha": fecha_iso,
    }
    resp = http_post_json(script_url, payload)
    print(
        json.dumps(
            {
                "status": resp.get("result", "ok"),
                "registrado": {
                    "fecha": args.fecha or today_arg().strftime("%Y-%m-%d"),
                    "tipo": payload["tipo"],
                    "concepto": payload["concepto"],
                    "categoria": payload["categoria"],
                    "monto": payload["monto"],
                    "monto_fmt": fmt_ars(payload["monto"]),
                    "metodo_pago": payload["metodo_pago"],
                    "recurrente": "Sí" if payload["recurrente"] else "No",
                },
                "backend_response": resp,
            },
            ensure_ascii=False,
            indent=2,
        )
    )


def cmd_ultimos(args, script_url: str):
    data = http_get_json(script_url)
    rows = data.get("historico", [])
    items = []
    for r in rows:
        if len(r) < 5:
            continue
        dt = parse_row_date(r[0])
        fecha_s = dt.strftime("%Y-%m-%d") if dt else str(r[0])
        tipo = str(r[1]).strip()
        concepto = str(r[2]).strip()
        categoria = str(r[3]).strip()
        try:
            monto = float(r[4])
        except (TypeError, ValueError):
            monto = 0.0
        metodo = str(r[5]).strip() if len(r) > 5 else ""
        recurrente = str(r[6]).strip() if len(r) > 6 else "No"

        if args.mes and not fecha_s.startswith(args.mes):
            continue
        if args.tipo and tipo.lower() != args.tipo.lower():
            continue
        if args.categoria and args.categoria.lower() not in categoria.lower():
            continue
        if args.buscar and args.buscar.lower() not in f"{concepto} {categoria} {metodo}".lower():
            continue

        items.append(
            {
                "fecha": fecha_s,
                "tipo": tipo,
                "concepto": concepto,
                "categoria": categoria,
                "monto": monto,
                "monto_fmt": fmt_ars(monto),
                "metodo_pago": metodo,
                "recurrente": recurrente,
            }
        )

    items.reverse()
    items.sort(key=lambda x: x["fecha"], reverse=True)
    print(json.dumps(items[: args.limite], ensure_ascii=False, indent=2))


def cmd_resumen(args, script_url: str):
    data = http_get_json(script_url)
    rows = data.get("historico", [])
    now = today_arg()
    target_prefix = now.strftime("%Y-%m-%d") if args.hoy else (args.mes or now.strftime("%Y-%m"))

    ingresos = 0.0
    gastos = 0.0
    por_cat: dict[str, float] = {}
    count = 0

    for r in rows:
        if len(r) < 5:
            continue
        dt = parse_row_date(r[0])
        if not dt:
            continue
        fecha_s = dt.strftime("%Y-%m-%d")
        if not fecha_s.startswith(target_prefix):
            continue
        tipo = str(r[1]).strip()
        cat = str(r[3]).strip()
        try:
            monto = float(r[4])
        except (TypeError, ValueError):
            continue
        count += 1
        if tipo.lower() == "ingreso":
            ingresos += monto
        else:
            gastos += monto
            por_cat[cat] = por_cat.get(cat, 0.0) + monto

    desglose = [
        {"categoria": k, "total": v, "total_fmt": fmt_ars(v)}
        for k, v in sorted(por_cat.items(), key=lambda kv: kv[1], reverse=True)
    ]
    out = {
        "periodo": target_prefix,
        "movimientos": count,
        "ingresos": ingresos,
        "ingresos_fmt": fmt_ars(ingresos),
        "gastos": gastos,
        "gastos_fmt": fmt_ars(gastos),
        "balance": ingresos - gastos,
        "balance_fmt": fmt_ars(ingresos - gastos),
        "gastos_por_categoria": desglose,
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))


def cmd_eliminar_movimiento(args, script_url: str):
    payload = {
        "accion": "eliminarMovimiento",
        "tipo": args.tipo,
        "concepto": args.concepto.strip(),
        "categoria": args.categoria.strip(),
        "monto": float(args.monto),
    }
    resp = http_post_json(script_url, payload)
    print(json.dumps({"eliminado": payload, "backend_response": resp}, ensure_ascii=False, indent=2))


def cmd_editar_movimiento(args, script_url: str):
    anterior = {
        "tipo": args.ant_tipo,
        "concepto": args.ant_concepto.strip(),
        "categoria": args.ant_categoria.strip(),
        "monto": float(args.ant_monto),
    }
    nuevo = {
        "fecha": date_str_to_iso_noon_arg(args.nvo_fecha),
        "tipo": args.nvo_tipo or args.ant_tipo,
        "concepto": (args.nvo_concepto or args.ant_concepto).strip(),
        "categoria": (args.nvo_categoria or args.ant_categoria).strip(),
        "monto": float(args.nvo_monto if args.nvo_monto is not None else args.ant_monto),
        "metodo": args.nvo_metodo or "",
    }
    if args.nvo_recurrente is not None:
        nuevo["recurrente"] = args.nvo_recurrente.lower() in ("si", "sí", "true", "1")
    payload = {"accion": "editarMovimiento", "anterior": anterior, "nuevo": nuevo}
    resp = http_post_json(script_url, payload)
    print(json.dumps({"editado": nuevo, "backend_response": resp}, ensure_ascii=False, indent=2))


# ─── COMANDOS: DOMÓTICA (SMART LIFE / TUYA) ──────────────────────────────────

def cmd_domotica(args, script_url: str):
    sub = args.dom_cmd
    if sub == "status":
        dispositivo = "Status"
        dom_payload = {"action": "status_sync"}
    elif sub == "enchufe":
        dispositivo = "Enchufe Inteligente"
        if args.timer is not None:
            dom_payload = {"countdown_1": int(args.timer)}
        else:
            dom_payload = {"switch_1": args.estado == "on"}
    elif sub == "aspiradora":
        dispositivo = "Aspiradora Robot"
        dom_payload = {"command": args.accion}
        if args.modo:
            dom_payload["mode"] = args.modo
        if args.succion:
            dom_payload["suction"] = args.succion
    elif sub == "aire":
        dispositivo = "Aire Acondicionado"
        dom_payload = {
            "power": args.estado == "on",
            "mode": args.modo,
            "temp": int(args.temp),
            "fan": args.fan,
        }
    elif sub == "tv":
        dispositivo = "TV Android"
        dom_payload = {"key": args.tecla}
    elif sub == "escena":
        dispositivo = "Escena"
        dom_payload = {"scene": args.nombre}
    else:
        sys.exit(f"Subcomando de domótica no soportado: {sub}")

    resp = http_post_json(
        script_url,
        {
            "accion": "domoticaSmartLife",
            "dispositivo": dispositivo,
            "payload": dom_payload,
        },
    )
    print(json.dumps(resp, ensure_ascii=False, indent=2))


# ─── COMANDOS: TENIS / PARTIDOS / SUELDOS / AHORROS ──────────────────────────

def cmd_tenis(args, script_url: str):
    if args.sub == "listar":
        data = http_get_json(script_url, {"sheet": "tenis"})
        print(json.dumps(data, ensure_ascii=False, indent=2))
    elif args.sub == "registrar":
        payload = {
            "accion": "guardarTenis",
            "fecha": args.fecha or today_arg().strftime("%Y-%m-%d"),
            "torneo": args.torneo,
            "categoria": args.categoria,
            "instancia": args.instancia,
            "rival": args.rival,
            "resultado": args.resultado,
            "ganado": args.ganado,
        }
        resp = http_post_json(script_url, payload)
        print(json.dumps({"registrado": payload, "backend_response": resp}, ensure_ascii=False, indent=2))


def cmd_partidos(args, script_url: str):
    if args.sub == "listar":
        data = http_get_json(script_url, {"sheet": "partidos"})
        print(json.dumps(data, ensure_ascii=False, indent=2))
    elif args.sub == "registrar":
        row = [
            args.fecha or today_arg().strftime("%Y-%m-%d"),
            args.equipo,
            args.torneo,
            args.rival,
            args.estadio,
            int(args.gf),
            int(args.gc),
        ]
        resp = http_post_json(script_url, {"accion": "guardarPartido", "data": row})
        print(json.dumps({"registrado": row, "backend_response": resp}, ensure_ascii=False, indent=2))


def cmd_sheet_list(sheet_name: str, script_url: str):
    data = http_get_json(script_url, {"sheet": sheet_name})
    print(json.dumps(data, ensure_ascii=False, indent=2))


# ─── PARSER PRINCIPAL ────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="CLI Gestión Personal (Google Apps Script)")
    sub = p.add_subparsers(dest="command", required=True)

    # config
    sub.add_parser("config", help="Lista categorías, métodos de pago y tipos de activo actuales")

    # registrar
    p_reg = sub.add_parser("registrar", help="Registra un nuevo gasto o ingreso")
    p_reg.add_argument("--tipo", choices=["Gasto", "Ingreso"], default="Gasto")
    p_reg.add_argument("--monto", type=float, required=True)
    p_reg.add_argument("--concepto", required=True)
    p_reg.add_argument("--categoria", required=True)
    p_reg.add_argument("--metodo", default="")
    p_reg.add_argument("--fecha", default=None, help="YYYY-MM-DD (por defecto hoy en Argentina)")
    p_reg.add_argument("--recurrente", action="store_true")
    p_reg.add_argument("--nueva-categoria", action="store_true", help="Permite crear una categoría nueva")

    # ultimos
    p_ult = sub.add_parser("ultimos", help="Muestra los últimos movimientos")
    p_ult.add_argument("--limite", type=int, default=10)
    p_ult.add_argument("--mes", default=None, help="Filtrar por YYYY-MM")
    p_ult.add_argument("--tipo", choices=["Gasto", "Ingreso"], default=None)
    p_ult.add_argument("--categoria", default=None)
    p_ult.add_argument("--buscar", default=None)

    # resumen
    p_res = sub.add_parser("resumen", help="Calcula resumen de ingresos, gastos y desglose")
    p_res.add_argument("--mes", default=None, help="YYYY-MM (por defecto mes actual en Argentina)")
    p_res.add_argument("--hoy", action="store_true", help="Resumen solo del día de hoy")

    # eliminar-movimiento
    p_del = sub.add_parser("eliminar-movimiento", help="Elimina el movimiento más reciente que coincida")
    p_del.add_argument("--tipo", choices=["Gasto", "Ingreso"], required=True)
    p_del.add_argument("--concepto", required=True)
    p_del.add_argument("--categoria", required=True)
    p_del.add_argument("--monto", type=float, required=True)

    # editar-movimiento
    p_ed = sub.add_parser("editar-movimiento", help="Edita un movimiento existente")
    p_ed.add_argument("--ant-tipo", choices=["Gasto", "Ingreso"], required=True)
    p_ed.add_argument("--ant-concepto", required=True)
    p_ed.add_argument("--ant-categoria", required=True)
    p_ed.add_argument("--ant-monto", type=float, required=True)
    p_ed.add_argument("--nvo-fecha", default=None, help="YYYY-MM-DD")
    p_ed.add_argument("--nvo-tipo", choices=["Gasto", "Ingreso"], default=None)
    p_ed.add_argument("--nvo-concepto", default=None)
    p_ed.add_argument("--nvo-categoria", default=None)
    p_ed.add_argument("--nvo-monto", type=float, default=None)
    p_ed.add_argument("--nvo-metodo", default=None)
    p_ed.add_argument("--nvo-recurrente", default=None, help="si|no")

    # domotica
    p_dom = sub.add_parser("domotica", help="Controla dispositivos Smart Life / Tuya")
    dom_sub = p_dom.add_subparsers(dest="dom_cmd", required=True)
    dom_sub.add_parser("status", help="Verifica estado del enchufe y aspiradora en Tuya Cloud")

    d_plug = dom_sub.add_parser("enchufe", help="Controla el enchufe inteligente")
    d_plug.add_argument("--estado", choices=["on", "off"], default="on")
    d_plug.add_argument("--timer", type=int, default=None, help="Cuenta regresiva en segundos")

    d_vac = dom_sub.add_parser("aspiradora", help="Controla la aspiradora robot")
    d_vac.add_argument("--accion", choices=["start", "pause", "charge_go", "seek"], required=True)
    d_vac.add_argument("--modo", default=None)
    d_vac.add_argument("--succion", default=None)

    d_ac = dom_sub.add_parser("aire", help="Controla el aire acondicionado IR")
    d_ac.add_argument("--estado", choices=["on", "off"], default="on")
    d_ac.add_argument("--modo", choices=["cool", "heat", "auto", "fan", "dry"], default="cool")
    d_ac.add_argument("--temp", type=int, default=24)
    d_ac.add_argument("--fan", choices=["auto", "low", "med", "high"], default="auto")

    d_tv = dom_sub.add_parser("tv", help="Envía una tecla IR al televisor")
    d_tv.add_argument(
        "--tecla",
        choices=["power", "mute", "vol_up", "vol_down", "home", "up", "down", "left", "right", "ok", "back", "netflix", "youtube"],
        required=True,
    )

    d_esc = dom_sub.add_parser("escena", help="Ejecuta una escena rápida multi-dispositivo")
    d_esc.add_argument("--nombre", choices=["llegue_casa", "salir_casa", "modo_cine", "apagar_todo"], required=True)

    # tenis
    p_ten = sub.add_parser("tenis", help="Gestiona partidos de tenis")
    ten_sub = p_ten.add_subparsers(dest="sub", required=True)
    ten_sub.add_parser("listar")
    t_reg = ten_sub.add_parser("registrar")
    t_reg.add_argument("--fecha", default=None)
    t_reg.add_argument("--torneo", default="")
    t_reg.add_argument("--categoria", default="")
    t_reg.add_argument("--instancia", default="")
    t_reg.add_argument("--rival", required=True)
    t_reg.add_argument("--resultado", required=True)
    t_reg.add_argument("--ganado", action="store_true")

    # partidos
    p_par = sub.add_parser("partidos", help="Gestiona partidos de fútbol asistidos")
    par_sub = p_par.add_subparsers(dest="sub", required=True)
    par_sub.add_parser("listar")
    pa_reg = par_sub.add_parser("registrar")
    pa_reg.add_argument("--fecha", default=None)
    pa_reg.add_argument("--equipo", default="Boca Juniors")
    pa_reg.add_argument("--torneo", default="")
    pa_reg.add_argument("--rival", required=True)
    pa_reg.add_argument("--estadio", default="")
    pa_reg.add_argument("--gf", type=int, required=True)
    pa_reg.add_argument("--gc", type=int, required=True)

    # sueldos / ahorros / operaciones
    sub.add_parser("sueldos", help="Lista el historial de sueldos")
    sub.add_parser("ahorros", help="Lista tenencias de ahorros")
    sub.add_parser("operaciones", help="Lista operaciones de compra/venta")

    return p


def main():
    parser = build_parser()
    args = parser.parse_args()
    script_url = resolve_script_url()

    try:
        if args.command == "config":
            cmd_config(args, script_url)
        elif args.command == "registrar":
            cmd_registrar(args, script_url)
        elif args.command == "ultimos":
            cmd_ultimos(args, script_url)
        elif args.command == "resumen":
            cmd_resumen(args, script_url)
        elif args.command == "eliminar-movimiento":
            cmd_eliminar_movimiento(args, script_url)
        elif args.command == "editar-movimiento":
            cmd_editar_movimiento(args, script_url)
        elif args.command == "domotica":
            cmd_domotica(args, script_url)
        elif args.command == "tenis":
            cmd_tenis(args, script_url)
        elif args.command == "partidos":
            cmd_partidos(args, script_url)
        elif args.command in ("sueldos", "ahorros", "operaciones"):
            cmd_sheet_list(args.command, script_url)
    except urllib.error.HTTPError as e:
        sys.exit(f"Error HTTP {e.code}: {e.reason}")
    except urllib.error.URLError as e:
        sys.exit(f"Error de red al conectar con Apps Script: {e.reason}")


if __name__ == "__main__":
    main()
