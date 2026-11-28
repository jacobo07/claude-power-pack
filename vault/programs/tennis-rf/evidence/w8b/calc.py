"""W8b reforecast arithmetic. Same formula as W8 (verified: reproduces W8 103/122 and 1949/1739), new inputs.
Units: M processed tokens. Tags in the plan file."""
cs = [0.181, 0.933, 2.237, 3.90]          # M tok per verified model fn (W8 H parameters, unchanged)
fixedW8 = [16, 36, 57, 82]
onboard = [3, 8, 15, 25]
fixed = [a - b for a, b in zip(fixedW8, onboard)]   # Tennis oracle now exists (M: job1 3/3, job3 donors 3/3)
sdet = [0.731, 0.545, 0.45, 0.347]        # W12 12/22 (M), Wilson95 0.347-0.731 (M); P80 0.45 interpolated (H)
detcost = 0.02                            # M tok per deterministic fn (W8 H, kept; W13 H estimate is ~0.0085)
capex_togo = [4, 7, 10, 15]               # H: W13 + D8/D9/D11 + W8b/W9 tail; 84.3M already spent is sunk (M)


def run(ndet_pool, nmodel_pool, nonfirst_model, m):
    out = []
    for i in range(4):
        nm = nmodel_pool + ndet_pool * (1 - sdet[i])
        cur = (nm * cs[i] + ndet_pool * detcost + fixed[i]) * 1.25
        nmc = nm - nonfirst_model * (1 - m[i])
        comp = (nmc * cs[i] + ndet_pool * detcost + fixed[i] + capex_togo[i]) * 1.25
        out.append((round(nm, 1), round(cur), round(comp)))
    return out


if __name__ == "__main__":
    for N in (50, 160):
        nd = round(N * 275 / 1797)
        print("A", N, "det", nd, "model", N - nd, run(nd, N - nd, 0, [1] * 4))
    nonfirst = 542 * 1522 / 1797
    print("B nonfirst_model", round(nonfirst), run(263, 1522, nonfirst, [0.8, 0.9, 1.0, 1.0]))
    print("LB A", round(50 * 0.0408, 2), "LB B", round(1522 * 0.0408, 1))
