"""Chạy lại toàn bộ thực nghiệm trong báo cáo: python experiments/run_all.py [tên ...]

Mỗi thực nghiệm ghi một tệp JSON vào experiments/results. Mọi dữ liệu sinh từ hạt giống cố định.
Thời gian báo cáo là trung vị và khoảng tứ phân vị [Q1, Q3].
"""

from __future__ import annotations

import cProfile
import importlib.metadata as md
import json
import os
import platform
import pstats
import sys
import time
from pathlib import Path
from typing import Any, Callable

import networkx as nx
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import maximum_bipartite_matching

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from matchhub_core import Instance, position_optimal, student_optimal  # noqa: E402
from matchhub_core.bruteforce import min_roommate_blocking, stable_matchings, stable_roommates  # noqa: E402
from matchhub_core.diversity import Rule, min_blocking_with_rules, rule_violations  # noqa: E402
from matchhub_core.dormitory import allocate  # noqa: E402
from matchhub_core.gale_shapley import student_optimal_python  # noqa: E402
from matchhub_core.generate import random_instance, random_roommates  # noqa: E402
from matchhub_core.hopcroft_karp import maximum_matching  # noqa: E402
from matchhub_core.hungarian import assignment, certificate_errors, max_utility_matching  # noqa: E402
from matchhub_core.roommates import irving, near_stable, partition_errors, roommate_blocking_pairs, stable_partition  # noqa: E402
from matchhub_core.rotations import all_stable_matchings, egalitarian, egalitarian_quota, rank_cost, rotation_poset  # noqa: E402
from matchhub_core.verify import count_blocking_pairs, feasibility_errors, metrics, utility_matrix  # noqa: E402

OUT = Path(__file__).resolve().parent / "results"


def timed(func: Callable[[], Any], repeat: int = 15) -> dict[str, float]:
    xs = []
    for _ in range(repeat):
        t = time.perf_counter()
        func()
        xs.append(time.perf_counter() - t)
    q1, q2, q3 = np.percentile(xs, [25, 50, 75])
    return {"median": float(q2), "q1": float(q1), "q3": float(q3), "repeat": repeat}


def warm(inst: Instance) -> Instance:
    """Dựng sẵn bảng thứ hạng để chỉ đo phần thuật toán."""
    inst.student_table, inst.position_table, inst.position_rank, inst.student_rank, inst.quota_array
    return inst


def slope(xs: list[float], ys: list[float]) -> float:
    return float(np.polyfit(np.log(xs), np.log(ys), 1)[0])


def n1_scale() -> dict[str, Any]:
    """N1: 10 000 sinh viên, 1 000 vị trí, chỉ tiêu 10, danh sách đầy đủ."""
    rows = []
    for phi_s, phi_p in ((1.0, 1.0), (0.99, 0.999), (0.9, 0.99)):
        t = time.perf_counter()
        inst = random_instance(2026, 10_000, 1_000, 10, phi_s, phi_p)
        gen = time.perf_counter() - t
        t = time.perf_counter()
        warm(inst)
        prep = time.perf_counter() - t
        res = student_optimal(inst)
        rows.append({"phi_s": phi_s, "phi_p": phi_p, "generate": gen, "prepare": prep,
                     "proposals": res.proposals, "matched": sum(p >= 0 for p in res.assigned),
                     "blocking": count_blocking_pairs(inst, res.assigned),
                     "errors": len(feasibility_errors(inst, res.assigned)),
                     "time": timed(lambda: student_optimal(inst))})
        print(rows[-1], flush=True)
    return {"rows": rows}


def gs_growth() -> dict[str, Any]:
    """Số lời đề nghị và thời gian theo n (n sinh viên, n vị trí một chỗ), mười hạt giống mỗi cỡ."""
    rows = []
    for name, phi in (("ngẫu nhiên đều", 1.0), ("giống hệt nhau", 1e-9)):
        for n in (100, 200, 400, 800, 1600):
            insts = [warm(random_instance(s, n, n, 1, phi, 1.0)) for s in range(10)]
            res = [student_optimal(i) for i in insts]
            t = [timed(lambda i=i: student_optimal(i), 5)["median"] for i in insts]
            rows.append({"case": name, "n": n, "proposals": float(np.median([r.proposals for r in res])),
                         "time": float(np.median(t)), "q1": float(np.percentile(t, 25)),
                         "q3": float(np.percentile(t, 75)), "bound": n * n, "harmonic": n * float(np.log(n))})
    out = {"rows": rows}
    for name in ("ngẫu nhiên đều", "giống hệt nhau"):
        sel = [r for r in rows if r["case"] == name]
        out[f"slope_{'uniform' if 'đều' in name else 'same'}"] = slope([r["n"] for r in sel], [r["proposals"] for r in sel])
    return out


