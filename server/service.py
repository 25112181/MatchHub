"""Nối cơ sở dữ liệu với lõi thuật toán: dựng bài toán, chạy và diễn giải kết quả."""

from __future__ import annotations

import csv
import io
from collections import defaultdict
from dataclasses import dataclass
from typing import Any, Iterable, Sequence

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from matchhub_core import Instance, position_optimal, student_optimal
from matchhub_core.kiraly import kiraly, employer_rank_matrix
from matchhub_core.diversity import Rule, min_blocking_with_rules, rule_violations
from matchhub_core.dormitory import allocate
from matchhub_core.hopcroft_karp import maximum_matching
from matchhub_core.hungarian import max_utility_matching
from matchhub_core.roommates import irving, near_stable, roommate_blocking_pairs, stable_partition
from matchhub_core.rotations import egalitarian_quota
from matchhub_core.verify import blocking_pairs, explain, metrics, utility_matrix

from .db import Company, Position, Preference, Room, Student

MODES = {
    "stable": "Ổn định, tốt nhất cho sinh viên",
    "stable_company": "Ổn định, tốt nhất cho doanh nghiệp",
    "fair": "Ổn định, công bằng hai phía",
    "cardinality": "Nhiều cặp nhất",
    "utility": "Tổng lợi ích lớn nhất",
    "kiraly": "Ổn định, xấp xỉ số cặp tối đa (Király)",
}


class DataError(ValueError):
    """Lỗi dữ liệu có thể hiển thị cho người dùng."""

    def __init__(self, errors: Sequence[str]):
        super().__init__("; ".join(errors))
        self.errors = list(errors)


def load_prefs(db: Session, kind: str) -> dict[int, list[int]]:
    out: dict[int, list[int]] = defaultdict(list)
    query = select(Preference).where(Preference.kind == kind).order_by(Preference.owner, Preference.rank)
    for row in db.scalars(query):
        out[row.owner].append(row.target)
    return out


def save_prefs(db: Session, kind: str, owner: int, targets: Sequence[int], allowed: Iterable[int]) -> None:
    ok = set(allowed)
    errors = []
    if len(set(targets)) != len(targets):
        errors.append("Danh sách có mục bị lặp.")
    unknown = [t for t in targets if t not in ok]
    if unknown:
        errors.append(f"Danh sách có {len(unknown)} mục không tồn tại hoặc không được phép chọn.")
    if errors:
        raise DataError(errors)
    db.execute(delete(Preference).where(Preference.kind == kind, Preference.owner == owner))
    db.add_all(Preference(kind=kind, owner=owner, target=t, rank=i) for i, t in enumerate(targets))


@dataclass
class Problem:
    inst: Instance
    students: list[Student]
    positions: list[Position]
    companies: dict[int, Company]

    def student_index(self, sid: int) -> int:
        for i, s in enumerate(self.students):
            if s.id == sid:
                return i
        raise DataError(["Không tìm thấy sinh viên."])


def load_problem(db: Session) -> Problem:
    students = list(db.scalars(select(Student).order_by(Student.id)))
    positions = list(db.scalars(select(Position).order_by(Position.id)))
    companies = {c.id: c for c in db.scalars(select(Company))}
    if not students or not positions:
        raise DataError(["Cần có ít nhất một sinh viên và một vị trí."])
    si = {s.id: i for i, s in enumerate(students)}
    pi = {p.id: i for i, p in enumerate(positions)}
    sp, pp = load_prefs(db, "student"), load_prefs(db, "position")
    inst = Instance([[pi[t] for t in sp.get(s.id, []) if t in pi] for s in students],
                    [[si[t] for t in pp.get(p.id, []) if t in si] for p in positions],
                    [p.quota for p in positions])
    return Problem(inst, students, positions, companies)


def run_all(prob: Problem, alpha: float) -> dict[str, Any]:
    """Chạy mọi chế độ. Kết quả lưu theo id để không phụ thuộc thứ tự dòng trong cơ sở dữ liệu."""
    inst = prob.inst
    utility = utility_matrix(inst, alpha)
    results = {
        "stable": student_optimal(inst).assigned,
        "stable_company": position_optimal(inst).assigned,
       "kiraly": kiraly(
    inst,
    employer_rank_matrix(
        [[[s] for s in prefs] for prefs in inst.position_prefs],
        inst.n,
    ),
).matching,
        "fair": egalitarian_quota(inst),
        "cardinality": maximum_matching(inst.edges(), inst.quota).assigned,
        "utility": max_utility_matching(inst, utility),
    }
    return {
        "alpha": alpha,
        "modes": [{"id": k, "name": MODES[k], "metrics": metrics(inst, a, utility).as_dict(),
                   "assigned": encode(prob, a),
                   "blocking": [[prob.students[s].id, prob.positions[p].id]
                                for s, p in blocking_pairs(inst, a)]}
                  for k, a in results.items()],
    }


def encode(prob: Problem, assigned: Sequence[int]) -> dict[str, int]:
    return {str(prob.students[s].id): prob.positions[p].id for s, p in enumerate(assigned) if p >= 0}


