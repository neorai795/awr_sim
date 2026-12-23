"""Windows Python. Adds an AXIEM structure to the project that is OPEN in AWR and draws out/em_rf.json.
Does not create a new project, set the stackup, add ports or simulate."""
import json, pathlib, pythoncom, win32com.client
from win32com.client import VARIANT

ROOT = pathlib.Path(__file__).resolve().parent.parent

def awr_const(app, name):
    tlb = app._oleobj_.GetTypeInfo().GetContainingTypeLib()[0]
    for i in range(tlb.GetTypeInfoCount()):
        ti = tlb.GetTypeInfo(i)
        for j in range(ti.GetTypeAttr().cVars):
            vd = ti.GetVarDesc(j)
            if ti.GetNames(vd.memid)[0] == name:
                return vd.value
    raise SystemExit("constant not found: " + name)

def report(label, fn):
    try:
        print(label, fn())
    except Exception as e:
        print(label, "ERROR", e)

polys = json.loads((ROOT / "out/em_rf.json").read_text())
awr = win32com.client.Dispatch("MWOApp.MWOffice")
project = awr.Project
ems = project.EMStructures
name = ems.GetUniqueName("EM_RF")
em = ems.AddEx(name, awr_const(awr, "mwEMS_AwrAxiem"))
print("created", name)

report("set box:", lambda: (setattr(em.Enclosure, "XDimension", 0.025), setattr(em.Enclosure, "YDimension", 0.045), "ok")[2])
done = 0
for p in polys:
    xy = [c + 0.003 for pt in p["xy"] for c in pt]
    try:
        shape = em.Shapes.AddPolygon(xy, "Thick Metal")
        done += 1
        if done == 1:
            report("first shape layer:", lambda: shape.DrawingLayer.Name)
    except Exception as e:
        print("polygon failed:", p["net"], p["ref"], e)
        break
print(f"drawn {done} of {len(polys)}")

# Information needed for the next step (stackup and ports)
report("material layers:", lambda: [(m.Name, m.Thickness, m.DielectricConstant) for m in em.MaterialLayers])
report("materials:", lambda: [m.Name for m in em.Materials])
report("enclosure x,y:", lambda: (em.Enclosure.XDimension, em.Enclosure.YDimension))
report("schematic elements:", lambda: [e.Name for e in em.Schematic.Elements])
report("global elements:", lambda: [e.Name for d in project.GlobalDefinitionDocuments for e in d.Elements])
report("drawing layers:", lambda: [l.Name for l in project.ProcessDefinitions(1).LayerSetup.DrawingLayers][:40])
report("stackup params:", lambda: [(q.Name, q.ValueAsString) for q in em.Schematic.Elements("STACKUP.SUB").Parameters])
