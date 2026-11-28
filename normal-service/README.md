# normal-service

Microservicio de la **Distribución Normal** (Equipo 2) para la Calculadora de Distribuciones.
Python + FastAPI. Sigue el contrato común v1 (REST/JSON).

## Endpoints

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/health` | `{"status":"ok"}` |
| GET | `/api/v1/info` | Metadatos, parámetros (`mu`, `sigma`) y fórmulas |
| POST | `/api/v1/evaluate` | PDF y CDF en un punto `x`, percentil para una probabilidad `p`, y/o serie `range` |
| GET | `/docs` | Swagger UI |

Ejemplo:

```bash
curl -X POST http://localhost:8080/api/v1/evaluate \
  -H "Content-Type: application/json" \
  -d '{"parameters":{"mu":0,"sigma":1},"x":1}'
```

## Correr en local

```bash
pip install -r requirements.txt
uvicorn main:app --port 8080 --reload
```

## Correr con Docker

```bash
docker build -t normal-service .
docker run -p 8080:8080 normal-service
```

## Variables de entorno

- `PORT` (default `8080`)
- `LOG_LEVEL` (default `INFO`)

## Pruebas

```bash
pip install -r requirements-dev.txt
pytest -v
```

Compara 5 valores contra `scipy.stats.norm` con tolerancia 0.0001 y prueba los
parámetros inválidos. SciPy solo se usa en pruebas, no en el servicio.

## Notas de cálculo

- CDF con `math.erf`: `F(x) = ½ [1 + erf((x − μ) / (σ√2))]`.
- Percentil (`p` → `x`): bisección de 80 pasos sobre la CDF en μ ± 50σ (no usa `erfinv` ni scipy).
- Resultados redondeados a 4 decimales.
- Máximo 1000 puntos por `range`. Si no se manda `range`, se usa μ ± 4σ con 200 puntos.
- `sigma <= 0` responde `OUT_OF_RANGE`; `p` fuera de `(0, 1)` también responde `OUT_OF_RANGE`; texto o falta de parámetro responde `INVALID_PARAMETER` / `MISSING_PARAMETER`.
