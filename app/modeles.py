import enum
from datetime import datetime, timezone

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.base_de_donnees import Base


def maintenant() -> datetime:
    return datetime.now(timezone.utc)


class Role(str, enum.Enum):
    proprietaire = "proprietaire"
    contributeur = "contributeur"
    visiteur = "visiteur"


class StatutTache(str, enum.Enum):
    a_faire = "a_faire"
    en_cours = "en_cours"
    termine = "termine"


class Utilisateur(Base):
    __tablename__ = "utilisateurs"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    nom_utilisateur: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    mot_de_passe_hache: Mapped[str] = mapped_column(String(255))
    date_inscription: Mapped[datetime] = mapped_column(DateTime, default=maintenant)


class Projet(Base):
    __tablename__ = "projets"

    id: Mapped[int] = mapped_column(primary_key=True)
    titre: Mapped[str] = mapped_column(String(150))
    description: Mapped[str | None] = mapped_column(Text, default=None)
    date_creation: Mapped[datetime] = mapped_column(DateTime, default=maintenant)
    proprietaire_id: Mapped[int] = mapped_column(ForeignKey("utilisateurs.id"), index=True)

    proprietaire: Mapped[Utilisateur] = relationship()
    membres: Mapped[list["MembreProjet"]] = relationship(
        back_populates="projet", cascade="all, delete-orphan"
    )
    taches: Mapped[list["Tache"]] = relationship(
        back_populates="projet", cascade="all, delete-orphan"
    )


class MembreProjet(Base):
    """Association Utilisateur <-> Projet porteuse du rôle (contributeur / visiteur)."""

    __tablename__ = "membres_projet"
    __table_args__ = (UniqueConstraint("projet_id", "utilisateur_id"),)

    projet_id: Mapped[int] = mapped_column(
        ForeignKey("projets.id", ondelete="CASCADE"), primary_key=True
    )
    utilisateur_id: Mapped[int] = mapped_column(ForeignKey("utilisateurs.id"), primary_key=True)
    role: Mapped[Role] = mapped_column(Enum(Role), default=Role.visiteur)

    projet: Mapped[Projet] = relationship(back_populates="membres")
    utilisateur: Mapped[Utilisateur] = relationship()


class Tache(Base):
    __tablename__ = "taches"

    id: Mapped[int] = mapped_column(primary_key=True)
    titre: Mapped[str] = mapped_column(String(150))
    description: Mapped[str | None] = mapped_column(Text, default=None)
    statut: Mapped[StatutTache] = mapped_column(
        Enum(StatutTache), default=StatutTache.a_faire, index=True
    )
    date_creation: Mapped[datetime] = mapped_column(DateTime, default=maintenant)
    projet_id: Mapped[int] = mapped_column(ForeignKey("projets.id", ondelete="CASCADE"), index=True)
    assigne_id: Mapped[int | None] = mapped_column(
        ForeignKey("utilisateurs.id"), default=None, index=True
    )

    projet: Mapped[Projet] = relationship(back_populates="taches")
    assigne: Mapped[Utilisateur | None] = relationship()
    commentaires: Mapped[list["Commentaire"]] = relationship(
        back_populates="tache", cascade="all, delete-orphan"
    )


class Commentaire(Base):
    __tablename__ = "commentaires"

    id: Mapped[int] = mapped_column(primary_key=True)
    texte: Mapped[str] = mapped_column(Text)
    date: Mapped[datetime] = mapped_column(DateTime, default=maintenant)
    tache_id: Mapped[int] = mapped_column(ForeignKey("taches.id", ondelete="CASCADE"), index=True)
    auteur_id: Mapped[int] = mapped_column(ForeignKey("utilisateurs.id"))

    tache: Mapped[Tache] = relationship(back_populates="commentaires")
    auteur: Mapped[Utilisateur] = relationship()
