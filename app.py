"""Async batch endpoint: clients submit items, the server groups them into batches and processes concurrently."""
from __future__ import annotations
import asyncio, hashlib, time, uuid
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="async-batch")

BATCH_WINDOW = 0.05     # seconds to collect a batch
BATCH_MAX = 8           # max items per batch
SEM = asyncio.Semaphore(4)  # concurrent batch limit

class Item(BaseModel):
    text: str = Field(min_length=1, max_length=10_000)

def fake_embed(text: str) -> list[float]:
    """Deterministic 8-d 'embedding' from hashes; stands in for a model call."""
    h = hashlib.sha256(text.encode()).digest()
    return [b / 255 for b in h[:8]]

async def process_batch(batch: list[tuple[str, "asyncio.Future", str]]):
    async with SEM:
        await asyncio.sleep(0.02)          # pretend model latency, paid once per batch
        for _, fut, text in batch:
            if not fut.done():
                fut.set_result(fake_embed(text))

_pending: list[tuple[str, asyncio.Future, str]] = []
_flush_task: asyncio.Task | None = None

async def _flush_loop():
    global _pending
    await asyncio.sleep(BATCH_WINDOW)
    batch, _pending = _pending, []
    await process_batch(batch)

@app.post("/embed")
async def embed(item: Item):
    global _flush_task, _pending
    fut: asyncio.Future = asyncio.get_event_loop().create_future()
    _pending.append((uuid.uuid4().hex[:8], fut, item.text))
    if len(_pending) >= BATCH_MAX:
        batch, _pending = _pending[:BATCH_MAX], _pending[BATCH_MAX:]
        asyncio.create_task(process_batch(batch))
    if _flush_task is None or _flush_task.done():
        _flush_task = asyncio.create_task(_flush_loop())
    vec = await asyncio.wait_for(fut, timeout=5)
    return {"embedding": vec, "dim": len(vec)}

@app.get("/health")
def health():
    return {"ok": True, "pending": len(_pending)}
