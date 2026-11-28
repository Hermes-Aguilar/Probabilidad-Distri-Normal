# normal-ui

Interfaz de la **Distribución Normal** para probar tu servicio por separado.
Pide μ y σ, calcula P(X ≤ x₀), P(X ≥ x₀) y P(a ≤ X ≤ b), grafica f(x) y muestra F(x).

Solo usa la API del contrato (`/api/v1/info` y `/api/v1/evaluate`) con rutas relativas,
así que el día que se junten las interfaces basta con que el gateway le responda en esas rutas.

## Usar

Terminal 1, el servicio (carpeta `normal-service`, con el venv activo):

```bash
uvicorn main:app --port 8080
```

Terminal 2, la interfaz (esta carpeta):

```bash
python3 serve.py
```

Abre http://127.0.0.1:5500

`serve.py` solo sirve `index.html` y reenvía `/api/*` al servicio (evita problemas de CORS).
Si el servicio corre en otro puerto: `API_URL=http://127.0.0.1:8081 python3 serve.py`.

## Cómo calcula

- `P(X ≤ x₀)` = `point.cdf` de `/evaluate` con `x = x₀`.
- `P(X ≥ x₀)` = `1 − F(x₀)`.
- `P(a ≤ X ≤ b)` = `F(b) − F(a)` (dos llamadas con `x = a` y `x = b`).
- La curva viene de `series` (400 puntos en μ ± 4σ).
- Los valores del servicio van redondeados a 4 decimales, así que `≥` y `entre`
  pueden variar en 0.0001 respecto a una calculadora.