def n2_hungarian() -> dict[str, Any]:
    """N2: 200 ma trận so với SciPy; thời gian đến 2 000 × 2 000."""
    rng = np.random.default_rng(2)
    equal = certified = 0
    for _ in range(200):
        n, m = rng.integers(2, 121, 2)
        c = rng.integers(0, 1001, (n, m))
        res = assignment(c)
        i, j = linear_sum_assignment(c, maximize=True)
        equal += res.value == c[i, j].sum()
        certified += not certificate_errors(c, res)
    rows = []
    for n in (125, 250, 500, 1000, 2000):
        for kind in ("đều", "khó"):
            if kind == "đều":
                c = rng.integers(0, 1001, (n, n)).astype(float)
            else:  # tích thứ hạng: rất nhiều nghiệm gần bằng nhau, buộc đường tăng dài
                c = -np.outer(np.arange(1, n + 1), np.arange(1, n + 1)).astype(float)
            res = assignment(c)
            i, j = linear_sum_assignment(c, maximize=True)
            rows.append({"n": n, "kind": kind, "equal": bool(res.value == c[i, j].sum()),
                         "certified": not certificate_errors(c, res),
                         "time": timed(lambda: assignment(c), 5),
                         "scipy": timed(lambda: linear_sum_assignment(c, maximize=True), 5)})
            print(rows[-1], flush=True)
    return {"equal": int(equal), "certified": int(certified), "rows": rows,
            "slopes": {k: slope([r["n"] for r in rows if r["kind"] == k],
                                [r["time"]["median"] for r in rows if r["kind"] == k]) for k in ("đều", "khó")}}


def n3_bruteforce() -> dict[str, Any]:
    """N3: khớp vét cạn với n ≤ 10."""
    rooms = []
    for n in range(4, 11, 2):
        count = 300 if n < 10 else 100
        ok = solvable = cert = 0
        for s in range(count):
            prefs = random_roommates(10_000 * n + s, n)
            ref, got = stable_roommates(prefs), irving(prefs)
            ok += (got in ref) if ref else got is None
            part = stable_partition(prefs)
            cert += not partition_errors(prefs, part.succ) and bool(part.odd) == (not ref)
            solvable += bool(ref)
        rooms.append({"n": n, "count": count, "ok": ok, "solvable": solvable, "certificate": cert})
        print(rooms[-1], flush=True)
    lists = []
    for n in range(3, 9):
        count = 100 if n < 7 else 20
        ok = fair = total = 0
        for s in range(count):
            inst = random_instance(20_000 * n + s, n, n)
            ref = brute_perfect(inst)
            got = list(all_stable_matchings(inst))
            ok += sorted(got) == sorted(ref)
            fair += rank_cost(inst, egalitarian(inst)) == min(rank_cost(inst, a) for a in ref)
            total += len(ref)
        lists.append({"n": n, "count": count, "ok": ok, "fair": fair, "mean": total / count})
        print(lists[-1], flush=True)
    for n in (9, 10):
        ok = fair = total = 0
        for s in range(10):
            inst = random_instance(20_000 * n + s, n, n)
            ref = brute_perfect(inst)
            got = list(all_stable_matchings(inst))
            ok += sorted(got) == sorted(ref)
            fair += rank_cost(inst, egalitarian(inst)) == min(rank_cost(inst, a) for a in ref)
            total += len(ref)
        lists.append({"n": n, "count": 10, "ok": ok, "fair": fair, "mean": total / 10})
        print(lists[-1], flush=True)
    return {"roommates": rooms, "enumeration": lists}


def brute_perfect(inst: Instance) -> list[list[int]]:
    """Vét cạn với danh sách đầy đủ: thử mọi hoán vị, cắt nhánh khi hai người đã xếp chặn nhau."""
    n = inst.n
    sr, pr = inst.student_rank.tolist(), inst.position_rank.tolist()
    out: list[list[int]] = []
    cur: list[int] = []

    def rec(used: int) -> None:
        s = len(cur)
        if s == n:
            out.append(list(cur))
            return
        for p in range(n):
            if used >> p & 1:
                continue
            if all(not (sr[s][q] < sr[s][p] and pr[q][s] < pr[q][t])
                   and not (sr[t][p] < sr[t][q] and pr[p][t] < pr[p][s]) for t, q in enumerate(cur)):
                cur.append(p)
                rec(used | 1 << p)
                cur.pop()

    rec(0)
    return out


