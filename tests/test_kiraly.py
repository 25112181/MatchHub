
from itertools import product
import random

from matchhub_core.instance import Instance
from matchhub_core.kiraly import (
    employer_rank_matrix,
    blocking_pairs_with_ties,
    kiraly,
)


def test_employer_rank_matrix():
    prefs = [
        [[0, 2], [1]],
        [[1], [0, 2]],
    ]

    rank = employer_rank_matrix(prefs, 3)

    assert rank == [
        [0, 1, 0],
        [1, 0, 1],
    ]


def test_blocking_pairs_with_ties():
    inst = Instance(
        student_prefs=[[0], [0]],
        position_prefs=[[0, 1]],
        quota=[1],
    )

    employer_rank = [[0, 1]]
    matching = [-1, 0]

    blocked = blocking_pairs_with_ties(
        inst,
        employer_rank,
        matching,
    )

    assert blocked == [(0, 0)]


def test_kiraly_with_ties():
    inst = Instance(
        student_prefs=[[0], [0]],
        position_prefs=[[0, 1]],
        quota=[1],
    )

    employer_rank = [[0, 0]]

    result = kiraly(inst, employer_rank)

    assert result.matched == 1
    assert result.stable is True
    assert result.blocking_pairs == []


def maximum_stable_size(inst, employer_rank):
    choices = [
        [-1, *edges]
        for edges in inst.edges()
    ]

    best = 0

    for matching in product(*choices):
        matching = list(matching)

        valid = all(
            matching.count(p) <= inst.quota[p]
            for p in range(inst.m)
        )

        if not valid:
            continue

        blocked = blocking_pairs_with_ties(
            inst,
            employer_rank,
            matching,
        )

        if not blocked:
            best = max(
                best,
                sum(p >= 0 for p in matching),
            )

    return best


def test_kiraly_approximation_ratio():
    inst = Instance(
        student_prefs=[
            [0, 1],
            [0, 1],
            [1, 0],
        ],
        position_prefs=[
            [0, 1, 2],
            [0, 1, 2],
        ],
        quota=[1, 1],
    )

    employer_rank = [
        [0, 0, 1],
        [0, 1, 1],
    ]

    result = kiraly(inst, employer_rank)

    optimum = maximum_stable_size(
        inst,
        employer_rank,
    )

    assert result.stable is True
    assert result.matched >= (2 * optimum) / 3
def test_kiraly_many_small_instances():
    rng = random.Random(20261229)

    for case in range(1000):
        n = rng.randint(1, 5)
        m = rng.randint(1, 3)

        student_prefs = [
            rng.sample(range(m), rng.randint(0, m))
            for _ in range(n)
        ]

        position_prefs = [
            list(range(n))
            for _ in range(m)
        ]

        quota = [
            rng.randint(0, 2)
            for _ in range(m)
        ]

        inst = Instance(
            student_prefs=student_prefs,
            position_prefs=position_prefs,
            quota=quota,
        )

        employer_rank = [
            [rng.randint(0, 2) for _ in range(n)]
            for _ in range(m)
        ]

        result = kiraly(inst, employer_rank)

        optimum = maximum_stable_size(
            inst,
            employer_rank,
        )

        assert result.stable, (
            f"Case {case}: thuật toán tạo matching không ổn định"
        )

        assert 3 * result.matched >= 2 * optimum, (
            f"Case {case}: không đạt tỷ lệ 2/3; "
            f"matched={result.matched}, optimum={optimum}"
        )
def test_second_chance_priority_with_ties():
    inst = Instance(
        student_prefs=[
            [0, 1],
            [0],
        ],
        position_prefs=[
            [0, 1],
            [0],
        ],
        quota=[1, 1],
    )

    employer_rank = [
        [0, 0],
        [0, 0],
    ]

    result = kiraly(inst, employer_rank)

    assert result.stable is True
    assert result.matched == 2
    assert result.matching == [1, 0]        