"""Runs under WINDOWS Python (needs pywin32). Opens AWR, builds schematics, graphs, and simulates.
Usage: build_awr.py [--no-sim]"""
import sys
from circuit import ROOT, settings, circuits, sweep
try:
    import win32com.client
except ImportError:
    sys.exit("pywin32 missing. In Windows run:  py -m pip install pywin32")

def setp(el, name, value):
    el.Parameters(name).ValueAsDouble = value      # SI units

def place(sch, model, x, y, angle=0):
    return sch.Elements.Add(model, x, y, angle)

def label(sch, el, node_index, net):
    n = el.Nodes(node_index)
    if net == "0":
        place(sch, "GND", n.x, n.y)
    else:
        c = place(sch, "NCONN", n.x, n.y)
        c.Parameters("Name").ValueAsString = net

def build(project, name, els, ports, z0, freqs):
    sch = project.Schematics.Add(name)
    for i, (ref, kind, a, b, val) in enumerate(els):
        model, pname = {"R": ("RES", "R"), "L": ("IND", "L"), "C": ("CAP", "C")}[kind]
        el = place(sch, model, 3000 * (i % 4), 3000 * (i // 4))
        setp(el, pname, val)
        label(sch, el, 1, a); label(sch, el, 2, b)
    for num in sorted(ports):
        p = place(sch, "PORT", 3000 * (num - 1), -3000)
        setp(p, "Z", z0)
        label(sch, p, 1, ports[num])
    sch.UseProjectFrequencies = False
    sch.Frequencies.Clear()
    sch.Frequencies.AddMultiple(freqs)
    return sch

def awr_const(app, name):
    tlb = app._oleobj_.GetTypeInfo().GetContainingTypeLib()[0]
    for i in range(tlb.GetTypeInfoCount()):
        ti = tlb.GetTypeInfo(i)
        for j in range(ti.GetTypeAttr().cVars):
            vd = ti.GetVarDesc(j)
            if ti.GetNames(vd.memid)[0] == name:
                return vd.value
    sys.exit("constant not found: " + name)

def main():
    cfg = settings(); z0 = cfg["port_impedance_ohm"]
    awr = win32com.client.Dispatch("MWOApp.MWOffice")
    awr.Visible = True
    awr.New()
    project = awr.Project
    rect = awr_const(awr, "mwGT_Rectangular")
    g_s21 = project.Graphs.Add("RF_S21", rect)
    g_s11 = project.Graphs.Add("RF_S11", rect)
    for bias in cfg["bias_volts"]:
        name = ("RF_%gV" % bias).replace(".", "p")
        build(project, name, *circuits(cfg, bias)["RF"], z0, sweep(cfg["rf_sweep_hz"]))
        g_s21.Measurements.Add(name, "DB(|S(2,1)|)")
        g_s11.Measurements.Add(name, "DB(|S(1,1)|)")
        print("built", name)
    for name, (els, ports) in circuits(cfg, 0).items():
        if not name.startswith("RC"):
            continue
        build(project, name, els, ports, z0, sweep(cfg["rc_sweep_hz"]))
        g = project.Graphs.Add(name + "_Z", rect)
        g.Measurements.Add(name, "DB(|Z(1,1)|)")
        g.Measurements.Add(name, "DB(|Z(2,1)|)")
        print("built", name)
    if "--no-sim" not in sys.argv:
        project.Simulator.Analyze()
    print("Done. Save the project from AWR (File > Save Project As).")

if __name__ == "__main__":
    main()
