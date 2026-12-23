#!/usr/bin/env python3
"""Genera el BOM para la herramienta de BOM de LCSC (https://www.lcsc.com/bom).

Referencias y cantidades salen del esquemático (kicad-cli). Con --live se consultan
existencias y precios de LCSC. El modo predeterminado usa la copia local del catálogo
JLCPCB/LCSC del MCP de KiCad, configurada con JLCPCB_DB, y deja en blanco los datos
de los códigos que no estén en esa copia.

Incluye los componentes que se montan en la placa, con la cantidad de una placa
(columna Quantity), y al final los cinco sensores Hall del cabezal. La columna "LCSC Min. Order" indica el pedido mínimo de LCSC;
la herramienta de BOM de LCSC lo ajusta sola al subir el archivo. Las piezas que van
fuera de la placa y no son de LCSC (batería, cable del broche, dupont e imanes) no están aquí.

Uso, desde PCB:  python3 BOM/bom_lcsc.py --live
"""
import argparse
import csv
from datetime import date
import io
import json
import os
import re
import sqlite3
import subprocess
import tempfile
import time
from urllib.error import URLError
from urllib.request import Request, urlopen
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.dirname(HERE)
SCH = os.path.join(PCB, "anemometro.kicad_sch")
CSV = os.path.join(HERE, "BOM_LCSC.csv")
DB = os.environ.get("JLCPCB_DB", os.path.expanduser("~/Library/Application Support/kicad-mcp/jlcpcb_parts.db"))
KICAD_CLI = os.environ.get("KICAD_CLI", "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli")

# Valor en el esquemático -> (código LCSC, nota). El código también está en el campo LCSC de cada símbolo.
PARTES = {
    "9 V DC": ("C720557", "DC-005, 5,5 x 2,1 mm, positivo al centro. Lleva un cable de broche de 9 V a conector de barril"),
    **{v: ("C49257", "Tira de 3 pines macho a 2,54 mm. J2 a J6 van a los sensores y J7 es el de calibración")
       for v in ("VEL", "A", "B", "C", "D", "CALIBRAR")},
    "ENCENDIDO": ("C393937", "SHOU HAN SK12D07VG4, deslizante acodado, palanca de 4 mm"),
    "B5819W": ("C8598", "Schottky 40 V 1 A, SOD-123"),
    "MCP1703T-5002E/MB": ("C27288", "Microchip, 5 V 250 mA, SOT-89"),
    "TLC555IDR": ("C6987", "TI, temporizador CMOS, SOIC-8. No sirve un NE555 común"),
    "XD4553": ("C707080", "XINLUDA, equivalente al MC14553, DIP-16. Alternativa: XD14553 (C561272)"),
    "CD4511BNSR": ("C2653686", "TI, SOP-16 de 5,3 mm de ancho"),
    "SN74HC139DR": ("C132996", "TI, SOIC-16"),
    "SN74HC11DR": ("C7643", "TI, tres AND de 3 entradas, SOIC-14"),
    "SN74HC08DR": ("C337768", "TI, cuatro AND de 2 entradas, SOIC-14"),
    "AO3401A": ("C15127", "MOSFET de canal P, SOT-23"),
    "MMBT3906": ("C7420354", "PNP, SOT-23"),
    "4 x 330": ("C12018", "UNI-ROYAL, red de 4 resistencias 0603, 5 %"),
    "4 x 680": ("C12035", "UNI-ROYAL, red de 4 resistencias 0603, 5 %"),
    "4 x 10k": ("C29718", "UNI-ROYAL, red de 4 resistencias 0603, 5 %"),
    "10k": ("C17414", "UNI-ROYAL 1 %, 0805"),
    "2M": ("C49190461", "3296W, 25 vueltas, ajuste superior. Alternativa: C48997931"),
    "1.2M": ("C17380", "UNI-ROYAL 1 %, 0805"),
    "1k": ("C17513", "UNI-ROYAL 1 %, 0805"),
    "47k": ("C17713", "UNI-ROYAL 1 %, 0805"),
    "22k": ("C17560", "UNI-ROYAL 1 %, 0805"),
    "1u 63V": ("C3975271", "Película de poliéster, patas a 5 mm; fija la ventana de medida. No usar cerámico. Alternativa: WIMA MKS2 (C92673)"),
    "10u 25V": ("C15850", "Samsung X5R, 0805"),
    "10n": ("C52278", "X7R 50 V, 0805"),
    "1n": ("C46553", "X7R 50 V, 0805"),
    "220p": ("C1805", "C0G 50 V, 0805"),
    "100p": ("C82028", "C0G 50 V, 0805"),
    "100n": ("C1711", "Samsung X7R 50 V, 0805"),
    "SP420561N": ("C98928", "Display rojo de 3 dígitos de 14,2 mm, cátodo común"),
    "FJ3291BH": ("C10905", "Display rojo de 2 letras de 16 segmentos, 10 mm, ánodo común"),
}

