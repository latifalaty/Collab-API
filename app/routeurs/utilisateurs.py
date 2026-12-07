from fastapi import APIRouter, HTTPException, status

from app.dependances import BD, UtilisateurCourant
from app.modeles import Utilisateur
from app.schemas import UtilisateurSortie

router = APIRouter(prefix="/users", tags=["Utilisateurs"])


@router.get("/{utilisateur_id}", response_model=UtilisateurSortie)
def obtenir_utilisateur(utilisateur_id: int, bd: BD, _: UtilisateurCourant):
    utilisateur = bd.get(Utilisateur, utilisateur_id)
    if utilisateur is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Utilisateur introuvable")
    return utilisateur