def n3_library() -> dict[str, Any]:
    """N3: đối chứng với thư viện matching trên bài lớn hơn."""
    import warnings

    from matching.games import StableMarriage, StableRoommates

    warnings.simplefilter("ignore")
    sys.setrecursionlimit(100_000)  # thư viện matching sao chép đệ quy đối tượng người chơi
    rooms, marriages = [], []
    for n in (20, 50, 100):
        agree = both = 0
        ours, theirs = [], []
        for s in range(20):
            prefs = random_roommates(30_000 + 100 * n + s, n)
            t = time.perf_counter()
            mine = irving(prefs)
            ours.append(time.perf_counter() - t)
            game = StableRoommates.create_from_dictionary({i: p for i, p in enumerate(prefs)})
            t = time.perf_counter()
            sol = game.solve()
            theirs.append(time.perf_counter() - t)
            partner = [-1] * n
            for a, b in sol.items():
                if b is not None:
                    partner[a.name] = b.name
            valid = -1 not in partner and not roommate_blocking_pairs(prefs, partner)
            agree += valid == (mine is not None)
            both += valid
        rooms.append({"n": n, "count": 20, "agree": agree, "solvable": both,
                      "ours": float(np.median(ours)), "theirs": float(np.median(theirs))})
        print(rooms[-1], flush=True)
    for n in (50, 100, 200):
        agree = 0
        for s in range(10):
            inst = random_instance(40_000 + n + s, n, n)
            game = StableMarriage.create_from_dictionaries(
                {f"s{i}": [f"p{p}" for p in x] for i, x in enumerate(inst.student_prefs)},
                {f"p{i}": [f"s{p}" for p in x] for i, x in enumerate(inst.position_prefs)})
            sol = {a.name: b.name for a, b in game.solve(optimal="suitor").items()}
            agree += [int(sol[f"s{i}"][1:]) for i in range(n)] == student_optimal(inst).assigned
        marriages.append({"n": n, "count": 10, "agree": agree})
        print(marriages[-1], flush=True)
    return {"roommates": rooms, "marriage": marriages}


def n4_modes() -> dict[str, Any]:
    """N4: so sánh các chế độ, 20 hạt giống: 400 sinh viên, 80 vị trí × 5 chỗ, danh sách dài 8."""
    names = ("stable", "stable_company", "fair", "cardinality", "utility")
    data: dict[str, list[dict[str, Any]]] = {k: [] for k in names}
    for s in range(20):
        inst = warm(random_instance(500 + s, 400, 80, 5, 0.97, 0.995, length=8))
        u = utility_matrix(inst)
        for k, a in (("stable", student_optimal(inst).assigned), ("stable_company", position_optimal(inst).assigned),
                     ("fair", egalitarian_quota(inst)), ("cardinality", maximum_matching(inst.edges(), inst.quota).assigned),
                     ("utility", max_utility_matching(inst, u))):
            assert not feasibility_errors(inst, a)
            data[k].append(metrics(inst, a, u).as_dict())
    keys = data["stable"][0].keys()
    return {"rows": [{"mode": k, **{c: [float(x) for x in np.percentile([r[c] for r in data[k]], [25, 50, 75])]
                                    for c in keys}} for k in names]}


def n4_fair() -> dict[str, Any]:
    """Nghiệm công bằng so với nghiệm tối ưu cho từng phía, bài toán một–một danh sách đầy đủ."""
    rows = []
    for n in (50, 100, 200, 400):
        acc = []
        for s in range(20):
            inst = warm(random_instance(900 + s, n, n))
            t = time.perf_counter()
            poset = rotation_poset(inst)
            dt = time.perf_counter() - t
            row = [len(poset.rotations), dt]
            for a in (student_optimal(inst).assigned, egalitarian(inst), position_optimal(inst).assigned):
                assert count_blocking_pairs(inst, a) == 0
                sr = float(np.mean([inst.student_rank[i, p] + 1 for i, p in enumerate(a)]))
                pr = float(np.mean([inst.position_rank[p, i] + 1 for i, p in enumerate(a)]))
                row += [sr, pr]
            acc.append(row)
        m = np.median(np.array(acc), axis=0)
        rows.append({"n": n, "rotations": m[0], "time": m[1], "student": m[2:4].tolist(),
                     "fair": m[4:6].tolist(), "company": m[6:8].tolist()})
        print(rows[-1], flush=True)
    return {"rows": rows}


