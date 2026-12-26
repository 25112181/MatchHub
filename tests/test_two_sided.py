"""Gale–Shapley, Hopcroft–Karp, Hungary: đơn vị, đối chứng và thuộc tính (T1–T5)."""

import networkx as nx
import numpy as np
import pytest
from hypothesis import given, strategies as st
from scipy.optimize import linear_sum_assignment
from strategies import instances

from matchhub_core import Instance, InvalidInstance, position_optimal, student_optimal
from matchhub_core.bruteforce import all_matchings, stable_matchings
from matchhub_core.gale_shapley import student_optimal_python
from matchhub_core.generate import mallows, random_instance
from matchhub_core.hopcroft_karp import maximum_matching
from matchhub_core.hungarian import assignment, certificate_errors, max_utility_matching
from matchhub_core.verify import (blocking_pairs, count_blocking_pairs, explain, feasibility_errors,
                                  is_stable, metrics, utility_matrix)

DEMO = Instance([[0, 1, 2], [1, 0, 2], [0, 1, 2]], [[1, 0, 2], [0, 1, 2], [0, 1, 2]])


def test_report_example():
    res = student_optimal_python(DEMO, trace=True)
    assert res.assigned == [0, 1, 2] == student_optimal(DEMO).assigned
    assert res.proposals == 5 and len(res.trace) == 5
    assert res.by_position(3) == [[0], [1], [2]]
    assert position_optimal(DEMO).assigned == [1, 0, 2]


@pytest.mark.parametrize("args, text", [
    (([[0, 0]], [[0]]), "lặp"),
    (([[3]], [[0]]), "phạm vi"),
    (([[0]], [[0]], [-1]), "âm"),
    (([[0]], [[0]], [1, 1]), "chỉ tiêu"),
])
def test_invalid(args, text):
    with pytest.raises(InvalidInstance, match=text) as e:
        Instance(*args)
    assert e.value.errors


def test_empty():
    inst = Instance([], [])
    assert student_optimal(inst).assigned == position_optimal(inst).assigned == []
    assert max_utility_matching(inst, utility_matrix(inst)) == []


@given(instances(max_q=3))
def test_gs_stable_and_bounded(inst):
    a, b, c = student_optimal(inst), student_optimal_python(inst, trace=True), position_optimal(inst)
    assert (a.assigned, a.proposals) == (b.assigned, b.proposals)
    assert a.proposals == len(b.trace) <= sum(map(len, inst.edges())) <= inst.n * inst.m
    for r in (a, c):
        assert not feasibility_errors(inst, r.assigned)
        assert blocking_pairs(inst, r.assigned) == []


@given(instances(max_n=5, max_m=3, max_q=2))
def test_optimal_for_proposers_and_rural_hospitals(inst):
    stable = stable_matchings(inst)
    a, c = student_optimal(inst).assigned, position_optimal(inst).assigned
    assert a in stable and c in stable
    for x in stable:
        for s in range(inst.n):
            assert (x[s] < 0) == (a[s] < 0)  # cùng tập sinh viên được ghép
            if a[s] >= 0:
                r = inst.student_rank[s]
                assert r[a[s]] <= r[x[s]] <= r[c[s]]
        for p in range(inst.m):
            here = {s for s in range(inst.n) if x[s] == p}
            ref = {s for s in range(inst.n) if a[s] == p}
            assert len(here) == len(ref)
            if len(ref) < inst.quota[p]:
                assert here == ref


@given(instances(max_q=2), st.data())
def test_students_cannot_manipulate(inst, data):
    s = data.draw(st.integers(0, inst.n - 1))
    fake = list(data.draw(st.permutations(range(inst.m))))[: data.draw(st.integers(0, inst.m))]
    lied = [list(x) for x in inst.student_prefs]
    lied[s] = fake
    honest = student_optimal(inst).assigned[s]
    got = student_optimal(Instance(lied, inst.position_prefs, inst.quota)).assigned[s]
    if got >= 0 and inst.acceptable(s, got):
        assert honest >= 0 and inst.student_rank[s, honest] <= inst.student_rank[s, got]


def test_position_can_manipulate():
    """Vị trí 0 giấu bớt sinh viên 0 thì nhận được sinh viên 1, người nó thích nhất."""
    s_pref, p_pref = [[0, 1], [1, 0]], [[1, 0], [0, 1]]
    assert student_optimal(Instance(s_pref, p_pref)).by_position(2)[0] == [0]
    assert student_optimal(Instance(s_pref, [[1], [0, 1]])).by_position(2)[0] == [1]


@given(instances(max_q=3))
def test_blocking_counters_agree(inst):
    for i, a in enumerate(all_matchings(inst)):
        if i > 40:
            break
        pairs = blocking_pairs(inst, a)
        assert len(pairs) == count_blocking_pairs(inst, a)
        for s in range(inst.n):
            why = explain(inst, a, s)
            assert {(s, w["position"]) for w in why if w["reason"] == "blocking"} == {
                e for e in pairs if e[0] == s}


def test_feasibility_errors():
    inst = Instance([[0], [0], []], [[0, 1]], [1])
    assert len(feasibility_errors(inst, [0, 0, 0])) == 2
    assert not is_stable(inst, [0, 0, -1])
    assert not is_stable(inst, [-1, 0, -1])


