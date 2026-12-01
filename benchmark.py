"""Shared performance measurement harness for the genome browser comparisons.

Every request is executed in its own freshly spawned child process so that
peak memory can be attributed to a single request.
"""

from __future__ import annotations

import multiprocessing as mp
import os
import shutil
import traceback
from pathlib import Path
from time import perf_counter
from typing import Callable

import psutil

REQUESTS = ["human1", "mouse1", "human2", "mouse2", "human3", "mouse3", "human4", "mouse4", "human5", "mouse5"]
ITERATIONS = 10
SAMPLE_INTERVAL = 0.05  # seconds between RAM samples
CSV_HEADER = "request,iteration,time_taken,storage_diff,peak_ram\n"


def folder_size(path: Path) -> int:
    """Total size in bytes of all regular files below ``path`` (symlinks are not followed)."""
    total = 0
    for dirpath, _, filenames in os.walk(path):
        for name in filenames:
            fp = os.path.join(dirpath, name)
            if not os.path.islink(fp):
                total += os.path.getsize(fp)
    return total


def clear_folder(path: Path) -> None:
    """Delete the contents of ``path`` but keep the folder itself."""
    path.mkdir(parents=True, exist_ok=True)
    for entry in path.iterdir():
        if entry.is_dir() and not entry.is_symlink():
            shutil.rmtree(entry)
        else:
            entry.unlink()


def _tree_rss(proc: psutil.Process) -> int:
    """Summed RSS of ``proc`` and all its descendants; processes that vanish mid-scan are skipped."""
    try:
        procs = [proc] + proc.children(recursive=True)
    except psutil.NoSuchProcess:
        return 0
    total = 0
    for p in procs:
        try:
            total += p.memory_info().rss
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return total


def _child(run_request: Callable[[str], None], request: str, conn) -> None:
    try:
        start = perf_counter()
        run_request(request)
        conn.send(("ok", perf_counter() - start))
    except BaseException:
        conn.send(("error", traceback.format_exc()))
    finally:
        conn.close()


def measure(run_request: Callable[[str], None], request: str, output_dir: Path) -> tuple[float, int, int]:
    """Run a single request in a child process and return ``(time_taken, storage_diff, peak_ram)``."""
    ctx = mp.get_context("spawn")
    start_size = folder_size(output_dir)

    parent_conn, child_conn = ctx.Pipe(duplex=False)
    process = ctx.Process(target=_child, args=(run_request, request, child_conn))
    process.start()
    child_conn.close()

    ps_proc = psutil.Process(process.pid)
    peak_ram = 0
    while process.is_alive():
        peak_ram = max(peak_ram, _tree_rss(ps_proc))
        process.join(SAMPLE_INTERVAL)

    if not parent_conn.poll():
        raise RuntimeError(f"Request {request} died without reporting a result (exit code {process.exitcode})")
    status, payload = parent_conn.recv()
    parent_conn.close()
    if status == "error":
        raise RuntimeError(f"Request {request} failed:\n{payload}")

    storage_diff = folder_size(output_dir) - start_size
    return payload, storage_diff, peak_ram


def run_benchmark(
    run_request: Callable[[str], None],
    output_dir: Path | str,
    results_path: Path | str,
    requests: list[str] = REQUESTS,
    iterations: int = ITERATIONS,
    prepare_request: Callable[[str], None] | None = None,
) -> None:
    """Run all requests ``iterations`` times, emptying ``output_dir`` before each iteration.

    ``run_request(request)`` is executed (and measured) in a child process, so it must be a
    module-level function. ``prepare_request(request)``, if given, runs unmeasured in the parent
    right before each request. Results are appended to ``results_path`` after every request.
    """
    output_dir = Path(output_dir)
    results_path = Path(results_path)
    results_path.write_text(CSV_HEADER)

    for i in range(1, iterations + 1):
        clear_folder(output_dir)
        for request in requests:
            print(f"Request: {request}, Iteration: {i}")
            if prepare_request is not None:
                prepare_request(request)
            time_taken, storage_diff, peak_ram = measure(run_request, request, output_dir)
            print(
                f"Request: {request} completed in {time_taken:.2f} s, "
                f"storage {storage_diff / 1024**2:.1f} MiB, peak RAM {peak_ram / 1024**2:.1f} MiB"
            )
            with results_path.open("a") as f:
                f.write(f"{request},{i},{time_taken:.3f},{storage_diff},{peak_ram}\n")
