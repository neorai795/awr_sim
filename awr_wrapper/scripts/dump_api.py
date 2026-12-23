import pathlib, win32com.client
awr = win32com.client.Dispatch("MWOApp.MWOffice")
tlb = awr._oleobj_.GetTypeInfo().GetContainingTypeLib()[0]
lines = []
for i in range(tlb.GetTypeInfoCount()):
    ti = tlb.GetTypeInfo(i)
    a = ti.GetTypeAttr()
    lines.append("## " + tlb.GetDocumentation(i)[0])
    for j in range(a.cFuncs):
        fd = ti.GetFuncDesc(j)
        lines.append("  f " + ", ".join(ti.GetNames(fd.memid)))
    for j in range(a.cVars):
        vd = ti.GetVarDesc(j)
        lines.append("  v %s = %r" % (ti.GetNames(vd.memid)[0], vd.value))
out = pathlib.Path(__file__).resolve().parent.parent / "out" / "awr_api.txt"
out.write_text("\n".join(lines), encoding="utf-8")
print("written", out, len(lines), "lines")
