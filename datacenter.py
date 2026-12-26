import argparse
import requests

from commun import (
    DELAI, PLAN_B, VERIFIER_TLS, ETUDIANT,
    executer, param, planb, numero_etudiant
)

from simulation import lire_objet, enregistrer_objet, supprimer_objet


def nom_tenant():
    return f"Atlas-{ETUDIANT}"


def sous_reseau():
    return f"10.1{numero_etudiant():02d}.1.1/24"


def requete(s, methode, chemin, **kwargs):
    """Envoie une requête HTTP vers APIC."""

    if PLAN_B:
        raise SystemExit("Aucune requête réelle autorisée en mode Plan B.")

    r = s.request(
        methode,
        f"{param('APIC_URL')}{chemin}",
        timeout=DELAI,
        **kwargs
    )

    r.raise_for_status()

    return r


def connexion():
    """Ouvre une session authentifiée avec APIC."""

    if PLAN_B:
        planb("aci_login.json")
        return None

    s = requests.Session()

    s.verify = VERIFIER_TLS
    s.headers.update({
        "Accept": "application/json",
        "Content-Type": "application/json"
    })

    corps = {
        "aaaUser": {
            "attributes": {
                "name": param("APIC_USER"),
                "pwd": param("APIC_PASSWORD")
            }
        }
    }

    requete(s, "POST", "/api/aaaLogin.json", json=corps)

    if "APIC-cookie" not in s.cookies.get_dict():
        s.close()
        raise SystemExit("Cookie APIC absent après authentification.")

    return s


def attributs_tenants(s):
    """Récupère les attributs des tenants."""

    if PLAN_B:
        donnees = planb("aci_tenants.json")
    else:
        donnees = requete(
            s, "GET", "/api/class/fvTenant.json"
        ).json()

    tenants = [
        objet["fvTenant"]["attributes"]
        for objet in donnees["imdata"]
    ]

    if PLAN_B:
        tenants = [
            t for t in tenants
            if t["name"] != nom_tenant()
        ]

        objet = lire_objet("datacenter")

        if objet is not None:
            tenants.append(objet["fvTenant"]["attributes"])

    return tenants


def lister_tenants(s):
    """Renvoie la liste des noms des tenants."""

    return [t["name"] for t in attributs_tenants(s)]


def lister(s):
    tenants = lister_tenants(s)
    print(f"{len(tenants)} tenants sur l'APIC :")
    print(", ".join(tenants))


def main():
    parser = argparse.ArgumentParser(
        description="Gestion du datacenter Atlas"
    )

    parser.add_argument(
        "action",
        choices=["lister"],
        nargs="?",
        default="lister"
    )

    args = parser.parse_args()
    s = connexion()

    try:
        print("Mode :", "Plan B" if PLAN_B else "Sandbox réelle")
        lister(s)
    finally:
        if s is not None:
            s.close()


if __name__ == "__main__":
    executer(main)