def decode(prob: Problem, assigned: dict[str, int]) -> list[int]:
    pi = {p.id: i for i, p in enumerate(prob.positions)}
    return [pi.get(assigned.get(str(s.id), -1), -1) for s in prob.students]


def explain_student(prob: Problem, assigned: Sequence[int], s: int, names: bool) -> dict[str, Any]:
    """Lời giải thích cho một sinh viên. ``names=False`` ẩn danh tính người khác."""
    you = "sinh viên này" if names else "bạn"
    items = []
    for w in explain(prob.inst, assigned, s):
        pos = prob.positions[w["position"]]
        text = {
            "not_ranked": f"Doanh nghiệp không đưa {you} vào danh sách xếp hạng.",
            "no_quota": "Vị trí này không có chỉ tiêu.",
            "full": f"Đã nhận đủ {pos.quota} người, người cuối xếp hạng {w.get('cutoff')}; "
                    f"{you} xếp hạng {w.get('rank')}.",
            "blocking": f"{you[0].upper() + you[1:]} (hạng {w.get('rank')}) được ưu tiên hơn người đang nhận hoặc vị trí "
                        "còn trống. Kết quả này không ổn định.",
        }[w["reason"]]
        item = {"wish": w["wish"], "position": pos.id, "title": pos.title,
                "company": prob.companies[pos.company_id].name, "reason": w["reason"], "text": text}
        if names:
            item["holders"] = [prob.students[t].name for t in w["holders"]]
        items.append(item)
    p = assigned[s]
    got = None
    if p >= 0:
        pos = prob.positions[p]
        got = {"position": pos.id, "title": pos.title, "company": prob.companies[pos.company_id].name,
               "wish": int(prob.inst.student_rank[s, p]) + 1}
    return {"student": prob.students[s].name, "result": got, "missed": items}


def run_diversity(prob: Problem, raw: list[dict[str, Any]], keep_size: bool) -> dict[str, Any]:
    order = {cid: i for i, cid in enumerate(prob.companies)}
    majors = [s.major for s in prob.students]
    errors = []
    for r in raw:
        if r["company"] not in order:
            errors.append(f"Không có doanh nghiệp mã {r['company']}.")
        if r["major"] not in majors:
            errors.append(f"Không có sinh viên ngành {r['major']}.")
    if errors:
        raise DataError(errors)
    company_of = [order[p.company_id] for p in prob.positions]
    rules = [Rule(order[r["company"]], r["major"], r["ratio"]) for r in raw]
    ids = list(prob.companies)
    stable = student_optimal(prob.inst).assigned

    def describe(assigned: Sequence[int]) -> list[dict[str, Any]]:
        return [{**v, "company": prob.companies[ids[int(v["company"])]].name}
                for v in rule_violations(assigned, company_of, majors, rules)]

    size = sum(p >= 0 for p in stable) if keep_size else 0
    res = min_blocking_with_rules(prob.inst, company_of, majors, rules, min_matched=size, time_limit=15)
    out: dict[str, Any] = {"violations": describe(stable), "status": res.status, "lower": res.lower,
                           "upper": res.upper, "gap": res.gap, "assigned": None}
    if res.assigned is not None:
        u = utility_matrix(prob.inst)
        out["assigned"] = encode(prob, res.assigned)
        out["metrics"] = metrics(prob.inst, res.assigned, u).as_dict()
        out["before"] = metrics(prob.inst, stable, u).as_dict()
        out["blocking"] = [[prob.students[s].name, prob.positions[p].title]
                           for s, p in blocking_pairs(prob.inst, res.assigned)]
    return out


def run_dormitory(db: Session) -> dict[str, Any]:
    students = list(db.scalars(select(Student).order_by(Student.id)))
    rooms = list(db.scalars(select(Room).order_by(Room.id)))
    si = {s.id: i for i, s in enumerate(students)}
    wish = load_prefs(db, "friend")
    wishes = [[si[t] for t in wish.get(s.id, []) if t in si] for s in students]
    res = allocate([s.gender for s in students], [r.gender for r in rooms],
                   [r.capacity for r in rooms], wishes, time_limit=5)
    return {
        "satisfied": res.satisfied, "upper": res.upper, "certified": res.certified,
        "total": sum(len(w) for w in wishes),
        "unplaced": [students[s].name for s in res.unplaced],
        "rooms": [{"name": r.name, "gender": r.gender, "capacity": r.capacity,
                   "people": [{"name": students[s].name,
                               "wishes": [{"name": students[t].name, "ok": res.room_of[t] == i}
                                          for t in wishes[s]]}
                              for s in range(len(students)) if res.room_of[s] == i]}
                  for i, r in enumerate(rooms)],
    }


