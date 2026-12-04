# fastapi-async-batch

Server-side request batching for expensive model calls: concurrent client requests are collected over a short window (50 ms, max 8 items), processed as one batch, and each request's future resolves with its own result. A semaphore caps concurrent batches. The "embedding" here is a deterministic hash function standing in for a real model.

## Real output (python demo.py, TestClient against the live ASGI app)

```
health: {'ok': True, 'pending': 0}
10 requests sequential: 717 ms
10 requests concurrent (batched server-side): 74 ms
deterministic: True
bad request -> 422
```

## What the output shows

- The same 10 requests take 717 ms one at a time and 74 ms when 10 threads hit the endpoint at once: the batch window plus one shared 20 ms "model" call instead of ten.
- Embeddings are deterministic per text, so clients can safely retry.
- Empty text is rejected with 422 before it ever enters a batch.

## Honest limits

- In-process only: no persistence, no multi-worker coordination (uvicorn with multiple workers would need a shared queue such as Redis).
- fake_embed is instant; the 20 ms sleep simulates per-batch model latency. Real gains depend on the model actually supporting batches.
- Per-request timeout is 5 s; a client past that gets a 500 from wait_for, not a graceful 504.

## Run

```
pip install -r requirements.txt
python demo.py
python -m pytest -q   # 5 tests
uvicorn app:app       # serve for real
```
