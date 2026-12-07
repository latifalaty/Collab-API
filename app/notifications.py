"""Notifications simulées (bonus) : un « email fictif » écrit dans les logs."""
import logging

from app.modeles import Commentaire, Projet, Tache, Utilisateur

journal = logging.getLogger("app.notifications")


def _envoyer(destinataire: Utilisateur, objet: str) -> None:
    journal.info("[EMAIL FICTIF] destinataire=%s objet=%s", destinataire.email, objet)


def notifier_tache_assignee(tache: Tache, assigne: Utilisateur, acteur: Utilisateur) -> None:
    if assigne.id != acteur.id:
        _envoyer(assigne, f"{acteur.nom_utilisateur} vous a assigné la tâche « {tache.titre} »")


def notifier_commentaire_ajoute(tache: Tache, commentaire: Commentaire, auteur: Utilisateur) -> None:
    destinataires = {tache.projet.proprietaire_id: tache.projet.proprietaire}
    if tache.assigne:
        destinataires[tache.assigne.id] = tache.assigne
    for destinataire in destinataires.values():
        if destinataire.id != auteur.id:
            _envoyer(
                destinataire,
                f"Nouveau commentaire de {auteur.nom_utilisateur} sur « {tache.titre} »",
            )


def notifier_membre_ajoute(projet: Projet, membre: Utilisateur, role: str, acteur: Utilisateur) -> None:
    _envoyer(
        membre,
        f"{acteur.nom_utilisateur} vous a ajouté au projet « {projet.titre} » ({role})",
    )
