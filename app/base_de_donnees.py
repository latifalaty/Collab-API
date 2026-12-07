"""Moteur SQLAlchemy, session et classe de base des modèles."""
from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import parametres

_arguments_connexion = (
    {"check_same_thread": False} if parametres.url_base_de_donnees.startswith("sqlite") else {}
)
moteur = create_engine(parametres.url_base_de_donnees, connect_args=_arguments_connexion)
SessionLocale = sessionmaker(bind=moteur, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def obtenir_bd() -> Iterator[Session]:
    bd = SessionLocale()
    try:
        yield bd
    finally:
        bd.close()
