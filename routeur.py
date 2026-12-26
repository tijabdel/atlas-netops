import argparse
import requests

from commun import (
    DELAI, PLAN_B, VERIFIER_TLS, ETUDIANT,
    executer, param, planb, numero_etudiant
)

CHEMIN_INTERFACES = "ietf-interfaces:interfaces"
CHEMIN_HOSTNAME = "Cisco-IOS-XE-native:native/hostname"

HEADERS = {
    "Accept": "application/yang-data+json",
    "Content-Type": "application/yang-data+json"
}


def nom_loopback():
    return f"Loopback1{numero_etudiant():02d}"


def adresse_loopback():
    return f"10.100.{numero_etudiant()}.1"


def restconf(methode, chemin, corps=None):
    """Envoie une requête RESTCONF au routeur."""

    url = (
        f"https://{param('XE_HOST')}:"
        f"{param('XE_RESTCONF_PORT', '443')}"
        f"/restconf/data/{chemin}"
    )

    return requests.request(
        methode,
        url,
        auth=(param("XE_USER"), param("XE_PASSWORD")),
        headers=HEADERS,
        json=corps,
        verify=VERIFIER_TLS,
        timeout=DELAI
    )


def nom_routeur():
    """Récupère le hostname du routeur."""

    if PLAN_B:
        donnees = planb("restconf_hostname.json")
    else:
        r = restconf("GET", CHEMIN_HOSTNAME)
        r.raise_for_status()
        donnees = r.json()

    return donnees["Cisco-IOS-XE-native:hostname"]


def interfaces():
    """Récupère la configuration des interfaces."""

    if PLAN_B:
        donnees = planb("restconf_interfaces.json")
    else:
        r = restconf("GET", CHEMIN_INTERFACES)
        r.raise_for_status()
        donnees = r.json()

    return donnees["ietf-interfaces:interfaces"]["interface"]


def lire():
    """Affiche le routeur et ses interfaces."""

    print("Mode :", "Plan B" if PLAN_B else "Sandbox réelle")
    print("Routeur :", nom_routeur())
    print()

    print(f"{'Interface':<22} {'Adresse':<32} {'Active':<8} Description")
    print("-" * 85)

    for interface in interfaces():
        adresses = interface.get("ietf-ip:ipv4", {}).get("address", [])

        adresse = ", ".join(
            f"{a['ip']}/{a['netmask']}"
            for a in adresses
        ) or "Non assignée"

        nom = interface["name"]
        active = str(interface.get("enabled", False))
        description = interface.get("description", "")

        print(f"{nom:<22} {adresse:<32} {active:<8} {description}")


def main():
    parser = argparse.ArgumentParser(
        description="Gestion du routeur Atlas"
    )

    parser.add_argument(
        "action",
        choices=["lire"],
        nargs="?",
        default="lire"
    )

    args = parser.parse_args()

    if args.action == "lire":
        lire()


if __name__ == "__main__":
    executer(main)