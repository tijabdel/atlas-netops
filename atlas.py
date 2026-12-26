import argparse

import inventaire
import sante
import routeur
import datacenter

from commun import ETUDIANT, PLAN_B, executer


def etat():
    """Affiche l'état des ressources de l'étudiant."""

    print(f"État des ressources Atlas — {ETUDIANT}")
    print("Mode :", "Plan B" if PLAN_B else "Sandbox réelle")
    print()

    interface = routeur.lire_loopback()

    statut = "présente" if interface is not None else "absente"

    print(f"Routeur : {routeur.nom_loopback()} — {statut}")

    session = datacenter.connexion()

    try:
        tenant = datacenter.chercher_tenant(session)
        statut = "présent" if tenant is not None else "absent"

        print(f"Datacenter : {datacenter.nom_tenant()} — {statut}")

    finally:
        if session is not None:
            session.close()


def main():
    parser = argparse.ArgumentParser(
        description="Atlas NetOps — Outil d'automatisation réseau"
    )

    actions = {
        "inventaire": inventaire.main,
        "sante": sante.main,
        "etat": etat
    }

    parser.add_argument(
        "commande",
        choices=list(actions),
        help="Commande NetOps à exécuter"
    )

    args = parser.parse_args()

    actions[args.commande]()


if __name__ == "__main__":
    executer(main)