"""Loads netlist.csv + settings.json and expands parts into ideal R/L/C. Standard library only."""
import csv, json, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent

def settings():
    return json.loads((ROOT / "config/settings.json").read_text(encoding="utf-8"))

def varactor_cj(v, p):
    return p["CJO_F"] / (1 + v / p["VJ_V"]) ** p["M"]

def circuits(cfg, bias):
    """-> {name: (elements[(ref,kind,n1,n2,value)], ports{num:node})}"""
    par, var = cfg["parasitics_ASSUMED"], cfg["varactor_SMV1233"]
    out = {}
    with open(ROOT / "config/netlist.csv", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            els, ports = out.setdefault(r["circuit"], ([], {}))
            k, a, b, ref = r["type"], r["node1"], r["node2"], r["ref"]
            def add(kind, n1, n2, val, suffix=""):
                els.append((ref + suffix, kind, n1, n2, val))
            if k == "PORT":
                ports[int(r["value"])] = a
            elif k == "R":
                add("R", a, b, float(r["value"]))
            elif k == "L":
                add("L", a, ref + "_x", float(r["value"]))
                add("R", ref + "_x", b, par["ind_series_r_ohm"], "_r")
            elif k == "C":
                add("C", a, ref + "_x", float(r["value"]))
                add("R", ref + "_x", ref + "_y", par["cap_esr_ohm"], "_esr")
                add("L", ref + "_y", b, par["cap_esl_h"], "_esl")
            elif k == "VARACTOR":
                add("L", a, ref + "_x", var["LS_H"], "_ls")
                add("R", ref + "_x", ref + "_y", var["RS_ohm"], "_rs")
                add("C", ref + "_y", b, varactor_cj(bias, var), "_cj")
                add("C", a, b, var["CP_F"], "_cp")
            else:
                raise SystemExit("Unknown type in netlist.csv: " + k)
    return out

def sweep(d):
    n, a, b = d["points"], d["start"], d["stop"]
    return [a * (b / a) ** (i / (n - 1)) for i in range(n)]
