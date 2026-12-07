"""Pagination réutilisable (bonus) : ?decalage=0&limite=20 -> {elements,total,decalage,limite}."""
from dataclasses import dataclass
from typing import Annotated, Generic, TypeVar

from fastapi import Depends, Query
from pydantic import BaseModel
from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

T = TypeVar("T")


@dataclass
class Pagination:
    decalage: int
    limite: int


def obtenir_pagination(
    decalage: int = Query(0, ge=0, description="Nombre d'éléments à sauter"),
    limite: int = Query(20, ge=1, le=100, description="Taille de page (max 100)"),
) -> Pagination:
    return Pagination(decalage, limite)


Paginee = Annotated[Pagination, Depends(obtenir_pagination)]


class Page(BaseModel, Generic[T]):
    elements: list[T]
    total: int
    decalage: int
    limite: int


def paginer(bd: Session, requete: Select, pagination: Pagination) -> dict:
    total = bd.scalar(select(func.count()).select_from(requete.order_by(None).subquery())) or 0
    elements = list(bd.scalars(requete.offset(pagination.decalage).limit(pagination.limite)))
    return {
        "elements": elements,
        "total": total,
        "decalage": pagination.decalage,
        "limite": pagination.limite,
    }
