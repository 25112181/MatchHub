"""Dữ liệu minh họa. Mọi tên người và doanh nghiệp đều là giả, sinh từ hạt giống cố định."""

from __future__ import annotations

import os
from datetime import datetime, timedelta

import numpy as np
from sqlalchemy.orm import Session

from matchhub_core.generate import mallows

from .auth import hash_password
from .db import Company, Position, Preference, Room, Student, User, set_setting

SEED = 200
DEMO_PASSWORD = "matchhub"
LAST = ["Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Vũ", "Đặng", "Bùi", "Đỗ", "Ngô", "Dương", "Lý"]
MALE = ["Minh Quân", "Đức Anh", "Gia Bảo", "Hải Nam", "Tuấn Kiệt", "Quang Huy", "Thành Long",
        "Hoàng Sơn", "Việt Dũng", "Nhật Tân", "Trung Kiên", "Anh Khoa"]
FEMALE = ["Thu Hà", "Ngọc Linh", "Phương Thảo", "Khánh Vy", "Mai Anh", "Thùy Dung", "Bảo Ngọc",
          "Hồng Nhung", "Minh Châu", "Thanh Trúc", "Lan Hương", "Diệu Anh"]
MAJORS = ["Khoa học máy tính", "Kỹ thuật máy tính", "Hệ thống thông tin"]
JOBS = [("Sao Mai Tech", [("Lập trình web", 2), ("Kiểm thử phần mềm", 2)]),
        ("Lạc Hồng Data", [("Phân tích dữ liệu", 3), ("Kỹ sư dữ liệu", 2)]),
        ("Sông Hồng Robotics", [("Lập trình nhúng", 3), ("Thị giác máy tính", 1)]),
        ("Thăng Long Cloud", [("Vận hành hệ thống", 2), ("An toàn thông tin", 2)]),
        ("Phố Cổ Games", [("Lập trình game", 2)]),
        ("Mekong Fintech", [("Ứng dụng di động", 3)])]


def fill(db: Session) -> None:
    rng = np.random.default_rng(SEED)
    demo_secret = hash_password(os.environ.get("MATCHHUB_DEMO_PASSWORD", DEMO_PASSWORD))
    admin_password = os.environ.get("MATCHHUB_ADMIN_PASSWORD", "")
    if len(admin_password) < 12:
        raise RuntimeError("Hãy đặt MATCHHUB_ADMIN_PASSWORD dài ít nhất 12 ký tự trước lần khởi tạo dữ liệu đầu tiên.")
    admin_secret = hash_password(admin_password)
    students = []
    for i in range(24):
        female = i % 2 == 1
        given = (FEMALE if female else MALE)[i // 2]
        students.append(Student(code=f"SV{i + 1:03d}", name=f"{LAST[(5 * i + i // 12) % 12]} {given}",
                                major=MAJORS[int(rng.choice(3, p=[0.5, 0.25, 0.25]))],
                                gender="Nữ" if female else "Nam"))
    db.add_all(students)
    db.add_all(Room(name=n, gender=g, capacity=c) for n, g, c in
               [("A101", "Nam", 4), ("A102", "Nam", 4), ("A103", "Nam", 4),
                ("B201", "Nữ", 4), ("B202", "Nữ", 4), ("B203", "Nữ", 4)])
    db.add(User(username="admin", password=admin_secret, role="admin", ref=None))
    db.flush()
    positions: list[Position] = []
    for i, (name, jobs) in enumerate(JOBS):
        company = Company(name=name)
        db.add(company)
        db.flush()
        db.add(User(username=f"dn{i + 1}", password=demo_secret, role="company", ref=company.id))
        for title, quota in jobs:
            positions.append(Position(code=f"VT{len(positions) + 1:02d}", company_id=company.id,
                                      title=title, quota=quota))
    db.add_all(positions)
    db.flush()

    def save(kind: str, owner: int, targets: list[int]) -> None:
        db.add_all(Preference(kind=kind, owner=owner, target=t, rank=r) for r, t in enumerate(targets))

    wish = mallows(rng, len(students), rng.permutation(len(positions)), 0.8)
    applied: list[set[int]] = [set() for _ in positions]
    for i, s in enumerate(students):
        db.add(User(username=s.code.lower(), password=demo_secret, role="student", ref=s.id))
        mine = [int(p) for p in wish[i][: int(rng.integers(3, 6))]]
        for p in mine:
            applied[p].add(i)
        save("student", s.id, [positions[p].id for p in mine])
    order = mallows(rng, len(positions), rng.permutation(len(students)), 0.9)
    for p, pos in enumerate(positions):
        save("position", pos.id, [students[i].id for i in order[p] if int(i) in applied[p]])
    for i, s in enumerate(students):
        same = [j for j in range(24) if j != i and students[j].gender == s.gender]
        save("friend", s.id, [students[int(j)].id for j in rng.permutation(same)[:2]])
    # Tám sinh viên nam xếp hạng nhau; ba người đầu ưa thích theo vòng nên không có nghiệm ổn định.
    group = [students[2 * i] for i in range(8)]
    for i, s in enumerate(group):
        rest = [int(j) for j in rng.permutation(8) if j != i]
        if i < 3:
            a, b = (i + 1) % 3, (i + 2) % 3
            rest = [a, b] + [j for j in rest if j not in (a, b)]
        save("roommate", s.id, [group[j].id for j in rest])
    set_setting(db, "deadline",
                (datetime.now() + timedelta(days=14)).replace(hour=23, minute=59).isoformat(timespec="minutes"))
    db.commit()
