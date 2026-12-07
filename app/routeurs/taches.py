from fastapi import APIRouter, HTTPException, Query, Response, status
from sqlalchemy import select

from app.dependances import (
    BD, RANG_ROLES, EcrivainProjet, EcrivainTache, LecteurProjet, LecteurTache,
    UtilisateurCourant, obtenir_role,
)
from app.modeles import Projet, Role, StatutTache, Tache, Utilisateur
from app.notifications import notifier_tache_assignee
from app.pagination import Page, Paginee, paginer
from app.schemas import TacheCreation, TacheMiseAJour, TacheSortie

router = APIRouter(tags=["Tâches"])


def _resoudre_assigne(bd: BD, projet: Projet, assigne_id: int | None) -> Utilisateur | None:
    """L'assigné doit pouvoir travailler sur le projet (propriétaire ou contributeur)."""
    if assigne_id is None:
        return None
    assigne = bd.get(Utilisateur, assigne_id)
    role = obtenir_role(projet, assigne) if assigne else None
    if role is None or RANG_ROLES[role] < RANG_ROLES[Role.contributeur]:
        raise HTTPException(
            422, "L'assigné doit être propriétaire ou contributeur du projet"
        )
    return assigne


@router.get("/projects/{projet_id}/tasks", response_model=Page[TacheSortie])
def lister_taches(
    projet: LecteurProjet,
    bd: BD,
    pagination: Paginee,
    statut: StatutTache | None = Query(None, description="Filtrer par statut"),
    assigne_id: int | None = Query(None, description="Filtrer par utilisateur assigné"),
):
    requete = select(Tache).where(Tache.projet_id == projet.id)
    if statut is not None:
        requete = requete.where(Tache.statut == statut)
    if assigne_id is not None:
        requete = requete.where(Tache.assigne_id == assigne_id)
    return paginer(bd, requete.order_by(Tache.id), pagination)


@router.post("/projects/{projet_id}/tasks", response_model=TacheSortie, status_code=status.HTTP_201_CREATED)
def creer_tache(donnees: TacheCreation, projet: EcrivainProjet, bd: BD, utilisateur: UtilisateurCourant):
    assigne = _resoudre_assigne(bd, projet, donnees.assigne_id)
    tache = Tache(**donnees.model_dump(), projet_id=projet.id)
    bd.add(tache)
    bd.commit()
    bd.refresh(tache)
    if assigne:
        notifier_tache_assignee(tache, assigne, utilisateur)
    return tache


@router.get("/tasks/{tache_id}", response_model=TacheSortie)
def obtenir_tache(tache: LecteurTache):
    return tache


@router.put("/tasks/{tache_id}", response_model=TacheSortie)
def modifier_tache(donnees: TacheMiseAJour, tache: EcrivainTache, bd: BD, utilisateur: UtilisateurCourant):
    assigne = _resoudre_assigne(bd, tache.projet, donnees.assigne_id)
    reassignee = assigne is not None and assigne.id != tache.assigne_id
    for champ, valeur in donnees.model_dump().items():
        setattr(tache, champ, valeur)
    bd.commit()
    bd.refresh(tache)
    if reassignee:
        notifier_tache_assignee(tache, assigne, utilisateur)
    return tache


@router.delete("/tasks/{tache_id}", status_code=status.HTTP_204_NO_CONTENT)
def supprimer_tache(tache: EcrivainTache, bd: BD):
    bd.delete(tache)
    bd.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
