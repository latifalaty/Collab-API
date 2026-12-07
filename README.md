# API de projets collaboratifs (FastAPI + SQLAlchemy + JWT)

API REST pour gérer des **utilisateurs**, des **projets**, des **tâches**, des **commentaires**
et des **droits d'accès** (propriétaire / contributeur / visiteur).
Tous les identifiants du code (modules, classes, fonctions, champs JSON) sont en français.

## 1. Démarrage rapide

```bash
python -m venv .venv 
 .venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

* Swagger UI : <http://127.0.0.1:8000/docs> (bouton **Authorize** : email ou nom d'utilisateur + mot de passe)
* ReDoc : <http://127.0.0.1:8000/redoc>
* Tests : `pytest -v`
* Variables d'environnement : `URL_BASE_DE_DONNEES`, `CLE_SECRETE` (**obligatoire en production**),
  `DUREE_EXPIRATION_JETON_MIN`, `TOURS_BCRYPT`.



## 2. Architecture

```
app/
├── main.py              # création de l'app, routeurs, création des tables
├── config.py            # paramètres (env)
├── base_de_donnees.py   # moteur, session, Base, dépendance obtenir_bd
├── modeles.py           # modèles SQLAlchemy (MCD → tables)
├── schemas.py           # schémas Pydantic (validation + sérialisation)
├── securite.py          # bcrypt + JWT
├── dependances.py       # authentification + permissions (cœur du contrôle d'accès)
├── pagination.py        # pagination générique 
├── notifications.py     # emails fictifs via logs 
└── routeurs/            # authentification, utilisateurs, projets, taches, commentaires
tests/                   # 45 tests pytest (unitaires + intégration)
```

Principe : **les routeurs ne contiennent aucune logique de permission**. Ils déclarent le niveau voulu via un
type annoté (`LecteurProjet`, `EcrivainProjet`, `ProprietaireProjet`, `LecteurTache`, `EcrivainTache`), et la
dépendance FastAPI correspondante charge la ressource, calcule le rôle de l'utilisateur et lève `404`/`403`.

```python
@router.put("/{projet_id}", response_model=ProjetSortie)
def modifier_projet(donnees: ProjetMiseAJour, projet: EcrivainProjet, bd: BD): ...
```

## 3. Endpoints

Les URL gardent les segments anglais imposés par le cahier des charges (`/projects`, `/tasks`…).

| Méthode & route | Rôle minimum | Description |
|---|---|---|
| `POST /signup` | public | créer un compte (201, 409 si doublon) |
| `POST /login` | public | renvoie un JWT (formulaire OAuth2 : `username`, `password`) |
| `GET /users/{id}` | connecté | profil public |
| `GET /projects` | connecté | projets visibles ; filtres `proprietaire_id`, `membre_id`, `recherche` ; pagination |
| `POST /projects` | connecté | crée un projet (l'auteur devient propriétaire) |
| `GET /projects/{id}` | visiteur | détail |
| `PUT /projects/{id}` | contributeur | remplacement complet |
| `DELETE /projects/{id}` | **propriétaire** | suppression en cascade |
| `GET/POST /projects/{id}/members`, `DELETE …/members/{utilisateur_id}` | visiteur / **propriétaire** | gestion des droits (`contributeur` ou `visiteur`) |
| `GET /projects/{id}/tasks` | visiteur | filtres `statut`, `assigne_id` ; pagination |
| `POST /projects/{id}/tasks` | contributeur | crée une tâche |
| `GET /tasks/{id}` | visiteur | détail |
| `PUT /tasks/{id}` / `DELETE /tasks/{id}` | contributeur | modifier / supprimer |
| `GET /tasks/{id}/comments` | visiteur | liste paginée |
| `POST /tasks/{id}/comments` | contributeur | ajoute un commentaire (auteur = utilisateur connecté) |

*Contributeur* inclut le propriétaire ; *visiteur* inclut tous les membres.

### Matrice des droits

| Action | Propriétaire | Contributeur | Visiteur | Non-membre |
|---|:-:|:-:|:-:|:-:|
| Lire projet / tâches / commentaires | ✅ | ✅ | ✅ | ❌ 403 |
| Modifier projet, créer/modifier/supprimer tâches, commenter | ✅ | ✅ | ❌ 403 | ❌ 403 |
| Supprimer le projet, gérer les membres | ✅ | ❌ 403 | ❌ 403 | ❌ 403 |

## 5. Choix de conception

* **JWT** : `sub` = id utilisateur, expiration configurable ; mots de passe hachés avec **bcrypt** (jamais renvoyés).
* **Codes HTTP** : 201 création, 204 suppression, 401 non authentifié, 403 droits insuffisants, 404 ressource absente,
  409 doublon, 422 données invalides (Pydantic).
* **Noms imposés par la norme OAuth2** : `username`/`password` (formulaire de connexion) et `access_token`/`token_type`
  (réponse) restent en anglais pour que le bouton *Authorize* de Swagger fonctionne.
* **403 plutôt que 404** pour un projet existant mais non autorisé. Pour masquer l'existence des projets privés,
  remplacer par 404 dans `dependances._verifier`.
* **PUT = remplacement complet** (bonne pratique REST). Un `PATCH` partiel est facile à ajouter.
* **Assignation** : l'assigné doit être propriétaire ou contributeur. Retirer un membre désassigne ses tâches.
* **Suppression en cascade** via `cascade="all, delete-orphan"` (projet → tâches → commentaires).
* **Bonus** : pagination `?decalage=&limite=` (réponse `{elements,total,decalage,limite}`), filtres, notifications
  fictives (`[EMAIL FICTIF] destinataire=… objet=…` dans les logs : assignation, commentaire, ajout au projet).

## 6. Exemple d'utilisation

```bash
curl -X POST localhost:8000/signup -H 'Content-Type: application/json' \
     -d '{"email":"alice@example.com","nom_utilisateur":"alice","mot_de_passe":"motdepasse123"}'
TOKEN=$(curl -s -X POST localhost:8000/login -d 'username=alice&password=motdepasse123' | python -c 'import sys,json;print(json.load(sys.stdin)["access_token"])')
curl -X POST localhost:8000/projects -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
     -d '{"titre":"Mon projet","description":"Premier projet"}'
curl "localhost:8000/projects?limite=10&recherche=mon" -H "Authorization: Bearer $TOKEN"
```

## 7. Tests

`pytest -v` couvre : inscription/connexion (doublons, validation, mauvais mot de passe, jeton invalide/expiré),
CRUD des projets/tâches/commentaires, **chaque combinaison rôle × action sensible** (403), validation (422),
404, pagination, filtres, cascade de suppression, notifications. Chaque test utilise une base SQLite en mémoire isolée.
