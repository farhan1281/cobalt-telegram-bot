import asyncio
import os
import shutil
from dataclasses import dataclass
from typing import Callable, Awaitable
from config import Config

@dataclass
class Job:
    job_id: str
    user_id: int
    priority: int  # 0 = VIP, 1 = Free
    coro_factory: Callable[[], Awaitable]
    cancelled: bool = False

class QueueManager:
    def __init__(self):
        self._queue: asyncio.PriorityQueue = asyncio.PriorityQueue()
        self._jobs: dict[str, Job] = {}
        self._counter = 0
        self._worker_task: asyncio.Task | None = None

    def start(self):
        if self._worker_task is None:
            self._worker_task = asyncio.create_task(self._worker_loop())

    async def enqueue(self, job: Job) -> int:
        self._counter += 1
        self._jobs[job.job_id] = job
        await self._queue.put((job.priority, self._counter, job))
        return self._queue.qsize()

    def cancel(self, job_id: str) -> bool:
        job = self._jobs.get(job_id)
        if job:
            job.cancelled = True
            return True
        return False

    async def _worker_loop(self):
        sem = asyncio.Semaphore(Config.MAX_CONCURRENT_JOBS)
        while True:
            _, _, job = await self._queue.get()
            if job.cancelled:
                self._jobs.pop(job.job_id, None)
                self._queue.task_done()
                continue
            async with sem:
                try:
                    if not job.cancelled:
                        await job.coro_factory()
                finally:
                    self._jobs.pop(job.job_id, None)
                    self._queue.task_done()

def cleanup_temp_dir(path: str):
    if path and os.path.exists(path):
        shutil.rmtree(path, ignore_errors=True)
