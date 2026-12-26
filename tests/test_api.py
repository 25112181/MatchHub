"""Kiểm thử lớp dịch vụ: phân quyền, hạn chót, dữ liệu sai và luồng chính (F1–F6, R6)."""

import os
import tempfile

import pytest

os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"

from fastapi.testclient import TestClient  # noqa: E402

from server.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def auth(client):
    def get(name):
        password = (
            os.environ.get("MATCHHUB_ADMIN_PASSWORD", "")
            if name == "admin"
            else "matchhub"
        )
        r = client.post(
            "/api/login",
            json={"username": name, "password": password}
        )
        assert r.status_code == 200
        return {"Authorization": f"Bearer {r.json()['token']}"}

    return {k: get(k) for k in ("admin", "sv001", "dn1")}


def test_login_and_roles(client, auth):
    assert client.post("/api/login", json={"username": "admin", "password": "x"}).status_code == 401
    assert client.get("/api/student").status_code == 401
    assert client.get("/api/admin/overview", headers=auth["sv001"]).status_code == 403
    assert client.get("/api/student", headers=auth["dn1"]).status_code == 403
    assert client.get("/api/nothing").status_code == 404


def test_run_compare_explain_publish(client, auth):
    h = auth["admin"]
    run = client.post("/api/admin/run", json={"alpha": 0.5}, headers=h).json()
    m = {x["id"]: x["metrics"] for x in run["modes"]}
    assert m["stable"]["blocking"] == m["stable_company"]["blocking"] == m["fair"]["blocking"] == 0
    assert m["cardinality"]["matched"] == max(x["matched"] for x in m.values())
    assert m["utility"]["utility"] == max(x["utility"] for x in m.values())
    assert m["stable"]["matched"] == m["stable_company"]["matched"] == m["fair"]["matched"]
    assert client.post("/api/admin/publish", json={"mode": "?"}, headers=h).status_code == 404
    client.post("/api/admin/publish", json={"mode": "stable"}, headers=h)
    seen = client.get("/api/student", headers=auth["sv001"]).json()["published"]
    assert seen["mode"] and all("holders" not in w for w in seen["missed"])
    why = client.get("/api/admin/explain", params={"mode": "stable", "student": 1}, headers=h).json()
    assert all(w["reason"] in ("full", "not_ranked") for w in why["missed"])
    text = client.get("/api/admin/export", params={"mode": "stable"}, headers=h).text
    assert text.count("\n") == 25


def test_student_form(client, auth):
    h = auth["sv001"]
    home = client.get("/api/student", headers=h).json()
    ids = [p["id"] for p in home["positions"]][:3]
    assert client.put("/api/student", json={"positions": ids}, headers=h).status_code == 200
    assert client.get("/api/student", headers=h).json()["choices"] == ids
    for bad in ([ids[0], ids[0]], [9999]):
        r = client.put("/api/student", json={"positions": bad}, headers=h)
        assert r.status_code == 422 and r.json()["detail"]
    assert client.get("/api/student", headers=h).json()["choices"] == ids


def test_company_ranks_only_applicants(client, auth):
    h = auth["dn1"]
    pos = client.get("/api/company", headers=h).json()["positions"][0]
    ids = [a["id"] for a in pos["applicants"]]
    url = f"/api/company/positions/{pos['id']}"
    assert client.put(url, json={"targets": ids[::-1]}, headers=h).status_code == 200
    assert client.put(url, json={"targets": [9999]}, headers=h).status_code == 422
    assert client.put("/api/company/positions/9999", json={"targets": []}, headers=h).status_code == 404


def test_deadline(client, auth):
    set_to = lambda v: client.put("/api/admin/deadline", json={"deadline": v}, headers=auth["admin"])
    set_to("2020-01-01T00:00")
    r = client.put("/api/student", json={"positions": []}, headers=auth["sv001"])
    assert r.status_code == 403 and "quá hạn" in r.json()["detail"]
    set_to("2099-01-01T00:00")
    assert client.put("/api/student", json={"friends": []}, headers=auth["sv001"]).status_code == 200


