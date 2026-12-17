"""Smoke test del servicio desplegado.

Uso: python scripts/smoke.py <url> [--token TOKEN] [--out reporte.json]
Con token comprueba /health, una predicción válida, una inválida (422) y que la versión del modelo sea la del
manifiesto. Además prueba sin token: si el servicio es privado, debe responder 401 o 403.
"""

import argparse
import json
import sys
import time
from pathlib import Path

import httpx


def check(name, ok, detail):
    print(f"[{'OK' if ok else 'FALLA'}] {name}: {detail}")
    return {"prueba": name, "ok": bool(ok), "detalle": detail}


def run(url, token=None, expect_private=True):
    manifest = json.loads(Path("release/manifest.json").read_text())
    sample = json.loads(Path("release/input_example.json").read_text())[0]
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    results = []
    with httpx.Client(base_url=url.rstrip("/"), timeout=60) as c:
        r = c.get("/health")
        if expect_private:
            results.append(check("sin credenciales se rechaza", r.status_code in (401, 403), f"HTTP {r.status_code}"))
        else:
            results.append(check("servicio público responde", r.status_code == 200, f"HTTP {r.status_code}"))

        t0 = time.perf_counter()
        r = c.get("/health", headers=headers)
        h = r.json() if r.status_code == 200 else {}
        results.append(check("health", r.status_code == 200 and h.get("status") == "ok",
                             f"HTTP {r.status_code} en {(time.perf_counter() - t0) * 1000:.0f} ms"))
        results.append(check("versión del modelo", h.get("model_version") == manifest["model_version"]
                             and h.get("model_sha256") == manifest["model_sha256"],
                             f"{h.get('model_name')} v{h.get('model_version')} sha {str(h.get('model_sha256'))[:12]}"))

        r = c.post("/predict", json=sample, headers=headers)
        p = r.json() if r.status_code == 200 else {}
        results.append(check("predicción válida", r.status_code == 200 and 0 <= p.get("probability", -1) <= 1
                             and p.get("model_version") == manifest["model_version"],
                             f"HTTP {r.status_code} {p.get('rain_tomorrow')} p={p.get('probability')}"))

        r = c.post("/predict", json={**sample, "Humidity3pm": 140, "Location": "Quito"}, headers=headers)
        fields = [e["loc"][-1] for e in r.json().get("detail", [])] if r.status_code == 422 else []
        results.append(check("entrada inválida rechazada", r.status_code == 422, f"HTTP {r.status_code} campos {fields}"))
    return {"url": url, "model_version": manifest["model_version"], "ok": all(x["ok"] for x in results), "pruebas": results}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--token")
    ap.add_argument("--public", action="store_true", help="el servicio no exige autenticación (Docker local)")
    ap.add_argument("--out")
    a = ap.parse_args()
    report = run(a.url, a.token, expect_private=not a.public)
    if a.out:
        Path(a.out).write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    sys.exit(0 if report["ok"] else 1)