def hopcroft() -> dict[str, Any]:
    """Hopcroft–Karp: số pha, thời gian, đối chứng SciPy trên đồ thị thưa bậc trung bình 5."""
    rows = []
    for n in (1000, 4000, 16000, 64000):
        rng = np.random.default_rng(n)
        adj = [sorted(set(rng.integers(0, n, 5).tolist())) for _ in range(n)]
        e = sum(map(len, adj))
        res = maximum_matching(adj, [1] * n)
        g = csr_matrix((np.ones(e), ([s for s, a in enumerate(adj) for _ in a], [p for a in adj for p in a])), (n, n))
        ref = int((maximum_bipartite_matching(g, perm_type="column") >= 0).sum())
        rows.append({"n": n, "edges": e, "size": res.size, "scipy": ref, "phases": res.phases,
                     "deficit": len(res.deficient) - len(res.neighbours) == n - res.size,
                     "time": timed(lambda: maximum_matching(adj, [1] * n), 5)})
        print(rows[-1], flush=True)
    return {"rows": rows, "slope": slope([r["edges"] for r in rows], [r["time"]["median"] for r in rows])}


def optimise() -> dict[str, Any]:
    """R8: tìm điểm nóng rồi so sánh trước/sau khi biên dịch bằng Numba."""
    rows = []
    for n, m, q in ((1000, 100, 10), (10_000, 1_000, 10)):
        inst = warm(random_instance(2026, n, m, q, 0.99, 0.999))
        slow, fast = student_optimal_python(inst), student_optimal(inst)
        assert slow.assigned == fast.assigned
        rows.append({"task": f"Gale–Shapley {n} × {m}", "before": timed(lambda: student_optimal_python(inst), 5),
                     "after": timed(lambda: student_optimal(inst), 15)})
        print(rows[-1], flush=True)
    for n in (100, 200, 400):
        c = np.random.default_rng(n).integers(0, 1001, (n, n)).astype(float)
        assert assignment(c, fast=False).value == assignment(c).value
        rows.append({"task": f"Hungary {n} × {n}", "before": timed(lambda: assignment(c, fast=False), 3),
                     "after": timed(lambda: assignment(c), 15)})
        print(rows[-1], flush=True)
    # Phân tích một lần chạy đầy đủ ở lớp dịch vụ với bản Python thuần
    inst = warm(random_instance(500, 400, 80, 5, 0.97, 0.995, length=8))
    u = utility_matrix(inst)
    seats = [p for p in range(80) for _ in range(5)]
    prof = cProfile.Profile()
    prof.enable()
    student_optimal_python(inst)
    maximum_matching(inst.edges(), inst.quota)
    egalitarian_quota(inst)
    assignment(u[:, seats], fast=False)
    prof.disable()
    stats = pstats.Stats(prof)
    total = stats.total_tt  # type: ignore[attr-defined]
    top = sorted(((f"{Path(k[0]).name}:{k[2]}", v[2]) for k, v in stats.stats.items()),  # type: ignore[attr-defined]
                 key=lambda x: -x[1])[:5]
    return {"rows": rows, "profile": [{"where": a, "seconds": b, "share": b / total} for a, b in top]}


def roommates_odds() -> dict[str, Any]:
    """Tỷ lệ bài toán bạn cùng phòng có nghiệm ổn định, và chất lượng phương án thay thế."""
    rows = []
    for n in (4, 10, 20, 50, 100, 200):
        count = 1000 if n <= 50 else 200
        rows.append({"n": n, "count": count,
                     "solvable": sum(irving(random_roommates(70_000 + 1000 * n + s, n)) is not None for s in range(count))})
        print(rows[-1], flush=True)
    grow = [{"n": n, "time": timed(lambda p=random_roommates(n, n): irving(p), 5)["median"]} for n in (250, 500, 1000, 2000)]
    same = total = 0
    excess = []
    s = 0
    while total < 100:
        prefs = random_roommates(90_000 + s, 8)
        s += 1
        if irving(prefs) is None:
            a, b = near_stable(prefs)[1], min_roommate_blocking(prefs)
            same += a == b
            excess.append(a - b)
            total += 1
    return {"rows": rows, "growth": grow, "slope": slope([r["n"] for r in grow], [r["time"] for r in grow]),
            "near": {"total": total, "optimal": same, "max_excess": max(excess)}}


