import jwt

from app.config import parametres
from tests.conftest import inscrire


def test_inscription_ok_et_mot_de_passe_jamais_renvoye(client):
    r = client.post(
        "/signup",
        json={"email": "A@Example.com", "nom_utilisateur": "anna", "mot_de_passe": "motdepasse123"},
    )
    assert r.status_code == 201
    corps = r.json()
    assert corps["email"] == "a@example.com"  # normalisé
    assert "mot_de_passe" not in corps and "mot_de_passe_hache" not in corps


def test_inscription_doublon_renvoie_409(client):
    inscrire(client, "anna")
    r = client.post(
        "/signup",
        json={"email": "autre@example.com", "nom_utilisateur": "anna", "mot_de_passe": "motdepasse123"},
    )
    assert r.status_code == 409


def test_inscription_donnees_invalides_renvoie_422(client):
    base = {"email": "x@example.com", "nom_utilisateur": "xavier", "mot_de_passe": "motdepasse123"}
    assert client.post("/signup", json={**base, "email": "pas-un-email"}).status_code == 422
    assert client.post("/signup", json={**base, "mot_de_passe": "court"}).status_code == 422
    assert client.post("/signup", json={**base, "nom_utilisateur": "a b"}).status_code == 422


def test_connexion_par_nom_ou_par_email(client):
    inscrire(client, "anna")
    for identifiant in ("anna", "anna@example.com"):
        r = client.post("/login", data={"username": identifiant, "password": "motdepasse123"})
        assert r.status_code == 200 and r.json()["token_type"] == "bearer"


def test_connexion_mauvais_mot_de_passe_renvoie_401(client):
    inscrire(client, "anna")
    assert client.post("/login", data={"username": "anna", "password": "fauxfauxfaux"}).status_code == 401
    assert client.post("/login", data={"username": "fantome", "password": "motdepasse123"}).status_code == 401


def test_route_protegee_exige_un_jeton_valide(client):
    assert client.get("/projects").status_code == 401
    assert client.get("/projects", headers={"Authorization": "Bearer n_importe_quoi"}).status_code == 401


def test_jeton_expire_est_refuse(client):
    anna = inscrire(client, "anna")
    expire = jwt.encode({"sub": str(anna.id), "exp": 1}, parametres.cle_secrete, algorithm=parametres.algorithme)
    assert client.get("/projects", headers={"Authorization": f"Bearer {expire}"}).status_code == 401


def test_obtenir_utilisateur(client, alice, bob):
    r = client.get(f"/users/{bob.id}", headers=alice.en_tetes)
    assert r.status_code == 200 and r.json()["nom_utilisateur"] == "bob"
    assert client.get("/users/9999", headers=alice.en_tetes).status_code == 404
    assert client.get(f"/users/{bob.id}").status_code == 401
