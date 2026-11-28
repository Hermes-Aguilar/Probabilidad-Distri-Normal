import pytest
from fastapi.testclient import TestClient
from scipy.stats import norm

from main import app

client = TestClient(app)

URL = "/api/v1/evaluate"
CASOS = [(0, 1, 1), (0, 1, -1.96), (5, 2, 7), (-3, 0.5, -3.2), (100, 15, 130)]


def test_health():
    r = client.get("/health")
    assert r.status_code == 200 and r.json() == {"status": "ok"}


def test_info():
    r = client.get("/api/v1/info")
    assert r.status_code == 200
    d = r.json()
    assert d["id"] == "normal" and d["type"] == "continuous"
    assert [p["key"] for p in d["parameters"]] == ["mu", "sigma"]
    assert "pdf" in d["formulas"] and "cdf" in d["formulas"]


@pytest.mark.parametrize("mu,sigma,x", CASOS)
def test_valores_contra_scipy(mu, sigma, x):
    r = client.post(URL, json={"parameters": {"mu": mu, "sigma": sigma}, "x": x})
    assert r.status_code == 200
    p = r.json()["point"]
    assert abs(p["pdf"] - norm.pdf(x, mu, sigma)) <= 0.0001
    assert abs(p["cdf"] - norm.cdf(x, mu, sigma)) <= 0.0001


@pytest.mark.parametrize("mu,sigma,p", [(0, 1, 0.5), (0, 1, 0.975), (0, 1, 0.025), (5, 2, 0.9), (100, 15, 0.1)])
def test_percentil_contra_scipy(mu, sigma, p):
    r = client.post(URL, json={"parameters": {"mu": mu, "sigma": sigma}, "p": p})
    assert r.status_code == 200
    perc = r.json()["percentile"]
    assert perc["p"] == p
    assert abs(perc["x"] - norm.ppf(p, mu, sigma)) <= 0.0001


@pytest.mark.parametrize("p", [0, 1, -0.1, 1.1])
def test_percentil_fuera_de_rango(p):
    r = client.post(URL, json={"parameters": {"mu": 0, "sigma": 1}, "p": p})
    assert r.status_code == 400
    e = r.json()["error"]
    assert e["code"] == "OUT_OF_RANGE" and e["field"] == "p"


def test_stats():
    r = client.post(URL, json={"parameters": {"mu": 5, "sigma": 2}})
    assert r.json()["stats"] == {"mean": 5, "variance": 4, "stdDev": 2}


def test_series_por_defecto():
    r = client.post(URL, json={"parameters": {"mu": 0, "sigma": 1}})
    s = r.json()["series"]
    assert len(s) == 200
    assert s[0]["x"] == -4 and s[-1]["x"] == 4


def test_series_rango_dado():
    r = client.post(URL, json={"parameters": {"mu": 0, "sigma": 1},
                               "range": {"from": -2, "to": 2, "points": 5}})
    assert [pt["x"] for pt in r.json()["series"]] == [-2, -1, 0, 1, 2]


def test_lejos_del_soporte_no_es_error():
    r = client.post(URL, json={"parameters": {"mu": 0, "sigma": 1}, "x": 50})
    assert r.status_code == 200
    assert r.json()["point"]["pdf"] == 0 and r.json()["point"]["cdf"] == 1


@pytest.mark.parametrize("params,codigo", [
    ({"mu": 0, "sigma": 0}, "OUT_OF_RANGE"),
    ({"mu": 0, "sigma": -1}, "OUT_OF_RANGE"),
    ({"mu": 0, "sigma": "abc"}, "INVALID_PARAMETER"),
    ({"mu": "x", "sigma": 1}, "INVALID_PARAMETER"),
    ({"sigma": 1}, "MISSING_PARAMETER"),
    ({"mu": 0}, "MISSING_PARAMETER"),
])
def test_parametros_invalidos(params, codigo):
    r = client.post(URL, json={"parameters": params, "x": 1})
    assert r.status_code == 400
    e = r.json()["error"]
    assert e["code"] == codigo and e["message"]


def test_sin_parameters():
    r = client.post(URL, json={"x": 1})
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "MISSING_PARAMETER"


def test_x_invalido():
    r = client.post(URL, json={"parameters": {"mu": 0, "sigma": 1}, "x": "hola"})
    assert r.status_code == 400
    assert r.json()["error"]["field"] == "x"


@pytest.mark.parametrize("points", [1001, 1, 0])
def test_points_fuera_de_rango(points):
    r = client.post(URL, json={"parameters": {"mu": 0, "sigma": 1},
                               "range": {"from": -4, "to": 4, "points": points}})
    assert r.status_code == 400
    assert r.json()["error"]["field"] == "range.points"


def test_rango_invertido():
    r = client.post(URL, json={"parameters": {"mu": 0, "sigma": 1},
                               "range": {"from": 4, "to": -4}})
    assert r.status_code == 400


def test_json_malformado():
    r = client.post(URL, content="{no es json", headers={"Content-Type": "application/json"})
    assert r.status_code == 400