def manipulation() -> dict[str, Any]:
    """T4: sinh viên không lợi được khi khai sai; vị trí thì có thể."""
    from itertools import permutations

    s_try = s_gain = p_inst = p_gain = 0
    for seed in range(200):
        inst = random_instance(110_000 + seed, 4, 4)
        base = student_optimal(inst).assigned
        holder = {p: s for s, p in enumerate(base)}
        lies = [list(x[:k]) for x in permutations(range(4)) for k in range(5)]
        for s in range(4):
            for lie in lies:
                sp = [list(map(int, x)) for x in inst.student_prefs]
                sp[s] = lie
                got = student_optimal(Instance(sp, inst.position_prefs)).assigned[s]
                s_try += 1
                s_gain += got >= 0 and inst.student_rank[s, got] < inst.student_rank[s, base[s]]
        won = False
        for p in range(4):
            for lie in lies:
                pp = [list(map(int, x)) for x in inst.position_prefs]
                pp[p] = lie
                got2 = student_optimal(Instance(inst.student_prefs, pp)).assigned
                if p in got2 and inst.position_rank[p, got2.index(p)] < inst.position_rank[p, holder[p]]:
                    won = True
        p_inst += 1
        p_gain += won
    return {"student_trials": s_try, "student_gains": int(s_gain), "instances": p_inst, "position_gains": int(p_gain)}


def optimisation_quality() -> dict[str, Any]:
    """M4: chất lượng nghiệm của phân phòng (F4) và ràng buộc đa dạng (F6)."""
    dorm = []
    for n, limit in ((12, 24), (24, 24), (60, 0), (120, 0)):
        for seed in range(5):
            rng = np.random.default_rng(1000 * n + seed)
            wishes = [[int(t) for t in rng.permutation(n)[:3] if t != s][:2] for s in range(n)]
            t = time.perf_counter()
            res = allocate(["F"] * n, ["F"] * (n // 4), [4] * (n // 4), wishes, exact_limit=limit, time_limit=20)
            dorm.append({"n": n, "seed": seed, "lb": res.satisfied, "ub": res.upper, "certified": res.certified,
                         "gap": (res.upper - res.satisfied) / max(1e-9, res.satisfied), "time": time.perf_counter() - t})
    print("dorm", flush=True)
    div = []
    for n in (20, 40, 60):
        for ratio in (0.25, 0.5, 0.75):
            for seed in range(5):
                inst = random_instance(3000 + n + seed, n, n // 4, 4, 0.9, 0.95, length=min(5, n // 4))
                majors = [str(x) for x in np.random.default_rng(seed).choice(["A", "B"], n, p=[0.35, 0.65])]
                rules = [Rule(c, "A", ratio) for c in range(2)]
                comp = [p % (n // 8) for p in range(n // 4)]
                stable = student_optimal(inst).assigned
                t = time.perf_counter()
                res = min_blocking_with_rules(inst, comp, majors, rules, min_matched=0, time_limit=20)
                assert res.assigned is not None and not rule_violations(res.assigned, comp, majors, rules)
                div.append({"n": n, "ratio": ratio, "seed": seed, "violated": bool(rule_violations(stable, comp, majors, rules)),
                            "lb": res.lower, "ub": res.upper, "gap": res.gap, "status": res.status, "time": time.perf_counter() - t})
        print("div", n, flush=True)
    return {"dormitory": dorm, "diversity": div}


ALL = [n1_scale, gs_growth, n2_hungarian, n3_bruteforce, n3_library, n4_modes, n4_fair, hopcroft, optimise,
       roommates_odds, manipulation, optimisation_quality]


def environment() -> dict[str, Any]:
    cpu = next((x.split(":")[1].strip() for x in Path("/proc/cpuinfo").read_text().splitlines()
                if x.startswith("model name")), platform.processor()) if Path("/proc/cpuinfo").exists() else platform.processor()
    return {"cpu": cpu, "cores": os.cpu_count(), "system": platform.platform(), "python": platform.python_version(),
            "packages": {p: md.version(p) for p in ("numpy", "scipy", "numba", "networkx", "matching")}}


def main() -> None:
    OUT.mkdir(exist_ok=True)
    wanted = sys.argv[1:]
    (OUT / "environment.json").write_text(json.dumps(environment(), indent=2), encoding="utf-8")
    assignment(np.eye(2)), student_optimal(random_instance(0, 3, 3)), position_optimal(random_instance(0, 3, 3))
    for func in ALL:
        if wanted and func.__name__ not in wanted:
            continue
        t = time.perf_counter()
        print(f"== {func.__name__}", flush=True)
        result = func()
        result["elapsed"] = time.perf_counter() - t
        (OUT / f"{func.__name__}.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
