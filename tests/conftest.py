import os

os.environ["TOURS_BCRYPT"] = "4"  # hachage rapide pour les tests
os.environ["URL_BASE_DE_DONNEES"] = "sqlite://"  # avant l'import de l'app : aucun fichier .db créé

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.base_de_donnees import Base, obtenir_bd
from app.main import app


@pytest.fixture()
def client():
    """Client de test avec une base SQLite en mémoire, neuve pour chaque test."""
    moteur = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Session = sessionmaker(bind=moteur, autoflush=False)
    Base.metadata.create_all(moteur)

    def obtenir_bd_test():
        bd = Session()
        try:
            yield bd
        finally:
            bd.close()

    app.dependency_overrides[obtenir_bd] = obtenir_bd_test
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
    Base.metadata.drop_all(moteur)


class Acteur:
    def __init__(self, id: int, en_tetes: dict, nom: str):
        self.id, self.en_tetes, self.nom = id, en_tetes, nom


def inscrire(client, nom: str) -> Acteur:
    r = client.post(
        "/signup",
        json={"email": f"{nom}@example.com", "nom_utilisateur": nom, "mot_de_passe": "motdepasse123"},
    )
    assert r.status_code == 201, r.text
    jeton = client.post("/login", data={"username": nom, "password": "motdepasse123"}).json()
    return Acteur(r.json()["id"], {"Authorization": f"Bearer {jeton['access_token']}"}, nom)


@pytest.fixture()
def alice(client):
    return inscrire(client, "alice")  # propriétaire


@pytest.fixture()
def bob(client):
    return inscrire(client, "bob")  # contributeur


@pytest.fixture()
def carol(client):
    return inscrire(client, "carol")  # visiteuse


@pytest.fixture()
def dave(client):
    return inscrire(client, "dave")  # étranger au projet


@pytest.fixture()
def projet(client, alice, bob, carol):
    """Projet d'alice, avec bob contributeur et carol visiteuse."""
    p = client.post("/projects", json={"titre": "Projet X", "description": "d"}, headers=alice.en_tetes).json()
    for utilisateur, role in ((bob, "contributeur"), (carol, "visiteur")):
        r = client.post(
            f"/projects/{p['id']}/members",
            json={"utilisateur_id": utilisateur.id, "role": role},
            headers=alice.en_tetes,
        )
        assert r.status_code == 201, r.text
    return p


@pytest.fixture()
def tache(client, alice, projet):
    r = client.post(f"/projects/{projet['id']}/tasks", json={"titre": "Tâche 1"}, headers=alice.en_tetes)
    assert r.status_code == 201
    return r.json()
