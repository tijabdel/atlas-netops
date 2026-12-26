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

def deployer():
    """Déploie la Loopback et le tenant ACI."""

    print(f"Déploiement de l'application Atlas — {ETUDIANT}")
    print("Mode :", "Plan B" if PLAN_B else "Sandbox réelle")
    print()

    session = datacenter.connexion()

    try:
        # Contrôle des ressources avant toute modification
        interface = routeur.lire_loopback()
        tenant = datacenter.chercher_tenant(session)

        if interface and interface.get("description") != (
            f"Projet Atlas - etudiant {ETUDIANT}"
        ):
            raise SystemExit("Interface existante non autorisée.")

        if tenant and tenant.get("descr") != (
            f"Projet NetOps, etudiant {ETUDIANT}"
        ):
            raise SystemExit("Tenant existant non autorisé.")

        print("1/3 — Routeur")
        routeur.creer()

        print("\n2/3 — Datacenter")
        datacenter.deployer(session)

        print("\n3/3 — Vérification : conforme")

    finally:
        if session is not None:
            session.close()


def nettoyer():
    """Supprime les deux ressources de manière idempotente."""

    print(f"Nettoyage des ressources Atlas — {ETUDIANT}")
    print("Mode :", "Plan B" if PLAN_B else "Sandbox réelle")
    print()

    erreurs = []

    print("1/2 — Routeur")

    try:
        executer(routeur.supprimer)
    except SystemExit as erreur:
        erreurs.append(f"Routeur : {erreur}")

    print("\n2/2 — Datacenter")

    session = None

    try:
        session = executer(datacenter.connexion)
        executer(datacenter.supprimer, session)
    except SystemExit as erreur:
        erreurs.append(f"Datacenter : {erreur}")
    finally:
        if session is not None:
            session.close()

    if erreurs:
        raise SystemExit("\n".join(erreurs))

    print("\nNettoyage terminé.")

def main():
    parser = argparse.ArgumentParser(
        description="Atlas NetOps — Outil d'automatisation réseau",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Commandes disponibles :
  inventaire   Inventorier les équipements du campus
  sante        Générer le rapport de santé du réseau
  deployer     Déployer la Loopback et le tenant ACI
  etat         Vérifier la présence des ressources Atlas
  nettoyer     Supprimer les ressources Atlas
"""
    )

    actions = {
        "inventaire": inventaire.main,
        "sante": sante.main,
        "deployer": deployer,
        "etat": etat,
        "nettoyer": nettoyer,
    }

    parser.add_argument(
        "commande",
        choices=actions.keys(),
        help="Commande NetOps à exécuter"
    )

    args = parser.parse_args()
    actions[args.commande]()


if __name__ == "__main__":
    executer(main)