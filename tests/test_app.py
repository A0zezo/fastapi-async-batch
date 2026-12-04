import concurrent.futures
from fastapi.testclient import TestClient
import app as m

def client():
    return TestClient(m.app)

def test_embed_shape_and_determinism():
    with client() as c:
        a = c.post("/embed", json={"text": "hello"}).json()
        b = c.post("/embed", json={"text": "hello"}).json()
        assert a["dim"] == 8 and a["embedding"] == b["embedding"]
        assert all(0 <= v <= 1 for v in a["embedding"])

def test_different_texts_differ():
    with client() as c:
        a = c.post("/embed", json={"text": "alpha"}).json()["embedding"]
        b = c.post("/embed", json={"text": "beta"}).json()["embedding"]
        assert a != b

def test_validation():
    with client() as c:
        assert c.post("/embed", json={"text": ""}).status_code == 422
        assert c.post("/embed", json={}).status_code == 422

def test_concurrent_all_resolve():
    with client() as c:
        with concurrent.futures.ThreadPoolExecutor(8) as ex:
            rs = list(ex.map(lambda i: c.post("/embed", json={"text": f"t{i}"}), range(16)))
        assert all(r.status_code == 200 for r in rs)
        vecs = [r.json()["embedding"] for r in rs]
        assert len({tuple(v) for v in vecs}) == 16

def test_health():
    with client() as c:
        assert c.get("/health").json()["ok"] is True