def test_explain_reasons():
    inst = Instance([[0, 1, 2, 3], [2]], [[], [0], [1, 0], [0]], [1, 0, 1, 1])
    why = explain(inst, student_optimal(inst).assigned, 0)
    assert [w["reason"] for w in why] == ["not_ranked", "no_quota", "full"]
    assert (why[2]["rank"], why[2]["cutoff"], why[2]["holders"], why[2]["wish"]) == (2, 1, [1], 3)


def test_utility_and_metrics():
    u = utility_matrix(DEMO)
    assert u[0, 0] == round(1000 * (0.5 + 0.5 * 2 / 3)) and u.min() >= 1
    assert utility_matrix(DEMO, 1.0)[0].tolist() == [1000, 667, 333]
    m = metrics(DEMO, [0, 1, 2], u)
    assert (m.matched, m.blocking, m.first_choice) == (3, 0, 2)
    assert m.student_rank == pytest.approx(5 / 3) and m.position_rank == pytest.approx(7 / 3)
    assert m.as_dict()["utility"] == m.utility == u[0, 0] + u[1, 1] + u[2, 2]
    with pytest.raises(ValueError):
        utility_matrix(DEMO, 2)


@given(instances(max_n=7, max_m=5, max_q=3))
def test_hopcroft_karp_and_hall(inst):
    adj = inst.edges()
    res = maximum_matching(adj, inst.quota)
    assert not feasibility_errors(inst, res.assigned)
    assert res.size == sum(p >= 0 for p in res.assigned)
    # chứng nhận tối ưu: tập Z vi phạm điều kiện Hall đúng bằng số người chưa ghép
    assert res.neighbours == sorted({p for s in res.deficient for p in adj[s]})
    assert len(res.deficient) - sum(inst.quota[p] for p in res.neighbours) == inst.n - res.size


def test_hopcroft_karp_phases():
    assert maximum_matching([[], []], [1]).phases == 0
    assert maximum_matching([[0], [1]], [1, 1]).phases == 1
    res = maximum_matching([[0, 1], [0]], [1, 1])  # pha 2 cần đường tăng độ dài 3
    assert (res.phases, res.assigned) == (2, [1, 0])
    for seed in range(10):
        inst = random_instance(seed, 100, 100, 1, length=2)
        assert maximum_matching(inst.edges(), inst.quota).phases <= 2 * 10 + 1  # định lý 8


@pytest.mark.parametrize("seed", range(25))
def test_hopcroft_karp_vs_networkx(seed):
    inst = random_instance(seed, 40, 30, 1, length=2 + seed % 3)
    g = nx.Graph()
    g.add_nodes_from(range(40))
    g.add_edges_from((s, 100 + p) for s, a in enumerate(inst.edges()) for p in a)
    ref = nx.bipartite.maximum_matching(g, top_nodes=range(40))
    assert maximum_matching(inst.edges(), inst.quota).size == len(ref) // 2


@given(st.integers(1, 7), st.integers(1, 7), st.integers(0, 10**6), st.booleans())
def test_hungarian_vs_scipy(n, m, seed, fast):
    c = np.random.default_rng(seed).integers(-20, 50, (n, m))
    res = assignment(c, fast=fast)
    i, j = linear_sum_assignment(c, maximize=True)
    assert res.value == c[i, j].sum()
    assert certificate_errors(c, res) == []
    used = [x for x in res.row_to_col if x >= 0]
    assert len(set(used)) == len(used) == min(n, m)


def test_hungarian_edge_cases():
    assert assignment(np.zeros((0, 3))).value == 0
    for bad in (np.zeros(3), np.array([[np.nan]])):
        with pytest.raises(ValueError):
            assignment(bad)
    c = np.array([[3.0, 1.0], [2.0, 4.0]])
    res = assignment(c)
    res.u[0] -= 1
    assert "tồn tại u + v < c" in certificate_errors(c, res)
    res.v[0] = -5
    assert len(certificate_errors(c, res)) == 3


@given(instances(max_n=4, max_m=3, max_q=2))
def test_max_utility_vs_bruteforce(inst):
    u = utility_matrix(inst)
    a = max_utility_matching(inst, u)
    assert not feasibility_errors(inst, a)
    assert metrics(inst, a, u).utility == max(metrics(inst, x, u).utility for x in all_matchings(inst))


def test_mallows():
    rng = np.random.default_rng(0)
    ref = np.arange(6)
    out = mallows(rng, 4000, ref, 0.5)
    assert (np.sort(out, axis=1) == ref).all()
    # Pr[trùng tham chiếu] = 1/Z, Z = Π (1 + φ + … + φ^i)
    z = np.prod([sum(0.5**j for j in range(i + 1)) for i in range(6)])
    assert (out == ref).all(axis=1).mean() == pytest.approx(1 / z, abs=0.02)
    first = np.bincount(mallows(rng, 6000, ref, 1.0)[:, 0], minlength=6) / 6000
    assert np.abs(first - 1 / 6).max() < 0.03
    with pytest.raises(ValueError):
        mallows(rng, 1, ref, 0)