# Piezas del cabezal: van en los cables de los conectores J2 a J6, no en la placa.
CABEZAL = [("C7496519", 5, "SENSORES (5)", "SS41F", "TO-92S", "Hall con memoria (latch), uno de velocidad y cuatro de dirección, fuera de la placa. Alternativa: Honeywell SS41F (C134475)")]

POR_HUELLA = {}
IDENTIDAD = {}


def precio(escalones, cantidad):
    """Precio unitario del escalón que corresponde; si el siguiente sale más barato en total, lo usa."""
    escalones = sorted((e["qty"], e["price"]) for e in escalones)
    pedido = max(cantidad, escalones[0][0])
    unitario = [u for q, u in escalones if q <= pedido][-1]
    for q, u in escalones:
        if q > pedido and q * u < pedido * unitario:
            pedido, unitario = q, u
    return pedido, unitario


def componentes():
    """{(valor, huella): [referencias]} de las piezas que van en el BOM del esquemático."""
    with tempfile.TemporaryDirectory() as tmp:
        ruta = os.path.join(tmp, "bom.csv")
        subprocess.run([KICAD_CLI, "sch", "export", "bom", "--fields", "Reference,Value,Footprint",
                        "--group-by", "", "--exclude-dnp", "-o", ruta, SCH], capture_output=True, check=True)
        with open(ruta, encoding="utf-8") as fh:
            salida = fh.read()
    grupos = defaultdict(list)
    for fila in csv.DictReader(io.StringIO(salida)):
        for ref in re.split(r"\s*,\s*", fila["Reference"]):
            grupos[(fila["Value"], fila["Footprint"])].append(ref)
    return grupos


