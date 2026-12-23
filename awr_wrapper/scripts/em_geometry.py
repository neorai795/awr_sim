"""Extracts the RF copper (top layer) from the EasyEDA PCB JSON in inputs/.
Writes out/em_rf.json (polygons, metres, y up) and out/em_rf.svg (preview). Standard library only."""
import json, math, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
RF_NETS = {"PORT1_1", "D2_2", "D2_1"}
UNIT = 0.254e-3                      # one EasyEDA unit = 10 mil, in metres

def nums(text):
    v = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", text)]
    return list(zip(v[0::2], v[1::2]))

def circle(x, y, r, n=16):
    return [(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n)) for i in range(n)]

def segment(p, q, width, round_p=True, round_q=True):
    """Track segment; an end that lands on a port pad is left flat."""
    a = math.atan2(q[1] - p[1], q[0] - p[0]); r = width / 2
    def end(c, s, rounded):
        angles = [s + math.pi * i / 6 for i in range(7)] if rounded else [s, s + math.pi]
        return [(c[0] + r * math.cos(t), c[1] + r * math.sin(t)) for t in angles]
    return end(q, a - math.pi / 2, round_q) + end(p, a + math.pi / 2, round_p)

def inside(pt, poly):
    x, y = pt; hit = False
    for a, b in zip(poly, poly[1:] + poly[:1]):
        if (a[1] > y) != (b[1] > y) and x < a[0] + (y - a[1]) * (b[0] - a[0]) / (b[1] - a[1]):
            hit = not hit
    return hit

def centre(poly):
    return (sum(x for x, _ in poly) / len(poly), sum(y for _, y in poly) / len(poly))

GAP = 2.0                            # port gap in EasyEDA units (about 0.5 mm)
FLAT = ("PORT4.1", "S_D2.1", "L3.1", "L3.2", "D3.1")

def add_ports(out):
    """Adds small copper tabs and returns [(number, +edge midpoint, -edge midpoint)]."""
    pads = {r: p for _, r, p in out}
    ports = []
    for number, ref in ((1, "PORT4"), (2, "S_D2")):   # connector: signal pad to ground
        c, g = centre(pads[ref + ".1"]), centre(pads[ref + ".2"])
        d = math.hypot(g[0] - c[0], g[1] - c[1]); u = ((g[0] - c[0]) / d, (g[1] - c[1]) / d); v = (-u[1], u[0])
        half = max((x - c[0]) * u[0] + (y - c[1]) * u[1] for x, y in pads[ref + ".1"])
        wide = max((x - c[0]) * v[0] + (y - c[1]) * v[1] for x, y in pads[ref + ".1"])
        at = lambda t, w: (c[0] + u[0] * t + v[0] * w, c[1] + u[1] * t + v[1] * w)
        out.append(("GND", "tab", [at(half + GAP, -wide), at(half + GAP, wide), at(d, wide), at(d, -wide)]))
        ports.append((number, at(half, 0), at(half + GAP, 0)))
    a, b = centre(pads["L3.1"]), centre(pads["L3.2"])
    ports.append((3, (a[0], max(y for _, y in pads["L3.1"])), (b[0], min(y for _, y in pads["L3.2"]))))
    # D3.2 is buried in a wide track, so give it a short tab towards D3.1
    right = max(x for x, _ in pads["D3.1"]); ys = [y for _, y in pads["D3.1"]]
    cx, cy = centre(pads["D3.2"]); tip = right + 1.25
    out.append(("D2_2", "tab", [(tip, min(ys)), (cx, min(ys)), (cx, max(ys)), (tip, max(ys))]))
    ports.append((4, (right, cy), (tip, cy)))
    return ports

def pad(f):
    shape, x, y, w, h, points = f[1], float(f[2]), float(f[3]), float(f[4]), float(f[5]), nums(f[10])
    if shape in ("RECT", "POLYGON") and len(points) >= 3:
        return points
    return circle(x, y, min(w, h) / 2)

def area(p):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1])) / 2

