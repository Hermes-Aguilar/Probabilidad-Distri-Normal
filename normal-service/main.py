import logging
import math
import os
import time

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"), format="%(message)s")
log = logging.getLogger("normal")

app = FastAPI(title="Distribución Normal", version="1.0.0")


# ---------- errores ----------
class ApiError(Exception):
    def __init__(self, code, message, field=None, status=400):
        self.code, self.message, self.field, self.status = code, message, field, status


def err_body(code, message, field=None):
    e = {"code": code, "message": message}
    if field:
        e["field"] = field
    return {"error": e}


@app.exception_handler(ApiError)
async def api_error_handler(request, exc):
    return JSONResponse(err_body(exc.code, exc.message, exc.field), status_code=exc.status)


@app.exception_handler(Exception)
async def internal_handler(request, exc):
    return JSONResponse(err_body("INTERNAL_ERROR", "Error interno del servidor"), status_code=500)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    t0 = time.perf_counter()
    response = await call_next(request)
    ms = (time.perf_counter() - t0) * 1000
    log.info(f"{request.method} {request.url.path} {response.status_code} {ms:.1f}ms")
    return response


# ---------- matemáticas ----------
def pdf(x, mu, sigma):
    return math.exp(-((x - mu) ** 2) / (2 * sigma ** 2)) / (sigma * math.sqrt(2 * math.pi))


def cdf(x, mu, sigma):
    return 0.5 * (1 + math.erf((x - mu) / (sigma * math.sqrt(2))))


def percentile(p, mu, sigma):
    """x tal que F(x) = p, por bisección sobre cdf (sin erf inverso ni scipy)."""
    lo, hi = mu - 50 * sigma, mu + 50 * sigma
    for _ in range(80):
        mid = (lo + hi) / 2
        if cdf(mid, mu, sigma) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def r4(v):
    return round(v, 4)


# ---------- validación ----------
def get_number(d, key, prefix=""):
    field = f"{prefix}.{key}" if prefix else key
    if key not in d or d[key] is None:
        raise ApiError("MISSING_PARAMETER", f"Falta el parámetro {key}", field)
    v = d[key]
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise ApiError("INVALID_PARAMETER", f"{key} debe ser un número", field)
    return float(v)


# ---------- endpoints ----------
@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/v1/info")
def info():
    return {
        "id": "normal",
        "name": "Distribución Normal",
        "type": "continuous",
        "version": "1.0.0",
        "team": "Equipo 2",
        "parameters": [
            {"key": "mu", "label": "μ (media)", "type": "number", "default": 0},
            {"key": "sigma", "label": "σ (desviación estándar)", "type": "number",
             "min": 0, "exclusiveMin": True, "default": 1},
        ],
        "support": {"min": None, "max": None},
        "formulas": {
            "pdf": "f(x) = e^(-(x-μ)²/(2σ²)) / (σ√(2π))",
            "cdf": "F(x) = ½ [1 + erf((x − μ) / (σ√2))]",
            "mean": "μ",
            "variance": "σ²",
            "percentile": "x_p tal que F(x_p) = p",
        },
    }


@app.post("/api/v1/evaluate")
async def evaluate(request: Request):
    try:
        body = await request.json()
    except Exception:
        raise ApiError("INVALID_PARAMETER", "El cuerpo debe ser un JSON válido")
    if not isinstance(body, dict):
        raise ApiError("INVALID_PARAMETER", "El cuerpo debe ser un objeto JSON")
    if not isinstance(body.get("parameters"), dict):
        raise ApiError("MISSING_PARAMETER", "Falta el objeto parameters", "parameters")

    p = body["parameters"]
    mu = get_number(p, "mu", "parameters")
    sigma = get_number(p, "sigma", "parameters")
    if sigma <= 0:
        raise ApiError("OUT_OF_RANGE", "sigma debe ser mayor que 0", "parameters.sigma")

    out = {
        "distribution": "normal",
        "type": "continuous",
        "parameters": {"mu": mu, "sigma": sigma},
        "stats": {"mean": r4(mu), "variance": r4(sigma ** 2), "stdDev": r4(sigma)},
    }

    if body.get("x") is not None:
        x = get_number(body, "x")
        out["point"] = {"x": r4(x), "pdf": r4(pdf(x, mu, sigma)), "cdf": r4(cdf(x, mu, sigma))}

    if body.get("p") is not None:
        p = get_number(body, "p")
        if not (0 < p < 1):
            raise ApiError("OUT_OF_RANGE", "p debe estar entre 0 y 1 (sin incluir)", "p")
        out["percentile"] = {"p": r4(p), "x": r4(percentile(p, mu, sigma))}

    rng = body.get("range")
    if rng is not None and not isinstance(rng, dict):
        raise ApiError("INVALID_PARAMETER", "range debe ser un objeto", "range")
    rng = rng or {}
    lo = get_number(rng, "from", "range") if "from" in rng else mu - 4 * sigma
    hi = get_number(rng, "to", "range") if "to" in rng else mu + 4 * sigma
    n = int(get_number(rng, "points", "range")) if "points" in rng else 200
    if n < 2 or n > 1000:
        raise ApiError("OUT_OF_RANGE", "points debe estar entre 2 y 1000", "range.points")
    if lo >= hi:
        raise ApiError("INVALID_PARAMETER", "range.from debe ser menor que range.to", "range.from")

    step = (hi - lo) / (n - 1)
    xs = [lo + i * step for i in range(n)]
    out["series"] = [
        {"x": r4(xi), "pdf": r4(pdf(xi, mu, sigma)), "cdf": r4(cdf(xi, mu, sigma))}
        for xi in xs
    ]
    return out
