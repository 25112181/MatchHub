"""Phép quay, bạn cùng phòng, ký túc xá, ràng buộc đa dạng (T6, T7, F4–F6)."""

from itertools import product

import networkx as nx
import numpy as np
import pytest
from hypothesis import given, settings, strategies as st
from strategies import instances, roommates

from matchhub_core import Instance, InvalidInstance, student_optimal
from matchhub_core import diversity as dv
from matchhub_core import dormitory as dm
from matchhub_core.bruteforce import (all_matchings, min_roommate_blocking, roommate_matchings,
                                      stable_matchings, stable_roommates)
from matchhub_core.generate import random_instance, random_roommates
from matchhub_core.maxflow import FlowNetwork, max_weight_closure
from matchhub_core.roommates import (irving, near_stable, partition_errors, roommate_blocking_pairs,
                                     stable_partition)
from matchhub_core.rotations import (all_stable_matchings, egalitarian, egalitarian_quota, rank_cost,
                                      rotation_poset)
from matchhub_core.verify import blocking_pairs, is_stable


@given(instances(max_n=5, max_m=5))
def test_enumeration_matches_bruteforce(inst):
    ref = stable_matchings(inst)
    got = list(all_stable_matchings(inst))
    assert sorted(got) == sorted(ref)
    assert rank_cost(inst, egalitarian(inst)) == min(rank_cost(inst, a) for a in ref)
    assert egalitarian(inst) in ref


@pytest.mark.parametrize("seed", range(30))
def test_enumeration_complete_lists(seed):
    inst = random_instance(seed, 6, 6)
    ref = stable_matchings(inst)
    assert sorted(all_stable_matchings(inst)) == sorted(ref)
    assert rank_cost(inst, egalitarian(inst)) == min(rank_cost(inst, a) for a in ref)


@pytest.mark.parametrize("seed", range(40))
def test_enumeration_large_is_stable(seed):
    """Với n = 20, phép quay dài hơn 2 thường gặp: thiếu một quan hệ trước–sau sẽ lộ nghiệm sai."""
    inst = random_instance(seed, 20, 20)
    got = list(all_stable_matchings(inst, limit=500))
    assert len({tuple(a) for a in got}) == len(got)
    assert all(is_stable(inst, a) for a in got)
    assert rank_cost(inst, egalitarian(inst)) == min(rank_cost(inst, a) for a in got)


@given(instances(max_n=5, max_m=3, max_q=3))
def test_egalitarian_with_quota(inst):
    ref = stable_matchings(inst)
    got = egalitarian_quota(inst)
    assert got in ref
    assert rank_cost(inst, got) == min(rank_cost(inst, a) for a in ref)


def cyclic(k):
    """k khối 2×2 độc lập: đúng 2^k ghép cặp ổn định."""
    s, p = [], []
    for b in range(k):
        i, j = 2 * b, 2 * b + 1
        s += [[i, j], [j, i]]
        p += [[j, i], [i, j]]
    return Instance(s, p)


def test_rotation_structure():
    inst = cyclic(3)
    poset = rotation_poset(inst)
    assert len(poset.rotations) == 3 and all(not n for n in poset.needs)
    assert len(list(all_stable_matchings(inst))) == 8
    assert len(list(all_stable_matchings(inst, limit=5))) == 5
    chain = Instance([[0, 1, 2], [1, 2, 0], [2, 0, 1]], [[1, 2, 0], [2, 0, 1], [0, 1, 2]])
    poset = rotation_poset(chain)
    assert poset.needs == [set(), {0}] and len(list(all_stable_matchings(chain))) == 3
    with pytest.raises(ValueError):
        rotation_poset(Instance([[0]], [[0]], [2]))


@given(st.lists(st.tuples(st.integers(0, 6), st.integers(0, 6), st.integers(0, 9)), max_size=20))
def test_flow_vs_networkx(edges):
    net, g = FlowNetwork(7), nx.DiGraph()
    g.add_nodes_from(range(7))
    for a, b, c in edges:
        if a != b:
            net.add_edge(a, b, c)
            w = g[a][b]["capacity"] if g.has_edge(a, b) else 0
            g.add_edge(a, b, capacity=w + c)
    assert net.max_flow(0, 6) == nx.maximum_flow_value(g, 0, 6)
    side = net.source_side(0)
    assert 0 in side and 6 not in side


@given(st.lists(st.integers(-9, 9), min_size=1, max_size=7), st.data())
def test_closure_vs_bruteforce(weight, data):
    needs = [set(data.draw(st.sets(st.integers(0, v - 1), max_size=3))) if v else set()
             for v in range(len(weight))]

    def closed(c):
        return all(needs[v] <= c for v in c)

    got = max_weight_closure(weight, needs)
    subsets = ({v for v, b in enumerate(bits) if b} for bits in product((0, 1), repeat=len(weight)))
    assert closed(got)
    assert sum(weight[v] for v in got) == max(sum(weight[v] for v in c) for c in subsets if closed(c))


@given(roommates())
def test_irving_iff_exists(prefs):
    ref = stable_roommates(prefs)
    got = irving(prefs)
    assert (got is not None) == bool(ref)
    if got is not None:
        assert got in ref
    part = stable_partition(prefs)
    assert partition_errors(prefs, part.succ) == []
    assert bool(part.odd) == (not ref)  # định lý Tan


@pytest.mark.parametrize("n, seed", [(n, s) for n in (8, 10) for s in range(25)])
def test_irving_vs_bruteforce_larger(n, seed):
    prefs = random_roommates(1000 * n + seed, n)
    ref = stable_roommates(prefs)
    got = irving(prefs)
    assert got in ref if ref else got is None