def cut_hole(outer, hole):
    """Joins a hole to the outline with a zero-width slit (AddPolygon cannot take holes)."""
    if area(outer) * area(hole) > 0:
        hole = hole[::-1]
    k = max(range(len(hole)), key=lambda i: hole[i][0]); mx, my = hole[k]
    best = None
    for i, (a, b) in enumerate(zip(outer, outer[1:] + outer[:1])):
        if (a[1] > my) != (b[1] > my):
            x = a[0] + (my - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
            if x >= mx and (best is None or x < best[0]):
                best = (x, i)
    x, i = best
    return outer[:i + 1] + [(x, my)] + hole[k:] + hole[:k + 1] + [(x, my)] + outer[i + 1:]

def extract(data):
    out, refs = [], []
    for s in sorted(data["shape"], key=lambda t: not t.startswith("LIB")):
        f = s.split("~")
        if f[0] == "LIB":
            parts = s.split("#@$")[1:]
            ref = next((p.split("~")[10] for p in parts if p.startswith("TEXT~P~")), "")
            for p in parts:
                g = p.split("~")
                if g[0] == "PAD" and g[6] in ("1", "11") and g[7] in RF_NETS | {"GND"}:
                    out.append((g[7], f"{ref}.{g[8]}", pad(g)))
        elif f[0] == "TRACK" and f[2] == "1" and f[3] in RF_NETS:
            pts = nums(f[4])
            flat = [p for _, r, p in out if r in FLAT]
            last = len(pts) - 2
            for i, (p, q) in enumerate(zip(pts, pts[1:])):
                rp = not (i == 0 and any(inside(p, k) for k in flat))
                rq = not (i == last and any(inside(q, k) for k in flat))
                out.append((f[3], "track", segment(p, q, float(f[1]), rp, rq)))
        elif f[0] == "COPPERAREA" and f[2] == "1" and f[3] == "GND":
            for island in json.loads(f[10]):          # each island: outline, then its holes
                rings = []
                for text in island:
                    rings += [nums(sub) for sub in text.split("Z") if nums(sub)]
                rings.sort(key=lambda r: abs(area(r)), reverse=True)
                copper = rings[0]
                for hole in sorted(rings[1:], key=lambda r: max(x for x, _ in r), reverse=True):
                    copper = cut_hole(copper, hole)
                out.append(("GND", "pour", copper))
    return out

def main():
    files = sorted((ROOT / "inputs").glob("*.json"))
    if not files:
        raise SystemExit("Copy the PCB JSON into inputs/ first.")
    polys = extract(json.loads(files[-1].read_text(encoding="utf-8-sig")))
    ports = add_ports(polys)
    x0 = min(x for _, _, p in polys for x, _ in p); y1 = max(y for _, _, p in polys for _, y in p)
    metres = [{"net": n, "ref": r, "xy": [[(x - x0) * UNIT, (y1 - y) * UNIT] for x, y in p]} for n, r, p in polys]
    (ROOT / "out").mkdir(exist_ok=True)
    mm = lambda p: "(%.2f, %.2f)" % ((p[0] - x0) * UNIT * 1000 + 3, (y1 - p[1]) * UNIT * 1000 + 3)
    for number, plus, minus in ports:
        print(f"port {number}: +{number} at {mm(plus)}   -{number} at {mm(minus)}  [mm in AWR]")
    (ROOT / "out/em_rf.json").write_text(json.dumps(metres))
    W = max(x for m in metres for x, _ in m["xy"]); H = max(y for m in metres for _, y in m["xy"])
    color = {"GND": "#999999", "PORT1_1": "#d62728", "D2_2": "#1f77b4", "D2_1": "#2ca02c"}
    body = "".join('<polygon fill="%s" points="%s"/>' % (color[m["net"]], " ".join(
        "%.3f,%.3f" % (x * 1000, (H - y) * 1000) for x, y in m["xy"])) for m in metres)
    (ROOT / "out/em_rf.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %.2f %.2f" width="700">%s</svg>' % (W * 1000, H * 1000, body))
    print(f"{len(metres)} polygons, {W*1000:.1f} x {H*1000:.1f} mm -> out/em_rf.json, out/em_rf.svg")

if __name__ == "__main__":
    main()
