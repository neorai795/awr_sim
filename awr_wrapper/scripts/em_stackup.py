import win32com.client
awr = win32com.client.Dispatch("MWOApp.MWOffice")
names = [e.Name for e in awr.Project.EMStructures if e.Name.startswith("EM_RF")]
em = awr.Project.EMStructures(names[-1])
el = em.Schematic.Elements("STACKUP.SUB")
print("editing", names[-1])

def get(p):
    return [x.strip() for x in el.Parameters(p).ValueAsString.strip().strip("{}").split(",")]

def put(p, values):
    text = "{ " + ",".join(str(v) for v in values) + " }"
    try:
        el.Parameters(p).ValueAsString = text
        print("set", p, text)
    except Exception as e:
        print("FAILED", p, e)

def change(p, index, value):
    v = get(p); v[index] = value; put(p, v)

mats = [m.strip('"') for m in get("MatName")]
fr4, air, opened = mats.index("Diel_1"), mats.index("Air"), mats.index("Approx Open")
thick = [t.strip('"') for t in get("TrcName")].index("Thick Metal")
copper = int(get("MatInd")[thick])

put("DieT", [5000, 1600, 5000])
put("DieInd", [air, fr4, air])
put("GndInd", [opened, opened])
for p in ("ErX", "ErY", "ErZ"):
    change(p, fr4, 4.4)
for p in ("TanDX", "TanDY", "TanDZ"):
    change(p, fr4, 0.02)
for p in ("SigmaX", "SigmaY", "SigmaZ"):
    change(p, copper, "5.8e7")
change("T", thick, 35)
print("material layers now:", [(m.Name, m.Thickness, m.DielectricConstant, m.LossTangent) for m in em.MaterialLayers])
