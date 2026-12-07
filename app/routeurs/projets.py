from fastapi import APIRouter, HTTPException, Query, Response, status
from sqlalchemy import or_, select, update

from app.dependances import (
    BD, EcrivainProjet, LecteurProjet, ProprietaireProjet, UtilisateurCourant, obtenir_role,
)
from app.modeles import MembreProjet, Projet, Role, Tache, Utilisateur
from app.notifications import notifier_membre_ajoute
from app.pagination import Page, Paginee, paginer
from app.schemas import (
    MembreCreation, MembreSortie, ProjetCreation, ProjetMiseAJour, ProjetSortie,
)

router = APIRouter(prefix="/projects", tags=["Projets"])


@router.get("", response_model=Page[ProjetSortie])
def lister_projets(
    bd: BD,
    utilisateur: UtilisateurCourant,
    pagination: Paginee,
    proprietaire_id: int | None = Query(None, description="Filtrer par propriétaire"),
    membre_id: int | None = Query(None, description="Projets où cet utilisateur est membre"),
    recherche: str | None = Query(None, min_length=1, max_length=100, description="Recherche dans le titre"),
):
    """Liste les projets **visibles** par l'utilisateur (propriétaire ou membre)."""
    requete = select(Projet).where(
        or_(
            Projet.proprietaire_id == utilisateur.id,
            Projet.membres.any(MembreProjet.utilisateur_id == utilisateur.id),
        )
    )
    if proprietaire_id is not None:
        requete = requete.where(Projet.proprietaire_id == proprietaire_id)
    if membre_id is not None:
        requete = requete.where(Projet.membres.any(MembreProjet.utilisateur_id == membre_id))
    if recherche:
        requete = requete.where(Projet.titre.ilike(f"%{recherche}%"))
    return paginer(bd, requete.order_by(Projet.id.desc()), pagination)


@router.post("", response_model=ProjetSortie, status_code=status.HTTP_201_CREATED)
def creer_projet(donnees: ProjetCreation, bd: BD, utilisateur: UtilisateurCourant):
    projet = Projet(**donnees.model_dump(), proprietaire_id=utilisateur.id)
    bd.add(projet)
    bd.commit()
    bd.refresh(projet)
    return projet


@router.get("/{projet_id}", response_model=ProjetSortie)
def obtenir_projet(projet: LecteurProjet):
    return projet


@router.put("/{projet_id}", response_model=ProjetSortie)
def modifier_projet(donnees: ProjetMiseAJour, projet: EcrivainProjet, bd: BD):
    """Propriétaire ou contributeur."""
    for champ, valeur in donnees.model_dump().items():
        setattr(projet, champ, valeur)
    bd.commit()
    bd.refresh(projet)
    return projet


@router.delete("/{projet_id}", status_code=status.HTTP_204_NO_CONTENT)
def supprimer_projet(projet: ProprietaireProjet, bd: BD):
    """Propriétaire uniquement. Supprime en cascade les tâches et les commentaires."""
    bd.delete(projet)
    bd.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------- Gestion des membres (droits d'accès) ----------
@router.get("/{projet_id}/members", response_model=list[MembreSortie])
def lister_membres(projet: LecteurProjet):
    return projet.membres


@router.post("/{projet_id}/members", response_model=MembreSortie, status_code=status.HTTP_201_CREATED)
def ajouter_membre(
    donnees: MembreCreation, projet: ProprietaireProjet, bd: BD, utilisateur: UtilisateurCourant
):
    """Propriétaire uniquement : ajoute un contributeur ou un visiteur."""
    cible = bd.get(Utilisateur, donnees.utilisateur_id)
    if cible is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Utilisateur introuvable")
    if obtenir_role(projet, cible) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Cet utilisateur a déjà accès au projet")
    membre = MembreProjet(projet_id=projet.id, utilisateur_id=cible.id, role=Role(donnees.role))
    bd.add(membre)
    bd.commit()
    bd.refresh(membre)
    notifier_membre_ajoute(projet, cible, donnees.role, utilisateur)
    return membre


@router.delete("/{projet_id}/members/{utilisateur_id}", status_code=status.HTTP_204_NO_CONTENT)
def retirer_membre(utilisateur_id: int, projet: ProprietaireProjet, bd: BD):
    membre = bd.get(MembreProjet, (projet.id, utilisateur_id))
    if membre is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Membre introuvable")
    # Les tâches du membre retiré redeviennent « non assignées ».
    bd.execute(
        update(Tache)
        .where(Tache.projet_id == projet.id, Tache.assigne_id == utilisateur_id)
        .values(assigne_id=None)
    )
    bd.delete(membre)
    bd.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
