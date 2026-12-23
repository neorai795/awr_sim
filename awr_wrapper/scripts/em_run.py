import win32com.client
awr = win32com.client.Dispatch("MWOApp.MWOffice")
em = [e for e in awr.Project.EMStructures if e.Name.startswith("EM_RF")][-1]
freqs = [1e7] + [i * 1e8 for i in range(1, 31)]
em.UseProjectFrequencies = False
em.Frequencies.Clear()
em.Frequencies.AddMultiple(freqs)
print("simulating", em.Name, "at", len(freqs), "frequencies")
awr.Project.Simulator.Analyze()
print("Analyze returned - check the Simulation and Status windows in AWR")

tlb = awr._oleobj_.GetTypeInfo().GetContainingTypeLib()[0]
for i in range(tlb.GetTypeInfoCount()):
    ti = tlb.GetTypeInfo(i)
    for j in range(ti.GetTypeAttr().cVars):
        vd = ti.GetVarDesc(j)
        if ti.GetNames(vd.memid)[0] == "mwGT_Rectangular":
            rect = vd.value
g = awr.Project.Graphs.Add("EM_S", rect)
for m in ("DB(|S(1,1)|)", "DB(|S(2,1)|)", "DB(|S(3,3)|)", "DB(|S(4,4)|)"):
    g.Measurements.Add(em.Name, m)
awr.Project.Simulator.Analyze()
print("graph EM_S added, second Analyze sent")
