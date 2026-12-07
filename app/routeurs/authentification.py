from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import or_, select

from app.dependances import BD
from app.modeles import Utilisateur
from app.schemas import Jeton, UtilisateurCreation, UtilisateurSortie
from app.securite import creer_jeton_acces, hacher_mot_de_passe, verifier_mot_de_passe

router = APIRouter(tags=["Authentification"])


@router.post("/signup", response_model=UtilisateurSortie, status_code=status.HTTP_201_CREATED)
def inscription(donnees: UtilisateurCreation, bd: BD):
    existe = bd.scalar(
        select(Utilisateur).where(
            or_(
                Utilisateur.email == donnees.email.lower(),
                Utilisateur.nom_utilisateur == donnees.nom_utilisateur,
            )
        )
    )
    if existe:
        raise HTTPException(status.HTTP_409_CONFLICT, "Email ou nom d'utilisateur déjà utilisé")
    utilisateur = Utilisateur(
        email=donnees.email.lower(),
        nom_utilisateur=donnees.nom_utilisateur,
        mot_de_passe_hache=hacher_mot_de_passe(donnees.mot_de_passe),
    )
    bd.add(utilisateur)
    bd.commit()
    bd.refresh(utilisateur)
    return utilisateur


@router.post("/login", response_model=Jeton)
def connexion(formulaire: Annotated[OAuth2PasswordRequestForm, Depends()], bd: BD):
    """Connexion (formulaire OAuth2 : `username` = email **ou** nom d'utilisateur)."""
    identifiant = formulaire.username.lower()
    utilisateur = bd.scalar(
        select(Utilisateur).where(
            or_(
                Utilisateur.email == identifiant,
                Utilisateur.nom_utilisateur == formulaire.username,
            )
        )
    )
    if utilisateur is None or not verifier_mot_de_passe(
        formulaire.password, utilisateur.mot_de_passe_hache
    ):
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Identifiants incorrects",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return Jeton(access_token=creer_jeton_acces(utilisateur.id))
