"""Chiến lược sinh dữ liệu cho Hypothesis."""

from hypothesis import strategies as st

from matchhub_core import Instance


@st.composite
def instances(draw, max_n=5, max_m=4, max_q=1, square=False):
    n = draw(st.integers(1, max_n))
    m = n if square else draw(st.integers(1, max_m))

    def prefs(count, items):
        full = st.permutations(range(items))
        if square:
            return [list(draw(full)) for _ in range(count)]
        return [list(draw(full))[: draw(st.integers(0, items))] for _ in range(count)]

    quota = [draw(st.integers(0 if max_q > 1 else 1, max_q)) for _ in range(m)]
    return Instance(prefs(n, m), prefs(m, n), quota)


@st.composite
def roommates(draw, max_n=7, complete=False):
    n = draw(st.integers(2, max_n))
    out = []
    for x in range(n):
        others = draw(st.permutations([y for y in range(n) if y != x]))
        out.append(list(others) if complete else list(others)[: draw(st.integers(0, n - 1))])
    return out