@given(roommates(max_n=5))
@settings(max_examples=60)
def test_pruned_bruteforce_is_complete(prefs):
    ref = [a for a in roommate_matchings(prefs) if not roommate_blocking_pairs(prefs, a)]
    assert sorted(ref) == sorted(stable_roommates(prefs))


@given(roommates(max_n=6, complete=True))
@settings(max_examples=60)
def test_near_stable(prefs):
    partner, value = near_stable(prefs)
    assert all(partner[y] == x for x, y in enumerate(partner) if y >= 0)
    assert value == len(roommate_blocking_pairs(prefs, partner))
    assert partner.count(-1) == len(prefs) % 2
    if irving(prefs) is not None:
        assert value == 0
    else:
        assert value >= min_roommate_blocking(prefs) >= 1


def test_no_stable_roommates_certificate():
    prefs = [[1, 2, 3], [2, 0, 3], [0, 1, 3], [0, 1, 2]]
    assert irving(prefs) is None
    part = stable_partition(prefs)
    assert [sorted(c) for c in part.odd] == [[0, 1, 2]] and part.single == [3]
    assert near_stable(prefs)[1] == 1


def test_partition_checker_rejects():
    prefs = [[1, 2], [2, 0], [0, 1]]
    assert partition_errors(prefs, [1, 2, 0]) == []
    assert partition_errors(prefs, [2, 0, 1])  # sai chiều
    assert partition_errors(prefs, [0, 0, 1]) == ["succ không phải là hoán vị"]
    assert partition_errors(prefs, [0, 1, 2])
    assert "0 và 1 không chấp nhận nhau" in partition_errors([[], []], [1, 0])


@pytest.mark.parametrize("prefs, text", [([[0]], "chính mình"), ([[1, 1], [0]], "lặp")])
def test_invalid_roommates(prefs, text):
    with pytest.raises(InvalidInstance, match=text):
        irving(prefs)


def test_dormitory_basic():
    gender = ["F", "F", "F", "F", "M", "M", "M"]
    res = dm.allocate(gender, ["F", "F", "M"], [2, 2, 2], [[2], [3], [0], [1], [5], [], []])
    assert res.room_of[0] == res.room_of[2] != res.room_of[1] == res.room_of[3]
    assert res.satisfied == 5 == res.upper and res.certified and len(res.unplaced) == 1
    assert all(r < 0 or ["F", "F", "M"][r] == g for r, g in zip(res.room_of, gender))
    for bad in (lambda: dm.allocate(["F"], ["F"], [-1], [[]]),
                lambda: dm.allocate(["F"], ["F"], [1], [[0]])):
        with pytest.raises(ValueError):
            bad()


@pytest.mark.parametrize("seed", range(20))
def test_dormitory_vs_bruteforce(seed):
    rng = np.random.default_rng(seed)
    n, cap = 6, [3, 2, 1]
    wishes = [[int(t) for t in rng.permutation(n)[:2] if t != s] for s in range(n)]
    res = dm.allocate(["F"] * n, ["F"] * 3, cap, wishes)
    best = max(dm.satisfied_wishes(a, wishes) for a in product(range(3), repeat=n)
               if all(a.count(r) <= cap[r] for r in range(3)))
    assert res.satisfied == best == res.upper and res.certified and not res.unplaced
    loose = dm.allocate(["F"] * n, ["F"] * 3, cap, wishes, exact_limit=0)
    assert loose.satisfied <= best <= loose.upper


def test_dormitory_milp_without_wishes():
    assert dm._milp(["F"], ["F"], [1], {}, 1, 1.0) is None


@given(instances(max_n=4, max_m=3, max_q=2), st.data())
@settings(max_examples=60)
def test_diversity_vs_bruteforce(inst, data):
    majors = [data.draw(st.sampled_from("AB")) for _ in range(inst.n)]
    company = [p % 2 for p in range(inst.m)]
    rules = [dv.Rule(c, "A", data.draw(st.sampled_from([0.25, 0.5, 1.0]))) for c in (0, 1)]
    need = data.draw(st.integers(0, 2))
    res = dv.min_blocking_with_rules(inst, company, majors, rules, min_matched=need)
    ok = [len(blocking_pairs(inst, a)) for a in all_matchings(inst)
          if sum(p >= 0 for p in a) >= need and not dv.rule_violations(a, company, majors, rules)]
    if not ok:
        assert res.assigned is None and res.status == "infeasible"
        return
    assert res.assigned is not None and res.status == "optimal" and res.gap == 0
    assert not dv.rule_violations(res.assigned, company, majors, rules)
    assert len(blocking_pairs(inst, res.assigned)) == res.upper == res.lower == min(ok)


def test_diversity_conflict():
    inst = Instance([[0], [0]], [[0, 1]], [1])
    rules = [dv.Rule(0, "B", 1.0)]
    stable = student_optimal(inst).assigned
    assert dv.rule_violations(stable, [0], ["A", "B"], rules) == [
        {"company": 0, "major": "B", "ratio": 1.0, "have": 0, "total": 1}]
    res = dv.min_blocking_with_rules(inst, [0], ["A", "B"], rules, min_matched=1)
    assert res.assigned == [-1, 0] and res.upper == 1
    assert dv.min_blocking_with_rules(inst, [0], ["A", "C"], rules, min_matched=1).status == "infeasible"
    assert dv.DiversityResult(None, "timeout", 0, None).gap is None
    assert dv.DiversityResult([], "feasible", 1, 2).gap == 0.5
