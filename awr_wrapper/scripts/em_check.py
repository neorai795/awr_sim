import win32com.client
awr = win32com.client.Dispatch("MWOApp.MWOffice")
em = [e for e in awr.Project.EMStructures if e.Name.startswith("EM_RF")][-1]
want = {1:(16.21,36.11), -1:(16.21,36.62), 2:(9.69,34.27), -2:(9.30,34.59),
        3:(16.21,32.76), -3:(16.21,32.16), 4:(14.97,29.54), -4:(15.29,29.54)}
seen = []
for p in em.Ports:
    n = p.Number
    v = [(q.x * 1000, q.y * 1000) for q in p.Vertices]
    x = sum(a for a, _ in v) / len(v); y = sum(b for _, b in v) / len(v)
    wx, wy = want.get(n, (0, 0))
    d = ((x - wx) ** 2 + (y - wy) ** 2) ** 0.5
    seen.append(n)
    print("port %3s at (%.2f, %.2f)  off by %.2f mm  %s" % (n, x, y, d, "OK" if d < 0.15 else "CHECK"))
print("missing:", sorted(set(want) - set(seen)))
