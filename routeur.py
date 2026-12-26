import xml

from ncclient import manager
from lxml import etree
import argparse
import requests
from simulation import lire_objet, enregistrer_objet, supprimer_objet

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

    if PLAN_B:
        raise SystemExit("Aucune requête réelle autorisée en mode Plan B.")
    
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
        liste = donnees["ietf-interfaces:interfaces"]["interface"]

        liste = [
            interface for interface in liste
            if interface["name"] != nom_loopback()
        ]

        objet = lire_objet("routeur")

        if objet is not None:
            liste.append(objet)

        return liste

    r = restconf("GET", CHEMIN_INTERFACES)
    r.raise_for_status()

    return r.json()["ietf-interfaces:interfaces"]["interface"]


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


def chemin_loopback():
    return f"{CHEMIN_INTERFACES}/interface={nom_loopback()}"


def lire_loopback():
    """Recherche uniquement la Loopback de l'étudiant."""

    return next(
        (
            interface for interface in interfaces()
            if interface["name"] == nom_loopback()
        ),
        None
    )


def verifier():
    """Vérifie la configuration de la Loopback."""

    interface = lire_loopback()

    if interface is None:
        print(f"{nom_loopback()} : absente")
        return False

    adresses = interface.get(
        "ietf-ip:ipv4", {}
    ).get("address", [])

    adresse_correcte = any(
        a.get("ip") == adresse_loopback()
        and a.get("netmask") == "255.255.255.255"
        for a in adresses
    )

    conforme = (
        adresse_correcte
        and interface.get("enabled") is True
        and interface.get("type") == "iana-if-type:softwareLoopback"
        and interface.get("description")
        == f"Projet Atlas - etudiant {ETUDIANT}"
    )

    if conforme:
        print(
            f"Vérification : {nom_loopback()} "
            f"{adresse_loopback()}/32 "
            f'- "Projet Atlas - etudiant {ETUDIANT}"'
        )
    else:
        print(f"{nom_loopback()} : configuration non conforme")

    return conforme


def creer():
    """Crée ou réapplique la configuration de la Loopback."""

    description = f"Projet Atlas - etudiant {ETUDIANT}"
    existante = lire_loopback()

    if existante and existante.get("description") != description:
        raise SystemExit("Interface existante : modification refusée.")

    corps = {
        "ietf-interfaces:interface": {
            "name": nom_loopback(),
            "description": description,
            "type": "iana-if-type:softwareLoopback",
            "enabled": True,
            "ietf-ip:ipv4": {
                "address": [
                    {
                        "ip": adresse_loopback(),
                        "netmask": "255.255.255.255"
                    }
                ]
            }
        }
    }

    if PLAN_B:
        enregistrer_objet(
            "routeur",
            corps["ietf-interfaces:interface"]
        )

        etat = "déjà présente" if existante else "créée"
        print(f"[Plan B] {nom_loopback()} : {etat}")

    else:
        r = restconf("PUT", chemin_loopback(), corps)
        r.raise_for_status()

        etat = "créée" if r.status_code == 201 else "déjà présente"
        print(f"{nom_loopback()} : {etat} (HTTP {r.status_code})")

    if not verifier():
        raise SystemExit("Échec de la vérification.")

def netconf():
    """Lit la configuration de la Loopback avec NETCONF."""

    if PLAN_B:
        interface = lire_loopback()

        if interface is None:
            print(f"[Plan B] {nom_loopback()} : absente")
            return

        racine = etree.fromstring(
            planb("netconf_loopback.xml").encode("utf-8")
        )

        ns = {
            "i": "urn:ietf:params:xml:ns:yang:ietf-interfaces",
            "ip": "urn:ietf:params:xml:ns:yang:ietf-ip"
        }

        element = racine.find(".//i:interface", ns)
        adresse = interface["ietf-ip:ipv4"]["address"][0]

        element.find("i:name", ns).text = interface["name"]
        element.find("i:description", ns).text = interface["description"]
        element.find("ip:ipv4/ip:address/ip:ip", ns).text = adresse["ip"]
        element.find("ip:ipv4/ip:address/ip:netmask", ns).text = adresse["netmask"]

        xml = etree.tostring(racine, encoding="unicode")

        print("[Plan B] Réponse XML simulée à partir du modèle fourni.")

    else:
        filtre = f"""
        <interfaces xmlns="urn:ietf:params:xml:ns:yang:ietf-interfaces">
            <interface>
                <name>{nom_loopback()}</name>
            </interface>
        </interfaces>
        """

        with manager.connect(
            host=param("XE_HOST"),
            port=int(param("XE_NETCONF_PORT", "830")),
            username=param("XE_USER"),
            password=param("XE_PASSWORD"),
            hostkey_verify=True,
            allow_agent=False,
            look_for_keys=False,
            timeout=DELAI,
            device_params={"name": "iosxe"}
        ) as session:

            reponse = session.get_config(
                source="running",
                filter=("subtree", filtre)
            )

            xml = reponse.xml

    racine = etree.fromstring(xml.encode("utf-8"))

    print(etree.tostring(
        racine,
        pretty_print=True,
        encoding="unicode"
    ))

def supprimer():
    """Supprime uniquement la Loopback de l'étudiant."""

    interface = lire_loopback()

    if interface is None:
        print(f"{nom_loopback()} : déjà absente")
        return

    if interface.get("description") != f"Projet Atlas - etudiant {ETUDIANT}":
        raise SystemExit("Interface non autorisée : suppression refusée.")

    if PLAN_B:
        supprimer_objet("routeur")
        print(f"[Plan B] {nom_loopback()} : supprimée")

    else:
        r = restconf("DELETE", chemin_loopback())
        r.raise_for_status()

        print(f"{nom_loopback()} : supprimée (HTTP {r.status_code})")

    if lire_loopback() is not None:
        raise SystemExit("Échec de la vérification après suppression.")

    print("Vérification : interface absente.")

def main():
    parser = argparse.ArgumentParser(
        description="Gestion du routeur Atlas"
    )

    actions = {
        "lire": lire,
        "creer": creer,
        "verifier": verifier,
        "netconf": netconf,
        "supprimer": supprimer
    }

    parser.add_argument(
        "action",
        choices=list(actions),
        nargs="?"
    )

    args = parser.parse_args()

    if args.action:
        actions[args.action]()
    else:
        lire()
        creer()
        verifier()
        netconf()


if __name__ == "__main__":
    executer(main)