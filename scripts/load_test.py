"""Carga controlada contra /predict: latencia, errores y rendimiento con distinta concurrencia.

Uso: python scripts/load_test.py <url> [--token TOKEN] [--requests 12] [--workers 1 4] [--out reports/carga.csv]
No es una prueba de capacidad ni un SLA: son pocas solicitudes para ver cómo cambia la latencia al subir la
concurrencia sin generar costo.
"""

import argparse
import json
import statistics
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
import pandas as pd


def one(client, payload, headers):
    t0 = time.perf_counter()
    try:
        r = client.post("/predict", json=payload, headers=headers)
        return (time.perf_counter() - t0) * 1000, r.status_code
    except httpx.HTTPError:
        return (time.perf_counter() - t0) * 1000, 0


def scenario(url, workers, n, headers, samples):
    with httpx.Client(base_url=url.rstrip("/"), timeout=60,
                      limits=httpx.Limits(max_connections=workers)) as c:
        one(c, samples[0], headers)  # calienta la conexión y la instancia
        t0 = time.perf_counter()
        with ThreadPoolExecutor(workers) as pool:
            res = list(pool.map(lambda i: one(c, samples[i % len(samples)], headers), range(n)))
        wall = time.perf_counter() - t0
    lat = sorted(ms for ms, _ in res)
    errors = sum(code != 200 for _, code in res)
    return {
        "workers": workers, "solicitudes": n, "errores": errors, "tasa_error": errors / n,
        "req_s": n / wall, "lat_media_ms": statistics.mean(lat), "lat_p50_ms": lat[n // 2],
        "lat_p95_ms": lat[min(n - 1, int(n * 0.95))], "lat_max_ms": lat[-1],
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--token")
    ap.add_argument("--requests", type=int, default=12)
    ap.add_argument("--workers", type=int, nargs="+", default=[1, 4])
    ap.add_argument("--out")
    a = ap.parse_args()
    headers = {"Authorization": f"Bearer {a.token}"} if a.token else {}
    samples = json.loads(Path("release/input_example.json").read_text())
    table = pd.DataFrame([scenario(a.url, w, a.requests, headers, samples) for w in a.workers]).round(2)
    print(table.to_string(index=False))
    if a.out:
        table.to_csv(a.out, index=False)
