"""Hachage des mots de passe (bcrypt) et gestion des jetons JWT."""
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.config import parametres


def hacher_mot_de_passe(mot_de_passe: str) -> str:
    return bcrypt.hashpw(
        mot_de_passe.encode(), bcrypt.gensalt(rounds=parametres.tours_bcrypt)
    ).decode()


def verifier_mot_de_passe(mot_de_passe: str, hache: str) -> bool:
    return bcrypt.checkpw(mot_de_passe.encode(), hache.encode())


def creer_jeton_acces(utilisateur_id: int) -> str:
    expiration = datetime.now(timezone.utc) + timedelta(
        minutes=parametres.duree_expiration_jeton_minutes
    )
    contenu = {"sub": str(utilisateur_id), "exp": expiration}
    return jwt.encode(contenu, parametres.cle_secrete, algorithm=parametres.algorithme)


def decoder_jeton_acces(jeton: str) -> int | None:
    """Retourne l'id utilisateur, ou None si le jeton est invalide ou expiré."""
    try:
        contenu = jwt.decode(jeton, parametres.cle_secrete, algorithms=[parametres.algorithme])
        return int(contenu["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        return None
