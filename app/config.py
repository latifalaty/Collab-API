"""Configuration centralisée (surchargeable par variables d'environnement)."""
import os


class Parametres:
    url_base_de_donnees: str = os.getenv("URL_BASE_DE_DONNEES", "sqlite:///./projets.db")
    cle_secrete: str = os.getenv(
        "CLE_SECRETE", "cle-de-developpement-a-remplacer-en-production-0123456789"
    )
    algorithme: str = "HS256"
    duree_expiration_jeton_minutes: int = int(os.getenv("DUREE_EXPIRATION_JETON_MIN", "60"))
    tours_bcrypt: int = int(os.getenv("TOURS_BCRYPT", "12"))  # abaissé dans les tests


parametres = Parametres()
