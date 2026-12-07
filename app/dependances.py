"""Dépendances FastAPI : authentification et contrôle des permissions.

Chaque route déclare simplement le niveau d'accès voulu via un type annoté
(LecteurProjet, EcrivainProjet, ProprietaireProjet, LecteurTache, EcrivainTache) ;
la dépendance charge la ressource, vérifie le rôle et renvoie 404 / 403 si besoin.
"""
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.base_de_donnees import obtenir_bd
from app.modeles import Projet, Role, Tache, Utilisateur
from app.securite import decoder_jeton_acces

schema_oauth2 = OAuth2PasswordBearer(tokenUrl="/login")

BD = Annotated[Session, Depends(obtenir_bd)]

RANG_ROLES = {Role.visiteur: 1, Role.contributeur: 2, Role.proprietaire: 3}


def obtenir_utilisateur_courant(jeton: Annotated[str, Depends(schema_oauth2)], bd: BD) -> Utilisateur:
    utilisateur_id = decoder_jeton_acces(jeton)
    utilisateur = bd.get(Utilisateur, utilisateur_id) if utilisateur_id is not None else None
    if utilisateur is None:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Jeton invalide ou expiré",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return utilisateur


UtilisateurCourant = Annotated[Utilisateur, Depends(obtenir_utilisateur_courant)]


def obtenir_role(projet: Projet, utilisateur: Utilisateur) -> Role | None:
    """Rôle de l'utilisateur dans le projet (None s'il n'a aucun accès)."""
    if projet.proprietaire_id == utilisateur.id:
        return Role.proprietaire
    for membre in projet.membres:
        if membre.utilisateur_id == utilisateur.id:
            return membre.role
    return None


def _verifier(projet: Projet, utilisateur: Utilisateur, minimum: Role) -> None:
    role = obtenir_role(projet, utilisateur)
    if role is None or RANG_ROLES[role] < RANG_ROLES[minimum]:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            f"Droits insuffisants (rôle requis : {minimum.value} ou supérieur)",
        )


class PermissionProjet:
    """Dépendance paramétrée : charge /projects/{projet_id} et vérifie le rôle minimum."""

    def __init__(self, minimum: Role):
        self.minimum = minimum

    def __call__(self, projet_id: int, utilisateur: UtilisateurCourant, bd: BD) -> Projet:
        projet = bd.get(Projet, projet_id)
        if projet is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Projet introuvable")
        _verifier(projet, utilisateur, self.minimum)
        return projet


class PermissionTache:
    """Idem pour /tasks/{tache_id} : le rôle est évalué sur le projet parent."""

    def __init__(self, minimum: Role):
        self.minimum = minimum

    def __call__(self, tache_id: int, utilisateur: UtilisateurCourant, bd: BD) -> Tache:
        tache = bd.get(Tache, tache_id)
        if tache is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Tâche introuvable")
        _verifier(tache.projet, utilisateur, self.minimum)
        return tache


LecteurProjet = Annotated[Projet, Depends(PermissionProjet(Role.visiteur))]
EcrivainProjet = Annotated[Projet, Depends(PermissionProjet(Role.contributeur))]
ProprietaireProjet = Annotated[Projet, Depends(PermissionProjet(Role.proprietaire))]
LecteurTache = Annotated[Tache, Depends(PermissionTache(Role.visiteur))]
EcrivainTache = Annotated[Tache, Depends(PermissionTache(Role.contributeur))]
