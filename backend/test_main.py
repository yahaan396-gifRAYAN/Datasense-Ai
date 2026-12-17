import io, os, tempfile
os.environ["DATA_DIR"] = tempfile.mkdtemp()
from fastapi.testclient import TestClient
from main import app
c = TestClient(app)
CSV = "Date,Category,Revenue\n2026-09-01,Electronics,100\n2026-09-01,Electronics,100\n2026-10-02,Furniture,\n2026-11-03,Electronics,300\n2026-12-04,Apparel,500\n"
def up(data, name="a.csv"): return c.post("/upload", files={"file": (name, data, "text/csv")})
def test_flow():
    r = up(CSV); assert r.status_code == 200; fid = r.json()["file_id"]
    assert len(c.get(f"/preview/{fid}").json()["rows"]) == 5
    rep = c.post(f"/clean/{fid}").json(); assert rep == {"duplicates": 1, "missing": 1}
    a = c.get(f"/analyze/{fid}").json(); assert a["kpis"]["rows"] == 4 and a["insights"] and a["charts"]["bar"]
    assert c.get(f"/analyze/{fid}", params={"category": "Electronics", "start": "2026-10-01"}).json()["kpis"]["rows"] == 1
    assert c.get(f"/download-pdf/{fid}").content[:4] == b"%PDF"
    assert c.get(f"/download-excel/{fid}").content[:2] == b"PK"
def test_errors():
    assert up(b"").status_code == 400
    assert up(b"x", "a.txt").status_code == 400
    assert up("a,b\n".encode()).status_code in (400,)
    assert c.get("/preview/../../etc").status_code in (404, 405)
    assert c.get("/preview/" + "0" * 32).status_code == 404
    assert up("Name,Amt\nCaf\xe9,5\nB,7\n".encode("latin-1")).status_code == 200
