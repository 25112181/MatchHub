from matchhub_core.instance import Instance
from matchhub_core.kiraly import (
    employer_rank_matrix,
    blocking_pairs_with_ties,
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