def run_roommates(names: Sequence[str], prefs: Sequence[Sequence[int]]) -> dict[str, Any]:
    exact = irving(prefs)
    if exact is not None:
        partner, count, odd = exact, 0, []
    else:
        partner, count = near_stable(prefs)
        odd = stable_partition(prefs).odd
    return {
        "stable": exact is not None,
        "blocking": [[names[a], names[b]] for a, b in roommate_blocking_pairs(prefs, partner)],
        "count": count,
        "pairs": [[names[x], names[y]] for x, y in enumerate(partner) if y > x],
        "single": [names[x] for x, y in enumerate(partner) if y < 0],
        "odd": [[names[x] for x in cyc] for cyc in odd],
    }


# ---- Nhập CSV -------------------------------------------------------------------------------

HEADERS = {
    "students": ["ma_sv", "ho_ten", "nganh", "gioi_tinh"],
    "positions": ["ma_vt", "doanh_nghiep", "ten_vi_tri", "chi_tieu"],
    "student_prefs": ["ma_sv", "thu_tu", "ma_vt"],
    "position_prefs": ["ma_vt", "thu_tu", "ma_sv"],
}


def import_csv(db: Session, kind: str, raw: bytes) -> int:
    """Đọc và kiểm tra toàn bộ tệp trước khi ghi; có lỗi thì không ghi dòng nào."""
    if kind not in HEADERS:
        raise DataError([f"Loại tệp không hợp lệ: {kind}."])
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise DataError(["Tệp không phải văn bản UTF-8. Trong Excel hãy lưu dạng CSV UTF-8."]) from None
    reader = csv.DictReader(io.StringIO(text))
    want = HEADERS[kind]
    if reader.fieldnames is None or [h.strip() for h in reader.fieldnames] != want:
        raise DataError([f"Dòng tiêu đề phải là: {','.join(want)}"])
    rows, errors = [], []
    for i, row in enumerate(reader, start=2):
        if None in row or any(v is None or not v.strip() for v in row.values()):
            errors.append(f"Dòng {i}: thiếu hoặc thừa cột.")
        else:
            rows.append((i, {k: v.strip() for k, v in row.items()}))
    count = _store(db, kind, rows, errors)
    if errors:
        db.rollback()
        raise DataError(errors[:20] + ([f"… và {len(errors) - 20} lỗi khác."] if len(errors) > 20 else []))
    db.commit()
    return count


def _store(db: Session, kind: str, rows: list[tuple[int, dict[str, str]]], errors: list[str]) -> int:
    students = {s.code: s for s in db.scalars(select(Student))}
    positions = {p.code: p for p in db.scalars(select(Position))}

    def integer(i: int, value: str, name: str, low: int) -> int:
        if not (value.isascii() and value.isdigit() and int(value) >= low):
            errors.append(f"Dòng {i}: {name} phải là số nguyên từ {low}, nhận được “{value}”.")
            return low
        return int(value)

    if kind in ("students", "positions"):
        seen: set[str] = set()
        companies = {c.name: c for c in db.scalars(select(Company))}
        for i, r in rows:
            code = r["ma_sv" if kind == "students" else "ma_vt"]
            if code in seen:
                errors.append(f"Dòng {i}: mã {code} bị lặp.")
            seen.add(code)
            if kind == "students":
                if r["gioi_tinh"] not in ("Nam", "Nữ"):
                    errors.append(f"Dòng {i}: giới tính phải là Nam hoặc Nữ.")
                s = students.get(code) or Student(code=code)
                s.name, s.major, s.gender = r["ho_ten"], r["nganh"], r["gioi_tinh"]
                db.add(s)
            else:
                company = companies.get(r["doanh_nghiep"])
                if company is None:
                    company = companies[r["doanh_nghiep"]] = Company(name=r["doanh_nghiep"])
                    db.add(company)
                    db.flush()
                p = positions.get(code) or Position(code=code)
                p.company_id, p.title = company.id, r["ten_vi_tri"]
                p.quota = integer(i, r["chi_tieu"], "chỉ tiêu", 0)
                db.add(p)
        return len(rows)

    by_student = kind == "student_prefs"
    own, other = (students, positions) if by_student else (positions, students)
    ck, tk = ("ma_sv", "ma_vt") if by_student else ("ma_vt", "ma_sv")
    lists: dict[int, dict[int, int]] = defaultdict(dict)
    for i, r in rows:
        order = integer(i, r["thu_tu"], "thứ tự", 1)
        if r[ck] not in own or r[tk] not in other:
            errors.append(f"Dòng {i}: mã {r[ck] if r[ck] not in own else r[tk]} chưa có trong hệ thống.")
            continue
        mine = lists[own[r[ck]].id]
        target = other[r[tk]].id
        if order in mine:
            errors.append(f"Dòng {i}: {r[ck]} có hai mục cùng thứ tự {order}.")
        elif target in mine.values():
            errors.append(f"Dòng {i}: {r[ck]} chọn {r[tk]} hai lần.")
        mine[order] = target
    if not errors:
        side = "student" if by_student else "position"
        for owner, mine in lists.items():
            save_prefs(db, side, owner, [mine[k] for k in sorted(mine)], mine.values())
    return len(rows)
