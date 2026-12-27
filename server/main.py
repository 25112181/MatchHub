"""REST API của MatchHub và phục vụ giao diện đã dựng sẵn."""

from __future__ import annotations

import csv
import io
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, AsyncIterator

from fastapi import Depends, FastAPI, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from matchhub_core import Instance, InvalidInstance
from matchhub_core.gale_shapley import student_optimal_python

from . import seed, service
from .auth import check_password, current_user, need, sign_in, hash_password
from .db import (Base, Company, Login, Position, Preference, SessionLocal, Student, User, engine, get_db,
                 get_setting, set_setting)

DIST = Path(__file__).resolve().parent.parent / "web" / "dist"


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        if db.scalar(select(func.count(User.id))) == 0:
            seed.fill(db)
    yield


app = FastAPI(title="MatchHub API", version="1.0.0", lifespan=lifespan)


@app.exception_handler(service.DataError)
@app.exception_handler(InvalidInstance)
async def data_error(_: Request, exc: Exception) -> JSONResponse:
    return JSONResponse({"detail": getattr(exc, "errors")}, status_code=422)


class Credentials(BaseModel):
    username: str
    password: str


class Ranking(BaseModel):
    targets: list[int] = Field(max_length=5000)


class StudentForm(BaseModel):
    positions: list[int] | None = Field(None, max_length=500)
    friends: list[int] | None = Field(None, max_length=10)
    roommates: list[int] | None = Field(None, max_length=500)


class Deadline(BaseModel):
    deadline: datetime


class RunRequest(BaseModel):
    alpha: float = Field(0.5, ge=0, le=1)


class ModeRequest(BaseModel):
    mode: str


class RuleIn(BaseModel):
    company: int
    major: str
    ratio: float = Field(ge=0, le=1)


class DiversityRequest(BaseModel):
    rules: list[RuleIn] = Field(min_length=1, max_length=50)
    keep_size: bool = True


class LabRequest(BaseModel):
    student_prefs: list[list[int]] = Field(max_length=30)
    position_prefs: list[list[int]] = Field(max_length=30)
    quota: list[int] = []


class RoommateRequest(BaseModel):
    names: list[str] = Field(max_length=200)
    prefs: list[list[int]] = Field(max_length=200)


def ensure_open(db: Session) -> None:
    deadline = datetime.fromisoformat(get_setting(db, "deadline"))
    if datetime.now() > deadline:
        raise HTTPException(403, f"Đã quá hạn nhập nguyện vọng ({deadline:%H:%M %d/%m/%Y}).")


def latest(db: Session) -> dict[str, Any]:
    run = get_setting(db, "run")
    if run is None:
        raise HTTPException(404, "Chưa có kết quả. Hãy chạy ghép cặp trước.")
    return dict(run)


def pick_mode(run: dict[str, Any], mode: str) -> dict[str, Any]:
    for m in run["modes"]:
        if m["id"] == mode:
            return dict(m)
    raise HTTPException(404, "Không có chế độ này.")


def position_list(db: Session) -> list[dict[str, Any]]:
    names = {c.id: c.name for c in db.scalars(select(Company))}
    return [{"id": p.id, "code": p.code, "title": p.title, "company": names[p.company_id],
             "company_id": p.company_id, "quota": p.quota}
            for p in db.scalars(select(Position).order_by(Position.id))]


# ---- Tài khoản --------------------------------------------------------------------------------

@app.post("/api/login")
def login(body: Credentials, db: Session = Depends(get_db)) -> dict[str, Any]:
    token, user = sign_in(db, body.username.strip(), body.password)
    return {"token": token, "role": user.role, "username": user.username}

class PasswordChange(BaseModel):
    old_password: str
    new_password: str = Field(min_length=8, max_length=128)


