import asyncio, time
from fastapi.testclient import TestClient
import app as m

with TestClient(m.app) as c:
    print("health:", c.get("/health").json())
    t0 = time.perf_counter()
    # sequential baseline: 10 individual requests
    seq = [c.post("/embed", json={"text": f"doc {i}"}).json()["embedding"] for i in range(10)]
    t_seq = time.perf_counter() - t0
    t0 = time.perf_counter()
    # concurrent: 10 requests in parallel threads against the live ASGI app
    import concurrent.futures
    with concurrent.futures.ThreadPoolExecutor(10) as ex:
        par = list(ex.map(lambda i: c.post("/embed", json={"text": f"doc {i}"}).json()["embedding"], range(10)))
    t_par = time.perf_counter() - t0
    print(f"10 requests sequential: {t_seq*1000:.0f} ms")
    print(f"10 requests concurrent (batched server-side): {t_par*1000:.0f} ms")
    print("deterministic:", c.post("/embed", json={"text": "doc 0"}).json()["embedding"] == seq[0])
    print("bad request ->", c.post("/embed", json={"text": ""}).status_code)
