"""Point d'entrée : `uvicorn app.main:app --reload` puis http://127.0.0.1:8000/docs"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.base_de_donnees import Base, moteur
from app.routeurs import authentification, commentaires, projets, taches, utilisateurs

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def cycle_de_vie(_: FastAPI):
    Base.metadata.create_all(bind=moteur) 
    yield


app = FastAPI(
    title="API de projets collaboratifs",
    description="Projets, tâches, commentaires et droits d'accès (propriétaire / contributeur / visiteur).",
    version="1.0.0",
    lifespan=cycle_de_vie,
)

for module in (authentification, utilisateurs, projets, taches, commentaires):
    app.include_router(module.router)


@app.get("/health", tags=["Santé"])
def sante():
    return {"statut": "ok"}
