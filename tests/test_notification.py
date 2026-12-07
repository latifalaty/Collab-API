"""TESTS DES NOTIFICATIONS : on vérifie ce qui est écrit dans le journal « app.notifications ».

Le fixture `emails` capture les logs et renvoie la liste des lignes « [EMAIL FICTIF] ... »
produites pendant le test. Chaque test vérifie QUI est notifié (et surtout qui ne l'est PAS).
"""
import logging

import pytest

PREFIXE = "[EMAIL FICTIF]"


@pytest.fixture()
def emails(caplog):
    """Liste (mise à jour en direct) des emails fictifs envoyés pendant le test."""
    caplog.set_level(logging.INFO, logger="app.notifications")

    class Boite:
        @property
        def tous(self):
            return [m for m in caplog.messages if m.startswith(PREFIXE)]

        def pour(self, acteur):
            return [m for m in self.tous if f"destinataire={acteur.nom}@example.com" in m]

        def vider(self):
            caplog.clear()

    return Boite()


def creer_tache(client, projet, acteur, **extra):
    r = client.post(f"/projects/{projet['id']}/tasks", json={"titre": "Urgent", **extra}, headers=acteur.en_tetes)
    assert r.status_code == 201, r.text
    return r.json()


def test_ajout_membre_notifie_le_nouveau_membre(client, alice, bob, emails):
    p = client.post("/projects", json={"titre": "Projet Y"}, headers=alice.en_tetes).json()
    emails.vider()
    client.post(
        f"/projects/{p['id']}/members",
        json={"utilisateur_id": bob.id, "role": "contributeur"},
        headers=alice.en_tetes,
    )
    assert len(emails.tous) == 1
    message = emails.pour(bob)[0]
    assert "alice" in message and "Projet Y" in message and "contributeur" in message


def test_ajout_membre_refuse_ne_notifie_personne(client, projet, alice, bob, dave, emails):
    emails.vider()
    r1 = client.post(
        f"/projects/{projet['id']}/members",
        json={"utilisateur_id": dave.id, "role": "visiteur"},
        headers=bob.en_tetes,
    )
    r2 = client.post(
        f"/projects/{projet['id']}/members",
        json={"utilisateur_id": bob.id, "role": "visiteur"},
        headers=alice.en_tetes,
    )
    assert (r1.status_code, r2.status_code) == (403, 409)
    assert emails.tous == []


def test_creation_avec_assigne_notifie_l_assigne(client, projet, alice, bob, emails):
    emails.vider()
    creer_tache(client, projet, alice, assigne_id=bob.id)
    assert len(emails.tous) == 1
    assert "Urgent" in emails.pour(bob)[0] and "alice" in emails.pour(bob)[0]


def test_creation_sans_assigne_ne_notifie_personne(client, projet, alice, emails):
    emails.vider()
    creer_tache(client, projet, alice)
    assert emails.tous == []


def test_auto_assignation_ne_notifie_pas(client, projet, bob, emails):
    emails.vider()
    creer_tache(client, projet, bob, assigne_id=bob.id)  # bob s'assigne lui-même
    assert emails.tous == []


def test_reassignation_notifie_le_nouvel_assigne_une_seule_fois(client, projet, alice, bob, emails):
    tache = creer_tache(client, projet, alice)
    emails.vider()
    url = f"/tasks/{tache['id']}"

    client.put(url, json={"titre": "Urgent", "assigne_id": bob.id}, headers=alice.en_tetes)
    assert len(emails.pour(bob)) == 1

    client.put(url, json={"titre": "Titre modifié", "assigne_id": bob.id}, headers=alice.en_tetes)
    assert len(emails.pour(bob)) == 1


def test_assignation_invalide_ne_notifie_personne(client, projet, alice, carol, emails):
    emails.vider()
    r = client.post(
        f"/projects/{projet['id']}/tasks", json={"titre": "T", "assigne_id": carol.id}, headers=alice.en_tetes
    )
    assert r.status_code == 422  
    assert emails.tous == []


def test_commentaire_de_bob_notifie_alice_seulement(client, tache, alice, bob, carol, emails):
    emails.vider()
    client.post(f"/tasks/{tache['id']}/comments", json={"texte": "Salut"}, headers=bob.en_tetes)
    assert len(emails.pour(alice)) == 1
    assert emails.pour(bob) == []    
    assert emails.pour(carol) == []  


def test_commentaire_notifie_proprietaire_et_assigne(client, projet, alice, bob, emails):
    tache = creer_tache(client, projet, alice, assigne_id=bob.id)
    emails.vider()
    client.post(f"/tasks/{tache['id']}/comments", json={"texte": "Où en es-tu ?"}, headers=alice.en_tetes)
    assert len(emails.pour(bob)) == 1 and emails.pour(alice) == []


def test_proprietaire_assigne_recoit_un_seul_email(client, projet, alice, bob, emails):
    """Alice est propriétaire ET assignée : le dictionnaire évite le doublon."""
    tache = creer_tache(client, projet, alice, assigne_id=alice.id)
    emails.vider()
    client.post(f"/tasks/{tache['id']}/comments", json={"texte": "Note"}, headers=bob.en_tetes)
    assert len(emails.pour(alice)) == 1


def test_commentaire_refuse_ne_notifie_personne(client, tache, carol, dave, emails):
    emails.vider()
    assert client.post(f"/tasks/{tache['id']}/comments", json={"texte": "x"}, headers=carol.en_tetes).status_code == 403
    assert client.post(f"/tasks/{tache['id']}/comments", json={"texte": "x"}, headers=dave.en_tetes).status_code == 403
    assert client.post(f"/tasks/{tache['id']}/comments", json={"texte": ""}, headers=carol.en_tetes).status_code in (403, 422)
    assert emails.tous == []


def test_commentaire_du_proprietaire_sans_assigne_ne_notifie_personne(client, tache, alice, emails):
    emails.vider()
    client.post(f"/tasks/{tache['id']}/comments", json={"texte": "Note perso"}, headers=alice.en_tetes)
    assert emails.tous == []