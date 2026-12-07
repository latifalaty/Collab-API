def test_creer_et_obtenir_projet(client, alice):
    r = client.post("/projects", json={"titre": "Mon projet", "description": "desc"}, headers=alice.en_tetes)
    assert r.status_code == 201
    p = r.json()
    assert p["proprietaire_id"] == alice.id and p["date_creation"]
    assert client.get(f"/projects/{p['id']}", headers=alice.en_tetes).json()["titre"] == "Mon projet"


def test_validation_creation_projet(client, alice):
    assert client.post("/projects", json={"titre": ""}, headers=alice.en_tetes).status_code == 422
    assert client.post("/projects", json={}, headers=alice.en_tetes).status_code == 422
    assert client.post("/projects", json={"titre": "x" * 151}, headers=alice.en_tetes).status_code == 422


def test_projet_introuvable(client, alice):
    assert client.get("/projects/999", headers=alice.en_tetes).status_code == 404


def test_etranger_ne_peut_pas_lire_le_projet(client, projet, dave):
    assert client.get(f"/projects/{projet['id']}", headers=dave.en_tetes).status_code == 403


def test_visiteur_peut_lire_mais_pas_modifier(client, projet, carol):
    url = f"/projects/{projet['id']}"
    assert client.get(url, headers=carol.en_tetes).status_code == 200
    assert client.put(url, json={"titre": "Piratage"}, headers=carol.en_tetes).status_code == 403


def test_contributeur_peut_modifier_mais_pas_supprimer(client, projet, bob):
    url = f"/projects/{projet['id']}"
    r = client.put(url, json={"titre": "Renommé", "description": None}, headers=bob.en_tetes)
    assert r.status_code == 200 and r.json()["titre"] == "Renommé"
    assert client.delete(url, headers=bob.en_tetes).status_code == 403


def test_proprietaire_supprime_en_cascade(client, alice, projet, tache):
    assert client.delete(f"/projects/{projet['id']}", headers=alice.en_tetes).status_code == 204
    assert client.get(f"/projects/{projet['id']}", headers=alice.en_tetes).status_code == 404
    assert client.get(f"/tasks/{tache['id']}", headers=alice.en_tetes).status_code == 404


def test_la_liste_ne_montre_que_les_projets_visibles(client, alice, projet, dave):
    client.post("/projects", json={"titre": "Secret de dave"}, headers=dave.en_tetes)
    titres = [p["titre"] for p in client.get("/projects", headers=alice.en_tetes).json()["elements"]]
    assert titres == ["Projet X"]


def test_pagination_et_filtres(client, alice, bob):
    for i in range(5):
        client.post("/projects", json={"titre": f"Alpha {i}"}, headers=alice.en_tetes)
    client.post("/projects", json={"titre": "Beta"}, headers=bob.en_tetes)
    page = client.get("/projects?limite=2&decalage=1", headers=alice.en_tetes).json()
    assert page["total"] == 5 and len(page["elements"]) == 2 and page["decalage"] == 1
    assert client.get("/projects?limite=0", headers=alice.en_tetes).status_code == 422
    assert client.get("/projects?recherche=alpha", headers=alice.en_tetes).json()["total"] == 5
    assert client.get(f"/projects?proprietaire_id={bob.id}", headers=alice.en_tetes).json()["total"] == 0
    assert client.get(f"/projects?proprietaire_id={bob.id}", headers=bob.en_tetes).json()["total"] == 1


def test_filtrer_les_projets_par_membre(client, alice, projet, bob):
    client.post("/projects", json={"titre": "Sans bob"}, headers=alice.en_tetes)
    r = client.get(f"/projects?membre_id={bob.id}", headers=alice.en_tetes).json()
    assert [p["titre"] for p in r["elements"]] == ["Projet X"]


# ---------- membres ----------
def test_lister_les_membres(client, projet, carol):
    r = client.get(f"/projects/{projet['id']}/members", headers=carol.en_tetes)
    assert r.status_code == 200
    roles = {m["utilisateur"]["nom_utilisateur"]: m["role"] for m in r.json()}
    assert roles == {"bob": "contributeur", "carol": "visiteur"}


def test_seul_le_proprietaire_gere_les_membres(client, projet, bob, dave):
    url = f"/projects/{projet['id']}/members"
    assert client.post(url, json={"utilisateur_id": dave.id}, headers=bob.en_tetes).status_code == 403
    assert client.delete(f"{url}/{bob.id}", headers=bob.en_tetes).status_code == 403


def test_erreurs_ajout_membre(client, alice, projet, bob):
    url = f"/projects/{projet['id']}/members"
    assert client.post(url, json={"utilisateur_id": bob.id}, headers=alice.en_tetes).status_code == 409  # déjà membre
    assert client.post(url, json={"utilisateur_id": alice.id}, headers=alice.en_tetes).status_code == 409  # propriétaire
    assert client.post(url, json={"utilisateur_id": 999}, headers=alice.en_tetes).status_code == 404
    r = client.post(url, json={"utilisateur_id": bob.id, "role": "proprietaire"}, headers=alice.en_tetes)
    assert r.status_code == 422


def test_retirer_un_membre_revoque_l_acces_et_desassigne_ses_taches(client, alice, projet, bob):
    t = client.post(
        f"/projects/{projet['id']}/tasks", json={"titre": "T", "assigne_id": bob.id}, headers=alice.en_tetes
    ).json()
    assert client.delete(f"/projects/{projet['id']}/members/{bob.id}", headers=alice.en_tetes).status_code == 204
    assert client.get(f"/projects/{projet['id']}", headers=bob.en_tetes).status_code == 403
    assert client.get(f"/tasks/{t['id']}", headers=alice.en_tetes).json()["assigne_id"] is None
    assert client.delete(f"/projects/{projet['id']}/members/{bob.id}", headers=alice.en_tetes).status_code == 404
