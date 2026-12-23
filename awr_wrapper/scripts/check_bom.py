"""Compares netlist.csv values with a BOM CSV found in inputs/."""
import csv, re, io
from circuit import ROOT

def num(s):
    m = re.match(r"\s*([\d.]+)\s*([pnukM]?)", s)
    return float(m[1]) * {"p":1e-12,"n":1e-9,"u":1e-6,"k":1e3,"M":1e6,"":1}[m[2]] if m else None

files = sorted((ROOT / "inputs").glob("*BOM*.csv"))
if not files:
    print("No BOM in inputs/ - skipping check")
else:
    raw = files[-1].read_bytes()
    text = raw.decode("utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig")
    delim = "\t" if "\t" in text.splitlines()[0] else ","
    bom = {}
    for r in csv.DictReader(io.StringIO(text), delimiter=delim):
        for d in r["Designator"].split(","):
            bom[d.strip().split("_")[0]] = r["Name"]
    bad = 0
    for r in csv.DictReader(open(ROOT / "config/netlist.csv", encoding="utf-8")):
        if r["type"] in "RLC" and r["ref"] in bom:
            v = num(bom[r["ref"]])
            if v is None or abs(v - float(r["value"])) > 0.01 * v:
                print("MISMATCH", r["ref"], "netlist", r["value"], "BOM", bom[r["ref"]]); bad += 1
    print("BOM check:", "OK" if not bad else f"{bad} mismatch(es)")