def detalle_lcsc(codigo):
    url = f"https://wmsc.lcsc.com/ftps/wm/product/detail?productCode={codigo}"
    solicitud = Request(url, headers={"Accept": "application/json", "User-Agent": "Mozilla/5.0"})
    with urlopen(solicitud, timeout=12) as respuesta:
        datos = json.load(respuesta)
    producto = datos.get("result") or {}
    if datos.get("code") != 200 or producto.get("productCode") != codigo:
        raise ValueError(f"respuesta sin ficha verificable de {codigo}")
    return producto


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Consulta LCSC directamente")
    args = parser.parse_args()
    con = sqlite3.connect(DB) if os.path.exists(DB) else None
    if con is None and not args.live:
        raise SystemExit(f"No está la base de piezas en {DB}. Indica JLCPCB_DB o usa --live.")
    fecha_local = (
        con.execute("select date(max(last_updated), 'unixepoch') from components").fetchone()[0]
        if con else None
    )
    hoy = date.today().isoformat()
    grupos = componentes()

    def fila_lcsc(codigo, cantidad, refs, valor, huella, nota):
        datos = None
        if args.live:
            try:
                datos = detalle_lcsc(codigo)
            except (URLError, TimeoutError, ValueError) as error:
                print(f"{codigo}: {error}; se consulta la copia local si existe.")
            time.sleep(0.5)
        if datos is not None:
            parte, fabricante = datos["productModel"], datos.get("brandNameEn") or ""
            existencias = datos.get("stockNumber")
            compra_minima = datos.get("minBuyNumber") or 1
            escalones = [
                {"qty": punto["ladder"], "price": punto["usdPrice"]}
                for punto in datos.get("productPriceList") or [] if punto.get("usdPrice") is not None
            ]
            fuente = f"LCSC {hoy}"
        else:
            fila = con.execute(
                "select mfr_part, manufacturer, stock, price_json, datasheet from components where lcsc=?",
                (codigo,),
            ).fetchone() if con else None
            if fila:
                parte, fabricante, existencias, datos_precio, hoja = fila
                if not fabricante and "ti.com" in (hoja or ""):
                    fabricante = "Texas Instruments"
                escalones = json.loads(datos_precio or "[]")
            else:
                parte, fabricante = IDENTIDAD.get(codigo, ("", ""))
                existencias, escalones = None, []
            compra_minima = 1
            fuente = f"Copia JLCPCB {fecha_local}" if fila else "Cotización pendiente"
        # Quantity es lo que lleva una placa; el pedido real respeta el mínimo de LCSC.
        minimo = max(compra_minima, min((p["qty"] for p in escalones), default=1))
        pedido = max(cantidad, minimo)
        unitario = subtotal = compra = ""
        disponibles = [p for p in escalones if existencias is not None and p["qty"] <= existencias]
        if disponibles and existencias >= pedido:
            pedido, importe = precio(disponibles, pedido)
            unitario, subtotal, compra = f"{importe:.4f}", f"{cantidad * importe:.2f}", f"{pedido * importe:.2f}"
        estado = " Agotado." if existencias == 0 else ""
        enlace = f"https://www.lcsc.com/product-detail/{codigo}.html"
        observacion = " ".join(p for p in (nota, f"[{fuente}]{estado}", enlace) if p)
        return [cantidad, codigo, parte, fabricante, refs, valor, huella,
                "" if existencias is None else existencias, unitario, subtotal, pedido, compra, observacion]

    orden = lambda r: (re.sub(r"\d", "", r), int(re.sub(r"\D", "", r) or 0))
    # Una fila por código LCSC: valores distintos con la misma parte (p. ej. J2 y J3) se juntan
    por_codigo = {}
    for (valor, huella), refs in grupos.items():
        entrada = POR_HUELLA.get((valor, huella)) or PARTES.get(valor)
        if entrada is None:
            raise SystemExit(f"Sin código LCSC para {valor} ({huella})")
        codigo, nota = entrada
        g = por_codigo.setdefault(codigo, dict(refs=[], valores=[], huella=huella, nota=nota))
        g["refs"] += refs
        g["valores"].append((min(map(orden, refs)), valor))
    filas = []
    for codigo, g in sorted(por_codigo.items(), key=lambda kv: orden(sorted(kv[1]["refs"], key=orden)[0])):
        refs = sorted(g["refs"], key=orden)
        valores = ", ".join(v for _, v in sorted(g["valores"]))   # en el orden de las referencias
        filas.append(fila_lcsc(codigo, len(refs), ", ".join(refs), valores, g["huella"], g["nota"]))
    en_placa = len(filas), sum(f[0] for f in filas), sum(float(f[9]) for f in filas if f[9])
    for codigo, n, refs, valor, huella, nota in CABEZAL:
        filas.append(fila_lcsc(codigo, n, refs, valor, huella, nota))
    faltan = [f"{f[1]} ({f[7]} < {f[10]})" for f in filas if f[7] == "" or f[7] < f[10]]
    por_placa = sum(float(f[9]) for f in filas if f[9])
    con_minimos = sum(float(f[11]) for f in filas if f[11])
    os.makedirs(os.path.dirname(CSV), exist_ok=True)
    # Encabezados en inglés: son los que la herramienta de BOM de LCSC reconoce sola al subir el archivo
    with open(CSV, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["Quantity", "LCSC Part Number", "Manufacture Part Number", "Manufacturer", "Designator", "Value",
                    "Footprint", "Stock", "Unit Price (USD)", "Subtotal (USD)", "LCSC Min. Order", "Order Cost (USD)", "Nota"])
        w.writerows(filas)
    for f in filas:
        print(f"{f[1]:10} {f[2][:24]:24} x{f[0]:<3} mín.{f[10]:<4} {f[8] or '—':>7} {f[9] or '—':>6} USD  existencias {f[7]}")
    print(f"{en_placa[0]} líneas y {en_placa[1]} componentes en la placa ({en_placa[2]:.2f} USD), más los sensores del cabezal.")
    print(f"Costo de un anemómetro: {por_placa:.2f} USD. Pedido respetando los mínimos de LCSC: {con_minimos:.2f} USD, sin envío.")
    if faltan:
        print("SIN EXISTENCIAS SUFICIENTES:", ", ".join(faltan))
    print(f"Escrito {os.path.relpath(CSV)}")


if __name__ == "__main__":
    main()