@pytest.mark.parametrize("kind, body, text", [
    ("students", b"\xff\xfe\x00", "UTF-8"),
    ("students", "a,b\n1,2\n".encode(), "tiêu đề"),
    ("students", "ma_sv,ho_ten,nganh,gioi_tinh\nX1,A,B\n".encode(), "Dòng 2"),
    ("students", "ma_sv,ho_ten,nganh,gioi_tinh\nX1,A,B,?\nX1,A,B,Nam\n".encode(), "giới tính"),
    ("positions", "ma_vt,doanh_nghiep,ten_vi_tri,chi_tieu\nV1,C,T,-3\n".encode(), "chỉ tiêu"),
    ("student_prefs", "ma_sv,thu_tu,ma_vt\nKHONG,1,VT01\n".encode(), "chưa có"),
    ("student_prefs", "ma_sv,thu_tu,ma_vt\nSV001,1,VT01\nSV001,1,VT02\nSV001,2,VT01\n".encode(), "cùng thứ tự"),
    ("khac", b"", "không hợp lệ"),
])
def test_bad_csv_changes_nothing(client, auth, kind, body, text):
    before = client.get("/api/admin/overview", headers=auth["admin"]).json()
    r = client.post(f"/api/admin/import/{kind}", files={"file": ("x.csv", body)}, headers=auth["admin"])
    assert r.status_code == 422 and text in " ".join(r.json()["detail"])
    assert client.get("/api/admin/overview", headers=auth["admin"]).json() == before


def test_good_csv(client, auth):
    h = auth["admin"]
    files = {
        "students": "ma_sv,ho_ten,nganh,gioi_tinh\nT01,Người Thử,Toán,Nam\n",
        "positions": "ma_vt,doanh_nghiep,ten_vi_tri,chi_tieu\nT-VT,Công ty Thử,Việc thử,1\n",
        "student_prefs": "ma_sv,thu_tu,ma_vt\nT01,1,T-VT\n",
        "position_prefs": "ma_vt,thu_tu,ma_sv\nT-VT,1,T01\n",
    }
    for kind, body in files.items():
        r = client.post(f"/api/admin/import/{kind}", files={"file": ("x.csv", body.encode())}, headers=h)
        assert r.json() == {"rows": 1}
    run = client.post("/api/admin/run", json={}, headers=h).json()
    s = [x for x in client.get("/api/admin/overview", headers=h).json()["students"] if x["code"] == "T01"][0]
    assert all(str(s["id"]) in m["assigned"] for m in run["modes"])


def test_dormitory_roommates_diversity(client, auth):
    h = auth["admin"]
    d = client.post("/api/admin/dormitory", headers=h).json()
    assert d["satisfied"] <= d["upper"] <= d["total"]
    r = client.post("/api/admin/roommates", headers=h).json()
    assert not r["stable"] and r["odd"] and r["count"] == len(r["blocking"]) >= 1
    ov = client.get("/api/admin/overview", headers=h).json()
    rule = {"company": ov["positions"][0]["company_id"], "major": ov["students"][0]["major"], "ratio": 0.5}
    v = client.post("/api/admin/diversity", json={"rules": [rule]}, headers=h).json()
    assert v["status"] == "optimal" and v["upper"] == len(v["blocking"])
    rule["major"] = "Không có"
    assert client.post("/api/admin/diversity", json={"rules": [rule]}, headers=h).status_code == 422


def test_lab(client, auth):
    h = auth["sv001"]
    ok = {"student_prefs": [[0, 1], [0, 1]], "position_prefs": [[1, 0], [0, 1]]}
    r = client.post("/api/lab/gale-shapley", json=ok, headers=h).json()
    assert r["assigned"] == [1, 0] and len(r["trace"]) == r["proposals"] == 3
    bad = {"student_prefs": [[7]], "position_prefs": [[0]]}
    assert client.post("/api/lab/gale-shapley", json=bad, headers=h).status_code == 422
    r = client.post("/api/lab/roommates", json={"names": ["A", "B"], "prefs": [[1], [0]]}, headers=h)
    assert r.json()["stable"]
    assert client.post("/api/lab/roommates", json={"names": ["A"], "prefs": []}, headers=h).status_code == 422