@app.post("/api/change-password")
def change_password(
    body: PasswordChange,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    if not check_password(body.old_password, user.password):
        raise HTTPException(400, "Mật khẩu hiện tại không đúng.")
    user.password = hash_password(body.new_password)
    db.commit()
    return {"message": "Đổi mật khẩu thành công."}


class PasswordChangeBeforeLogin(BaseModel):
    username: str
    old_password: str
    new_password: str = Field(min_length=8, max_length=128)


@app.post("/api/change-password-before-login")
def change_password_before_login(
    body: PasswordChangeBeforeLogin,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    username = body.username.strip()
    user = db.scalar(select(User).where(User.username == username))

    if user is None or user.role not in ("student", "company"):
        raise HTTPException(400, "Thông tin tài khoản không hợp lệ.")

    if username in ("sv004", "dn1"):
        raise HTTPException(403, "Tài khoản demo không hỗ trợ đổi mật khẩu.")

    if not check_password(body.old_password, user.password):
        raise HTTPException(400, "Mật khẩu hiện tại không đúng.")

    user.password = hash_password(body.new_password)
    db.commit()
    return {"message": "Đổi mật khẩu thành công."}

# ---- Sinh viên ----------------------------------------------------------------------------------

@app.get("/api/student")
def student_home(user: User = Depends(need("student")), db: Session = Depends(get_db)) -> dict[str, Any]:
    me = db.get(Student, user.ref)
    if me is None:
        raise HTTPException(404, "Hồ sơ sinh viên không còn tồn tại.")
    mates = db.scalars(select(Student).where(Student.gender == me.gender, Student.id != me.id)
                       .order_by(Student.name))
    out: dict[str, Any] = {
        "me": {"name": me.name, "code": me.code, "major": me.major},
        "deadline": get_setting(db, "deadline"),
        "positions": position_list(db),
        "mates": [{"id": s.id, "name": s.name, "major": s.major} for s in mates],
        "choices": service.load_prefs(db, "student").get(me.id, []),
        "friends": service.load_prefs(db, "friend").get(me.id, []),
        "roommates": service.load_prefs(db, "roommate").get(me.id, []),
        "published": None,
    }
    published = get_setting(db, "published")
    if published:
        prob = service.load_problem(db)
        assigned = service.decode(prob, published["assigned"])
        out["published"] = service.explain_student(prob, assigned, prob.student_index(me.id), names=False)
        out["published"]["mode"] = published["name"]
    return out


@app.put("/api/student")
def student_save(body: StudentForm, user: User = Depends(need("student")),
                 db: Session = Depends(get_db)) -> dict[str, bool]:
    ensure_open(db)
    assert user.ref is not None
    me = db.get(Student, user.ref)
    if me is None:
        raise HTTPException(404, "Hồ sơ sinh viên không còn tồn tại.")
    mates = set(db.scalars(select(Student.id).where(Student.gender == me.gender, Student.id != me.id)))
    if body.positions is not None:
        service.save_prefs(db, "student", me.id, body.positions, db.scalars(select(Position.id)))
    if body.friends is not None:
        service.save_prefs(db, "friend", me.id, body.friends, mates)
    if body.roommates is not None:
        service.save_prefs(db, "roommate", me.id, body.roommates, mates)
    db.commit()
    return {"ok": True}


# ---- Doanh nghiệp -------------------------------------------------------------------------------

@app.get("/api/company")
def company_home(user: User = Depends(need("company")), db: Session = Depends(get_db)) -> dict[str, Any]:
    company = db.get(Company, user.ref)
    if company is None:
        raise HTTPException(404, "Hồ sơ doanh nghiệp không còn tồn tại.")
    students = {s.id: {"id": s.id, "name": s.name, "major": s.major}
                for s in db.scalars(select(Student))}
    ranking = service.load_prefs(db, "position")
    published = get_setting(db, "published")
    positions = []
    for p in db.scalars(select(Position).where(Position.company_id == company.id).order_by(Position.id)):
        applied = db.scalars(select(Preference.owner).where(Preference.kind == "student",
                                                            Preference.target == p.id))
        positions.append({
            "id": p.id, "title": p.title, "quota": p.quota, "ranking": ranking.get(p.id, []),
            "applicants": [students[s] for s in applied if s in students],
            "accepted": [students[int(s)]["name"] for s, q in published["assigned"].items() if q == p.id]
            if published else None})
    return {"company": company.name, "deadline": get_setting(db, "deadline"), "positions": positions}


@app.put("/api/company/positions/{pid}")
def company_rank(pid: int, body: Ranking, user: User = Depends(need("company")),
                 db: Session = Depends(get_db)) -> dict[str, bool]:
    ensure_open(db)
    pos = db.get(Position, pid)
    if pos is None or pos.company_id != user.ref:
        raise HTTPException(404, "Không có vị trí này trong doanh nghiệp của bạn.")
    applied = db.scalars(select(Preference.owner).where(Preference.kind == "student",
                                                        Preference.target == pid))
    service.save_prefs(db, "position", pid, body.targets, applied)
    db.commit()
    return {"ok": True}


# ---- Nhà trường ---------------------------------------------------------------------------------

admin = Depends(need("admin"))

@app.post("/api/admin/students/{username}/reset-password")
def reset_student_password(
    username: str,
    body: dict,
    db: Session = Depends(get_db),
    user: User = Depends(need("admin")),
) -> dict[str, str]:
    password = str(body.get("password", ""))

    if len(password) < 8:
        raise HTTPException(400, "Mật khẩu phải có ít nhất 8 ký tự.")

    student = db.scalar(
        select(User).where(
            User.username == username,
            User.role == "student"
        )
    )

    if student is None:
        raise HTTPException(404, "Không tìm thấy tài khoản sinh viên.")

    student.password = hash_password(password)

    db.query(Login).filter(
        Login.user_id == student.id
    ).delete(synchronize_session=False)

    db.commit()

    return {"message": "Đặt lại mật khẩu thành công."}
@app.get("/api/admin/overview", dependencies=[admin])
def overview(db: Session = Depends(get_db)) -> dict[str, Any]:
    chosen, ranked = service.load_prefs(db, "student"), service.load_prefs(db, "position")
    students = [{"id": s.id, "code": s.code, "name": s.name, "major": s.major, "gender": s.gender,
                 "choices": chosen.get(s.id, [])} for s in db.scalars(select(Student).order_by(Student.id))]
    positions = [{**p, "ranking": ranked.get(p["id"], [])} for p in position_list(db)]
    published = get_setting(db, "published")
    return {"students": students, "positions": positions, "deadline": get_setting(db, "deadline"),
            "published": published["mode"] if published else None, "run": get_setting(db, "run")}


@app.put("/api/admin/deadline", dependencies=[admin])
def change_deadline(body: Deadline, db: Session = Depends(get_db)) -> dict[str, str]:
    value = body.deadline.replace(tzinfo=None).isoformat(timespec="minutes")
    set_setting(db, "deadline", value)
    db.commit()
    return {"deadline": value}


@app.post("/api/admin/import/{kind}", dependencies=[admin])
async def upload(kind: str, file: UploadFile, db: Session = Depends(get_db)) -> dict[str, int]:
    raw = await file.read(5_000_001)
    if len(raw) > 5_000_000:
        raise HTTPException(413, "Tệp lớn hơn 5 MB.")
    return {"rows": service.import_csv(db, kind, raw)}


@app.post("/api/admin/run", dependencies=[admin])
def run(body: RunRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    result = service.run_all(service.load_problem(db), body.alpha)
    result["created"] = datetime.now().isoformat(timespec="seconds")
    set_setting(db, "run", result)
    db.commit()
    return result


@app.get("/api/admin/explain", dependencies=[admin])
def explain(mode: str, student: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    prob = service.load_problem(db)
    assigned = service.decode(prob, pick_mode(latest(db), mode)["assigned"])
    return service.explain_student(prob, assigned, prob.student_index(student), names=True)


@app.post("/api/admin/publish", dependencies=[admin])
def publish(body: ModeRequest, db: Session = Depends(get_db)) -> dict[str, str]:
    m = pick_mode(latest(db), body.mode)
    set_setting(db, "published", {"mode": m["id"], "name": m["name"], "assigned": m["assigned"]})
    db.commit()
    return {"published": m["id"]}


@app.post("/api/admin/reset-results", dependencies=[admin])
def reset_results(db: Session = Depends(get_db)) -> dict[str, str]:
    set_setting(db, "run", None)
    set_setting(db, "published", None)
    db.commit()
    return {"message": "Đã xóa kết quả cũ. Dữ liệu đăng ký và nguyện vọng được giữ nguyên."}
@app.get("/api/admin/export", dependencies=[admin])
def export(mode: str, db: Session = Depends(get_db)) -> Response:
    prob = service.load_problem(db)
    assigned = service.decode(prob, pick_mode(latest(db), mode)["assigned"])
    buf = io.StringIO()
    out = csv.writer(buf)
    out.writerow(["ma_sv", "ho_ten", "ma_vt", "doanh_nghiep", "ten_vi_tri", "nguyen_vong"])
    for s, p in enumerate(assigned):
        st = prob.students[s]
        if p < 0:
            out.writerow([st.code, st.name, "", "", "", ""])
        else:
            pos = prob.positions[p]
            out.writerow([st.code, st.name, pos.code, prob.companies[pos.company_id].name, pos.title,
                          int(prob.inst.student_rank[s, p]) + 1])
    return Response("\ufeff" + buf.getvalue(), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="ghep-cap-{mode}.csv"'})


@app.post("/api/admin/diversity", dependencies=[admin])
def diversity(body: DiversityRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    return service.run_diversity(service.load_problem(db), [r.model_dump() for r in body.rules],
                                 body.keep_size)


@app.post("/api/admin/dormitory", dependencies=[admin])
def dormitory(db: Session = Depends(get_db)) -> dict[str, Any]:
    return service.run_dormitory(db)


@app.post("/api/admin/roommates", dependencies=[admin])
def roommates(db: Session = Depends(get_db)) -> dict[str, Any]:
    ranking = service.load_prefs(db, "roommate")
    people = [s for s in db.scalars(select(Student).order_by(Student.id)) if ranking.get(s.id)]
    if len(people) < 2:
        raise service.DataError(["Chưa có đủ sinh viên xếp hạng bạn cùng phòng."])
    index = {s.id: i for i, s in enumerate(people)}
    prefs = [[index[t] for t in ranking[s.id] if t in index] for s in people]
    out = service.run_roommates([s.name for s in people], prefs)
    out["prefs"] = [{"name": s.name, "ranking": [people[t].name for t in prefs[i]]}
                    for i, s in enumerate(people)]
    return out


# ---- Thử nghiệm với dữ liệu tự nhập --------------------------------------------------------------

@app.post("/api/lab/gale-shapley", dependencies=[Depends(current_user)])
def lab(body: LabRequest) -> dict[str, Any]:
    inst = Instance(body.student_prefs, body.position_prefs, body.quota)
    res = student_optimal_python(inst, trace=True)
    return {"assigned": res.assigned, "proposals": res.proposals, "trace": res.trace}


@app.post("/api/lab/roommates", dependencies=[Depends(current_user)])
def lab_roommates(body: RoommateRequest) -> dict[str, Any]:
    if len(body.names) != len(body.prefs):
        raise service.DataError(["Số tên và số danh sách phải bằng nhau."])
    return service.run_roommates(body.names, body.prefs)


@app.get("/api/{path:path}")
def missing(path: str) -> None:
    raise HTTPException(404, f"Không có API /api/{path}.")


if (DIST / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"))


@app.get("/{path:path}", include_in_schema=False)
def page(path: str) -> FileResponse:
    if not (DIST / "index.html").is_file():
        raise HTTPException(503, "Chưa dựng giao diện: chạy `npm ci && npm run build` trong thư mục web.")
    return FileResponse(DIST / "index.html")
