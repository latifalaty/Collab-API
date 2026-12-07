from fastapi import APIRouter, status
from sqlalchemy import select

from app.dependances import BD, EcrivainTache, LecteurTache, UtilisateurCourant
from app.modeles import Commentaire
from app.notifications import notifier_commentaire_ajoute
from app.pagination import Page, Paginee, paginer
from app.schemas import CommentaireCreation, CommentaireSortie

router = APIRouter(tags=["Commentaires"])


@router.get("/tasks/{tache_id}/comments", response_model=Page[CommentaireSortie])
def lister_commentaires(tache: LecteurTache, bd: BD, pagination: Paginee):
    """Tous les membres (visiteurs inclus) peuvent lire les commentaires."""
    requete = (
        select(Commentaire)
        .where(Commentaire.tache_id == tache.id)
        .order_by(Commentaire.date, Commentaire.id)
    )
    return paginer(bd, requete, pagination)


@router.post("/tasks/{tache_id}/comments", response_model=CommentaireSortie, status_code=status.HTTP_201_CREATED)
def ajouter_commentaire(
    donnees: CommentaireCreation, tache: EcrivainTache, bd: BD, utilisateur: UtilisateurCourant
):
    """Propriétaire ou contributeur uniquement (les visiteurs sont en lecture seule)."""
    commentaire = Commentaire(texte=donnees.texte, tache_id=tache.id, auteur_id=utilisateur.id)
    bd.add(commentaire)
    bd.commit()
    bd.refresh(commentaire)
    notifier_commentaire_ajoute(tache, commentaire, utilisateur)
    return commentaire
