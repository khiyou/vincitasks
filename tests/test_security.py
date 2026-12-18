"""Tests de non-régression des failles détectées au Jour 3."""
import ast
from pathlib import Path


def test_search_injection_sql(client):
    """Une injection SQL dans la recherche ne doit renvoyer aucune tâche."""
    client.post("/tasks", json={"title": "Tâche confidentielle"})
    resp = client.get("/tasks/search", query_string={"q": "' OR '1'='1"})
    assert resp.status_code == 200
    assert resp.get_json() == []


def test_search_fonctionne_toujours(client):
    client.post("/tasks", json={"title": "Configurer la CI"})
    titles = [t["title"] for t in client.get("/tasks/search?q=CI").get_json()]
    assert titles == ["Configurer la CI"]


def test_import_yaml_objet_python_refuse(client):
    """Un document YAML qui instancie un objet Python doit être refusé."""
    payload = '!!python/object/apply:os.system ["echo vulnerable"]'
    resp = client.post("/tasks/import", data=payload, content_type="application/x-yaml")
    assert resp.status_code == 400


def test_import_yaml_liste_accepte(client):
    resp = client.post("/tasks/import", data="- Tâche A\n- Tâche B\n")
    assert resp.status_code == 201
    assert resp.get_json()["imported"] == 2


def _app_run_kwargs():
    tree = ast.parse(Path(__file__).resolve().parent.parent.joinpath("wsgi.py").read_text("utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "run":
            return {kw.arg: kw.value for kw in node.keywords}
    return {}


def test_serveur_dev_sans_debug():
    debug = _app_run_kwargs().get("debug")
    assert not (isinstance(debug, ast.Constant) and debug.value is True)


def test_serveur_dev_sans_toutes_interfaces():
    host = _app_run_kwargs().get("host")
    assert not (isinstance(host, ast.Constant) and host.value == "0.0.0.0")
