"""Kiểm thử đột biến (R3): sửa từng toán tử trong một mô-đun lõi rồi xem bộ kiểm thử có phát hiện.

    python scripts/mutate.py matchhub_core/hopcroft_karp.py matchhub_core/rotations.py

Tự viết vì mutmut không chạy trực tiếp trên Windows. Mã được chép sang thư mục tạm, không sửa
mã gốc. Kết quả ghi vào experiments/results/mutation.json.
"""

from __future__ import annotations

import ast
import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SWAP: dict[type, type] = {
    ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Eq: ast.NotEq,
    ast.NotEq: ast.Eq, ast.In: ast.NotIn, ast.NotIn: ast.In, ast.Add: ast.Sub, ast.Sub: ast.Add,
    ast.And: ast.Or, ast.Or: ast.And, ast.Mod: ast.Add, ast.Mult: ast.Add,
}


def sites(tree: ast.AST) -> list[tuple[int, str]]:
    out = []
    for i, node in enumerate(ast.walk(tree)):
        if isinstance(node, ast.Compare) and type(node.ops[0]) in SWAP:
            out.append((i, "so sánh"))
        elif isinstance(node, (ast.BinOp, ast.BoolOp, ast.AugAssign)) and type(node.op) in SWAP:
            out.append((i, "toán tử"))
        elif isinstance(node, ast.Constant) and type(node.value) is int:
            out.append((i, "hằng số"))
        elif isinstance(node, (ast.Break, ast.Continue)):
            out.append((i, "điều khiển"))
    return out


def mutate(tree: ast.Module, index: int) -> tuple[str, int]:
    tree = copy.deepcopy(tree)
    node = list(ast.walk(tree))[index]
    if isinstance(node, ast.Compare):
        node.ops[0] = SWAP[type(node.ops[0])]()
    elif isinstance(node, (ast.BinOp, ast.BoolOp, ast.AugAssign)):
        node.op = SWAP[type(node.op)]()
    elif isinstance(node, ast.Constant):
        node.value += 1
    else:
        node.__class__ = ast.Pass  # type: ignore[assignment]
    return ast.unparse(tree), getattr(node, "lineno", 0)


def run(module: str, source: str) -> str:
    with tempfile.TemporaryDirectory() as tmp:
        for d in ("matchhub_core", "tests"):
            shutil.copytree(ROOT / d, Path(tmp) / d, ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy(ROOT / "pyproject.toml", tmp)
        (Path(tmp) / module).write_text(source, encoding="utf-8")
        env = {**os.environ, "NUMBA_DISABLE_JIT": "1", "PYTHONDONTWRITEBYTECODE": "1"}
        tests = ["tests/test_two_sided.py"] if "hopcroft" in module else ["tests/test_structures.py"]
        pick = "hopcroft" if "hopcroft" in module else "enumeration or rotation or egalitarian"
        try:
            done = subprocess.run([sys.executable, "-m", "pytest", "-x", "-q", "-k", pick, *tests],
                                  cwd=tmp, env=env, capture_output=True, timeout=60)
        except subprocess.TimeoutExpired:
            return "timeout"
        return "survived" if done.returncode == 0 else "killed"


def main() -> None:
    report = {}
    for module in sys.argv[1:]:
        tree = ast.parse((ROOT / module).read_text(encoding="utf-8"))
        assert run(module, ast.unparse(tree)) == "survived", "bộ kiểm thử phải đạt trên mã gốc"
        found = sites(tree)
        mutants = [(kind, *mutate(tree, i)) for i, kind in found]
        with ThreadPoolExecutor(max_workers=os.cpu_count()) as pool:
            status = list(pool.map(lambda x: run(module, x[1]), mutants))
        alive = [{"line": m[2], "kind": m[0]} for m, st in zip(mutants, status) if st == "survived"]
        report[module] = {"mutants": len(mutants), "killed": status.count("killed"),
                          "timeout": status.count("timeout"), "survived": alive,
                          "score": round(1 - len(alive) / len(mutants), 4)}
        print(module, json.dumps(report[module], ensure_ascii=False))
    out = ROOT / "experiments" / "results" / "mutation.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():  # giữ kết quả của mô-đun không chạy lại
        report = {**json.loads(out.read_text(encoding="utf-8")), **report}
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
