import logging


def url_taches(projet):
    return f"/projects/{projet['id']}/tasks"


# ---------- tâches ----------
def test_proprietaire_et_contributeur_creent_une_tache(client, projet, alice, bob):
    for acteur in (alice, bob):
        r = client.post(url_taches(projet), json={"titre": "T", "description": "d"}, headers=acteur.en_tetes)
        assert r.status_code == 201
        assert r.json()["statut"] == "a_faire" and r.json()["projet_id"] == projet["id"]


def test_visiteur_et_etranger_ne_creent_pas_de_tache(client, projet, carol, dave):
    assert client.post(url_taches(projet), json={"titre": "T"}, headers=carol.en_tetes).status_code == 403
    assert client.post(url_taches(projet), json={"titre": "T"}, headers=dave.en_tetes).status_code == 403


def test_validation_tache(client, projet, alice):
    assert client.post(url_taches(projet), json={"titre": ""}, headers=alice.en_tetes).status_code == 422
    r = client.post(url_taches(projet), json={"titre": "T", "statut": "nimporte"}, headers=alice.en_tetes)
    assert r.status_code == 422
    assert client.post("/projects/999/tasks", json={"titre": "T"}, headers=alice.en_tetes).status_code == 404


def test_l_assigne_doit_etre_proprietaire_ou_contributeur(client, projet, alice, bob, carol, dave):
    ok = client.post(url_taches(projet), json={"titre": "T", "assigne_id": bob.id}, headers=alice.en_tetes)
    assert ok.status_code == 201 and ok.json()["assigne_id"] == bob.id
    for mauvais in (carol.id, dave.id, 9999):  # visiteur, étranger, inexistant
        r = client.post(url_taches(projet), json={"titre": "T", "assigne_id": mauvais}, headers=alice.en_tetes)
        assert r.status_code == 422


def test_lister_taches_filtres_et_pagination(client, projet, alice, bob, carol):
    for i in range(4):
        client.post(
            url_taches(projet),
            json={
                "titre": f"T{i}",
                "statut": "termine" if i < 1 else "a_faire",
                "assigne_id": bob.id if i % 2 else None,
            },
            headers=alice.en_tetes,
        )
    lire = lambda q="": client.get(f"{url_taches(projet)}{q}", headers=carol.en_tetes).json()  # visiteur = lecture OK
    assert lire()["total"] == 4
    assert lire("?statut=termine")["total"] == 1
    assert lire(f"?assigne_id={bob.id}")["total"] == 2
    assert lire(f"?statut=a_faire&assigne_id={bob.id}")["total"] == 2
    page = lire("?limite=3&decalage=3")
    assert page["total"] == 4 and len(page["elements"]) == 1
    assert client.get(f"{url_taches(projet)}?statut=invalide", headers=carol.en_tetes).status_code == 422


def test_obtenir_modifier_supprimer_tache(client, projet, tache, bob, carol, dave):
    url = f"/tasks/{tache['id']}"
    assert client.get(url, headers=carol.en_tetes).status_code == 200
    assert client.get(url, headers=dave.en_tetes).status_code == 403
    assert client.get("/tasks/999", headers=bob.en_tetes).status_code == 404

    r = client.put(url, json={"titre": "Fait", "statut": "termine", "assigne_id": bob.id}, headers=bob.en_tetes)
    assert r.status_code == 200 and r.json()["statut"] == "termine" and r.json()["assigne_id"] == bob.id
    assert client.put(url, json={"titre": "Piratage"}, headers=carol.en_tetes).status_code == 403
    assert client.delete(url, headers=carol.en_tetes).status_code == 403
    assert client.delete(url, headers=bob.en_tetes).status_code == 204
    assert client.get(url, headers=bob.en_tetes).status_code == 404


def test_notification_d_assignation_journalisee(client, projet, alice, bob, caplog):
    with caplog.at_level(logging.INFO, logger="app.notifications"):
        client.post(url_taches(projet), json={"titre": "Urgent", "assigne_id": bob.id}, headers=alice.en_tetes)
    assert "bob@example.com" in caplog.text and "Urgent" in caplog.text


# ---------- commentaires ----------
def test_parcours_commentaires(client, tache, alice, bob, carol):
    url = f"/tasks/{tache['id']}/comments"
    r = client.post(url, json={"texte": "Premier"}, headers=bob.en_tetes)
    assert r.status_code == 201
    assert r.json()["auteur"]["nom_utilisateur"] == "bob" and r.json()["date"]
    client.post(url, json={"texte": "Second"}, headers=alice.en_tetes)
    page = client.get(url, headers=carol.en_tetes).json()  # le visiteur peut lire
    assert page["total"] == 2 and [c["texte"] for c in page["elements"]] == ["Premier", "Second"]
    assert len(client.get(f"{url}?limite=1", headers=carol.en_tetes).json()["elements"]) == 1


def test_visiteur_et_etranger_ne_commentent_pas(client, tache, carol, dave):
    url = f"/tasks/{tache['id']}/comments"
    assert client.post(url, json={"texte": "Salut"}, headers=carol.en_tetes).status_code == 403
    assert client.post(url, json={"texte": "Salut"}, headers=dave.en_tetes).status_code == 403
    assert client.get(url, headers=dave.en_tetes).status_code == 403


def test_validation_commentaire_et_tache_absente(client, tache, bob):
    url = f"/tasks/{tache['id']}/comments"
    assert client.post(url, json={"texte": ""}, headers=bob.en_tetes).status_code == 422
    assert client.post(url, json={}, headers=bob.en_tetes).status_code == 422
    assert client.post("/tasks/999/comments", json={"texte": "x"}, headers=bob.en_tetes).status_code == 404
    assert client.post(url, json={"texte": "x"}).status_code == 401


def test_commentaire_notifie_le_proprietaire_mais_pas_l_auteur(client, tache, alice, bob, caplog):
    with caplog.at_level(logging.INFO, logger="app.notifications"):
        client.post(f"/tasks/{tache['id']}/comments", json={"texte": "Salut"}, headers=bob.en_tetes)
    assert "alice@example.com" in caplog.text
    assert "bob@example.com" not in caplog.text
