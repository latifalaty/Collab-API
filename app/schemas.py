"""Schémas Pydantic : validation des entrées et forme des sorties."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.modeles import Role, StatutTache


class ModeleORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------- Authentification / Utilisateurs ----------
class UtilisateurCreation(BaseModel):
    email: EmailStr
    nom_utilisateur: str = Field(min_length=3, max_length=50, pattern=r"^[A-Za-z0-9_.-]+$")
    mot_de_passe: str = Field(min_length=8, max_length=64)


class UtilisateurSortie(ModeleORM):
    id: int
    email: EmailStr
    nom_utilisateur: str
    date_inscription: datetime


class Jeton(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---------- Projets ----------
class ProjetCreation(BaseModel):
    titre: str = Field(min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=5000)


class ProjetMiseAJour(ProjetCreation):
    """PUT = remplacement complet : mêmes champs que la création."""


class ProjetSortie(ModeleORM):
    id: int
    titre: str
    description: str | None
    date_creation: datetime
    proprietaire_id: int


class MembreCreation(BaseModel):
    utilisateur_id: int
    role: Literal["contributeur", "visiteur"] = "contributeur"


class MembreSortie(ModeleORM):
    utilisateur_id: int
    role: Role
    utilisateur: UtilisateurSortie


# ---------- Tâches ----------
class TacheCreation(BaseModel):
    titre: str = Field(min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=5000)
    statut: StatutTache = StatutTache.a_faire
    assigne_id: int | None = None


class TacheMiseAJour(TacheCreation):
    """PUT = remplacement complet."""


class TacheSortie(ModeleORM):
    id: int
    titre: str
    description: str | None
    statut: StatutTache
    date_creation: datetime
    projet_id: int
    assigne_id: int | None


# ---------- Commentaires ----------
class CommentaireCreation(BaseModel):
    texte: str = Field(min_length=1, max_length=2000)


class CommentaireSortie(ModeleORM):
    id: int
    texte: str
    date: datetime
    tache_id: int
    auteur: UtilisateurSortie
