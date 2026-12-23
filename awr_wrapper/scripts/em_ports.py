import win32com.client
awr = win32com.client.Dispatch("MWOApp.MWOffice")
em = [e for e in awr.Project.EMStructures if e.Name.startswith("EM_RF")][-1]
for p in em.Ports:
    before = p.Flags
    try:
        p.SetFlag(32, False)    # mwEMF_Auto
        p.SetFlag(1, False)     # no edge-to-ground strap
        p.Deembed = False
    except Exception as e:
        print("port", p.Number, "ERROR", e)
    print("port", p.Number, "flags", before, "->", p.Flags, "type", p.Type, "deembed", p.Deembed)
