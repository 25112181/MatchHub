"""Vẽ các hình trong báo cáo từ experiments/results vào docs/nguon."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "docs" / "nguon"
INK, SOFT, GREEN, ORANGE, RED, LINE = "#153243", "#536b78", "#0d7a6f", "#c8621b", "#b3262e", "#d5dfe3"
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 11, "axes.edgecolor": SOFT, "text.color": INK,
                     "axes.labelcolor": INK, "xtick.color": SOFT, "ytick.color": SOFT, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.color": LINE, "grid.linewidth": .7,
                     "axes.axisbelow": True})


def load(name: str) -> dict:
    return json.loads((HERE / "results" / f"{name}.json").read_text(encoding="utf-8"))


def save(fig, name: str) -> None:
    fig.savefig(OUT / name, dpi=200, bbox_inches="tight")
    plt.close(fig)


def log_axes(ax, xs) -> None:
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks(xs, [f"{x:,}".replace(",", " ") for x in xs])
    ax.minorticks_off()
    ax.set_xlabel("n")


def growth() -> None:
    rows = load("gs_growth")["rows"]
    fig, ax = plt.subplots(figsize=(6.6, 3.8))
    xs = sorted({r["n"] for r in rows})
    for case, color, ref, text in (("giống hệt nhau", ORANGE, "same", "Cùng một danh sách"),
                                   ("ngẫu nhiên đều", GREEN, "uni", "Ngẫu nhiên đều")):
        sel = [r for r in rows if r["case"] == case]
        ys = [r["proposals"] for r in sel]
        ax.plot(xs, ys, "o-", color=color, lw=2)
        ax.annotate(text, (xs[-1], ys[-1]), xytext=(8, 0), textcoords="offset points", va="center", color=color, weight="bold")
        curve = [n * (n + 1) / 2 for n in xs] if ref == "same" else [r["harmonic"] for r in sel]
        ax.plot(xs, curve, "--", color=INK, lw=1)
        ax.annotate("n(n+1)/2" if ref == "same" else "n ln n", (xs[1], curve[1]), xytext=(0, 9 if ref == "same" else -16),
                    textcoords="offset points", ha="right" if ref == "same" else "left")
    log_axes(ax, xs)
    ax.set_ylabel("Số lời đề nghị")
    save(fig, "fig_gs.png")


def hungary() -> None:
    rows = load("n2_hungarian")["rows"]
    fig, ax = plt.subplots(figsize=(6.6, 3.8))
    xs = sorted({r["n"] for r in rows})
    ends = []
    for kind, color in (("khó", ORANGE), ("đều", GREEN)):
        sel = [r for r in rows if r["kind"] == kind]
        for key, style, who in (("time", "o-", "MatchHub"), ("scipy", "s--", "SciPy")):
            ys = [r[key]["median"] for r in sel]
            ax.plot(xs, ys, style, color=color, lw=2 if key == "time" else 1.3, ms=5, mfc=color if key == "time" else "white")
            ends.append([ys[-1], f"{who}, ma trận {kind}", color])
    ax.axhline(30, color=RED, lw=1.2)
    ax.annotate("Ngưỡng 30 giây", (xs[0], 30), xytext=(0, 5), textcoords="offset points", color=RED)
    log_axes(ax, xs)
    top = 1e9
    for y, text, color in sorted(ends, reverse=True):
        top = min(y, top / 1.9)  # tránh chồng nhãn
        ax.annotate(text, (xs[-1], y), xytext=(xs[-1] * 1.12, top), color=color, va="center")
    ax.set_ylabel("Thời gian (giây)")
    save(fig, "fig_hungary.png")


def fair() -> None:
    rows = load("n4_fair")["rows"]
    fig, ax = plt.subplots(figsize=(6.6, 3.8))
    xs = range(len(rows))
    for i, (key, name) in enumerate((("student", "Tốt nhất cho sinh viên"), ("fair", "Công bằng"), ("company", "Tốt nhất cho vị trí"))):
        for x, r in zip(xs, rows):
            a, b = r[key]
            px = x + (i - 1) * .24
            ax.plot([px, px], [a, b], color=LINE, lw=5, zorder=1, solid_capstyle="round")
            ax.scatter([px], [a], color=GREEN, zorder=3, s=42, label="Sinh viên" if x == i == 0 else None)
            ax.scatter([px], [b], color=ORANGE, marker="s", zorder=3, s=38, label="Vị trí" if x == i == 0 else None)
    ax.set_yscale("log")
    ax.set_yticks([3, 5, 10, 20, 50], ["3", "5", "10", "20", "50"])
    ax.minorticks_off()
    ax.set_xticks([x + d for x in xs for d in (-.24, 0, .24)], ["SV", "CB", "VT"] * len(rows))
    for x, r in zip(xs, rows):
        ax.annotate(f"n = {r['n']}", (x, 0), xycoords=("data", "axes fraction"), xytext=(0, -32), textcoords="offset points", ha="center")
    ax.grid(axis="x", visible=False)
    ax.set_ylabel("Hạng trung bình (thấp là tốt)")
    ax.legend(frameon=False, loc="upper left")
    fig.text(.5, -.06, "SV: tốt nhất cho sinh viên;  CB: công bằng;  VT: tốt nhất cho vị trí", ha="center", color=SOFT, size=10)
    save(fig, "fig_fair.png")


def rooms() -> None:
    rows = load("roommates_odds")["rows"]
    fig, ax = plt.subplots(figsize=(6.6, 3.2))
    ys = [100 * r["solvable"] / r["count"] for r in rows]
    ax.bar([str(r["n"]) for r in rows], ys, color=GREEN, width=.6)
    for i, y in enumerate(ys):
        ax.annotate(f"{y:.1f}".replace(".", ",") + " %", (i, y), xytext=(0, 4), textcoords="offset points", ha="center")
    ax.set_ylim(0, 108)
    ax.grid(axis="x", visible=False)
    ax.set_xlabel("Số người n")
    ax.set_ylabel("Có nghiệm ổn định (%)")
    save(fig, "fig_rooms.png")


def architecture() -> None:
    fig, ax = plt.subplots(figsize=(8.6, 4.3))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 50)
    ax.axis("off")

    def box(x, y, w, h, title, sub, face, color=INK):
        ax.add_patch(plt.Rectangle((x, y), w, h, facecolor=face, edgecolor="none"))
        ax.text(x + w / 2, y + h / 2 + (1.7 if sub else 0), title, ha="center", va="center", weight="bold", color=color, size=10.5)
        if sub:
            ax.text(x + w / 2, y + h / 2 - 2.1, sub, ha="center", va="center", color=color, size=8.8)

    def arrow(x1, y1, x2, y2, text="", dx=1.2):
        ax.annotate("", (x2, y2), (x1, y1), arrowprops={"arrowstyle": "<|-|>", "color": SOFT, "lw": 1.3})
        if text:
            ax.text((x1 + x2) / 2 + dx, (y1 + y2) / 2, text, va="center", color=SOFT, size=9)

    for x, name in ((0, "Nhà trường"), (24.5, "Sinh viên"), (49, "Doanh nghiệp")):
        box(x, 40, 22, 9, name, "React, TypeScript", "#e0f1ee")
    box(0, 22, 71, 11, "Lớp dịch vụ: FastAPI", "phân quyền, kiểm tra dữ liệu, giải thích, CSV", INK, "white")
    box(79, 22, 21, 11, "Cơ sở dữ liệu", "SQLite / PostgreSQL", "#fbeadd")
    ax.add_patch(plt.Rectangle((0, 0), 100, 15, facecolor="#f1f5f6", edgecolor="none"))
    ax.text(2, 12.2, "Lớp lõi: matchhub_core (không phụ thuộc hai lớp trên)", weight="bold", size=10.5, va="center")
    for i, (a, b) in enumerate((("Ghép cặp ổn định", "GS, phép quay"), ("Ghép cặp tối ưu", "HK, Hungary"),
                                ("Bạn cùng phòng", "Irving, Tan"), ("Phòng, tỷ lệ ngành", "tham lam, HiGHS"),
                                ("Kiểm chứng", "cặp chặn, lý do"))):
        box(2 + i * 19.4, 1.5, 18.4, 8.3, a, b, "white")
    arrow(35.5, 33, 35.5, 40, "REST, JSON")
    arrow(35.5, 15, 35.5, 22, "danh sách số nguyên")
    arrow(71, 27.5, 79, 27.5)
    save(fig, "fig_arch.png")


if __name__ == "__main__":
    for draw in (growth, hungary, fair, rooms, architecture):
        draw()
