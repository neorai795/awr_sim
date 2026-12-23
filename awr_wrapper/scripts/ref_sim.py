"""Reference linear simulation without AWR (nodal analysis). Writes Touchstone .s2p into out/."""
import cmath, math
from circuit import ROOT, settings, circuits, sweep

def solve(A, B):
    n = len(A); M = [A[i] + B[i] for i in range(n)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c])); M[c], M[p] = M[p], M[c]
        for r in range(n):
            if r != c and M[r][c]:
                k = M[r][c] / M[c][c]
                M[r] = [x - k * y for x, y in zip(M[r], M[c])]
    return [[x / M[i][i] for x in M[i][n:]] for i in range(n)]

def sparams(els, ports, f, z0):
    nodes = sorted({n for e in els for n in e[2:4] if n != "0"} | set(ports.values()))
    ix = {n: i for i, n in enumerate(nodes)}
    Y = [[0j] * len(nodes) for _ in nodes]
    w = 2 * math.pi * f
    for _, kind, a, b, v in els:
        y = 1 / v if kind == "R" else 1j * w * v if kind == "C" else 1 / (1j * w * v)
        for n in (a, b):
            if n != "0": Y[ix[n]][ix[n]] += y
        if a != "0" and b != "0":
            Y[ix[a]][ix[b]] -= y; Y[ix[b]][ix[a]] -= y
    pn = [ports[1], ports[2]]
    for p in pn: Y[ix[p]][ix[p]] += 1 / z0
    I = [[(2 / z0 if ix[p] == i else 0) for p in pn] for i in range(len(nodes))]
    V = solve(Y, I)
    return [[V[ix[pn[i]]][j] - (i == j) for j in range(2)] for i in range(2)]

def write(path, freqs, els, ports, z0):
    lines = ["# HZ S RI R %g" % z0]
    for f in freqs:
        S = sparams(els, ports, f, z0)
        v = [S[0][0], S[1][0], S[0][1], S[1][1]]
        lines.append("%.6e " % f + " ".join("%.6e %.6e" % (x.real, x.imag) for x in v))
    path.write_text("\n".join(lines) + "\n")

def main():
    cfg = settings(); z0 = cfg["port_impedance_ohm"]; out = ROOT / "out"; out.mkdir(exist_ok=True)
    for bias in cfg["bias_volts"]:
        els, ports = circuits(cfg, bias)["RF"]
        fr = sweep(cfg["rf_sweep_hz"])
        write(out / f"RF_{bias:g}V.s2p", fr, els, ports, z0)
        best = max(fr, key=lambda f: abs(sparams(els, ports, f, z0)[1][0]))
        s21 = 20 * math.log10(abs(sparams(els, ports, best, z0)[1][0]))
        print(f"RF bias {bias:g} V: max |S21| {s21:.2f} dB at {best/1e6:.0f} MHz")
    for name, (els, ports) in circuits(cfg, 0).items():
        if name.startswith("RC"):
            write(out / f"{name}.s2p", sweep(cfg["rc_sweep_hz"]), els, ports, z0)
            R = sum(v for _, k, _, _, v in els if k == "R" and v > 1e3)
            C = sum(v for _, k, _, _, v in els if k == "C")
            print(f"{name}: unloaded cutoff {1/(2*math.pi*R*C):.1f} Hz")

if __name__ == "__main__":
    main()
