from __future__ import annotations

import queue
import threading
from dataclasses import dataclass, field
from typing import Any, Literal

from app.services.market_data import MarketDataService
from app.services.price_cache import PriceCache


@dataclass
class WorkerTask:
    task_id: str
    task_type: Literal["fetch_batch", "fetch_single", "validate_ticker"]
    args: dict = field(default_factory=dict)


@dataclass
class WorkerResult:
    task_id: str
    task_type: str
    success: bool
    data: Any = None
    error: Exception | None = None


_SENTINEL = None  # poison pill to stop the worker loop


class DataWorker:
    """
    Owns a single daemon thread. UI submits tasks; results are polled
    from the main thread via Tk.after() every 200ms.
    """

    def __init__(self, market_data: MarketDataService, price_cache: PriceCache) -> None:
        self._market_data = market_data
        self._cache = price_cache
        self._task_queue: queue.Queue[WorkerTask | None] = queue.Queue()
        self._result_queue: queue.Queue[WorkerResult] = queue.Queue()
        self._thread = threading.Thread(target=self._worker_loop, daemon=True, name="DataWorker")
        self._thread.start()

    def submit(self, task: WorkerTask) -> None:
        """Non-blocking. Enqueue a task for background execution."""
        self._task_queue.put(task)

    def poll_results(self) -> list[WorkerResult]:
        """Drain all available results without blocking. Safe to call from UI thread."""
        results = []
        while True:
            try:
                results.append(self._result_queue.get_nowait())
            except queue.Empty:
                break
        return results

    def shutdown(self) -> None:
        """Signal the worker thread to stop."""
        self._task_queue.put(_SENTINEL)

    def _worker_loop(self) -> None:
        while True:
            task = self._task_queue.get()
            if task is _SENTINEL:
                break
            try:
                result = self._dispatch(task)
            except Exception as exc:
                result = WorkerResult(
                    task_id=task.task_id,
                    task_type=task.task_type,
                    success=False,
                    error=exc,
                )
            self._result_queue.put(result)

    def _dispatch(self, task: WorkerTask) -> WorkerResult:
        if task.task_type == "fetch_batch":
            symbols: list[str] = task.args.get("symbols", [])
            raw = self._market_data.fetch_batch(symbols)
            # Store successful entries in cache
            for sym, entry_or_exc in raw.items():
                if not isinstance(entry_or_exc, Exception):
                    self._cache.put(entry_or_exc)
            return WorkerResult(
                task_id=task.task_id,
                task_type=task.task_type,
                success=True,
                data=raw,
            )

        if task.task_type == "fetch_single":
            symbol: str = task.args["symbol"]
            entry = self._market_data.fetch_price_data(symbol)
            self._cache.put(entry)
            return WorkerResult(
                task_id=task.task_id,
                task_type=task.task_type,
                success=True,
                data=entry,
            )

        if task.task_type == "validate_ticker":
            symbol = task.args["symbol"]
            valid = self._market_data.validate_ticker(symbol)
            return WorkerResult(
                task_id=task.task_id,
                task_type=task.task_type,
                success=True,
                data={"symbol": symbol, "valid": valid},
            )

        raise ValueError(f"Unknown task type: {task.task_type!r}")
