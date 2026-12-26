import json
from pathlib import Path

from commun import ETUDIANT

FICHIER_ETAT = (
    Path(__file__).resolve().parent
    / f".atlas_planb_{ETUDIANT}.json"
)


def lire_etat():
    """Charge l'état de la simulation locale."""

    if not FICHIER_ETAT.exists():
        return {}

    return json.loads(
        FICHIER_ETAT.read_text(encoding="utf-8")
    )


def enregistrer_etat(etat):
    """Sauvegarde l'état local."""

    if not etat:
        FICHIER_ETAT.unlink(missing_ok=True)
        return

    FICHIER_ETAT.write_text(
        json.dumps(etat, indent=4, ensure_ascii=False),
        encoding="utf-8"
    )


def lire_objet(cle):
    return lire_etat().get(cle)


def enregistrer_objet(cle, objet):
    etat = lire_etat()
    etat[cle] = objet
    enregistrer_etat(etat)


def supprimer_objet(cle):
    etat = lire_etat()
    etat.pop(cle, None)
    enregistrer_etat(etat)