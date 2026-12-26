import csv
from pathlib import Path

import requests

from commun import DELAI, PLAN_B, VERIFIER_TLS, executer, param, planb

COLONNES = (
    "Nom",
    "Adresse IP",
    "Modèle",
    "Version",
    "État"
)

CHAMPS = (
    "hostname",
    "managementIpAddress",
    "platformId",
    "softwareVersion",
    "reachabilityStatus"
)

FICHIER_CSV = Path(__file__).resolve().parent / "inventaire.csv"

def jeton():
    """Demande un jeton d'authentification à Catalyst Center."""

    if PLAN_B:
        return planb("dnac_token.json")["Token"]

    r = requests.post(
        f"{param('DNAC_URL')}/dna/system/api/v1/auth/token",
        auth=(param("DNAC_USER"), param("DNAC_PASSWORD")),
        verify=VERIFIER_TLS,
        timeout=DELAI
    )

    r.raise_for_status()

    return r.json()["Token"]

def lire(chemin, token, fichier_planb):
    """Interroge une ressource API de Catalyst Center."""

    if PLAN_B:
        return planb(fichier_planb)["response"]

    r = requests.get(
        f"{param('DNAC_URL')}{chemin}",
        headers={
            "X-Auth-Token": token,
            "Accept": "application/json"
        },
        verify=VERIFIER_TLS,
        timeout=DELAI
    )

    r.raise_for_status()

    return r.json()["response"]


def equipements(token):
    """Récupère la liste des équipements du campus."""

    return lire(
        "/dna/intent/api/v1/network-device",
        token,
        "dnac_network_device.json"
    )

def lignes_inventaire(appareils):
    """Transforme les équipements en lignes de tableau."""

    return [
        [str(appareil.get(champ) or "N/A") for champ in CHAMPS]
        for appareil in appareils
    ]


def afficher_tableau(lignes):
    """Affiche un tableau avec des colonnes alignées."""

    largeurs = [
        max(len(valeur) for valeur in colonne)
        for colonne in zip(COLONNES, *lignes)
    ]

    def afficher_ligne(ligne):
        print(" | ".join(
            valeur.ljust(largeur)
            for valeur, largeur in zip(ligne, largeurs)
        ))

    afficher_ligne(COLONNES)
    print("-+-".join("-" * largeur for largeur in largeurs))

    for ligne in lignes:
        afficher_ligne(ligne)


def exporter_csv(lignes):
    """Exporte l'inventaire vers un fichier compatible Excel."""

    with FICHIER_CSV.open(
        "w", newline="", encoding="utf-8-sig"
    ) as fichier:
        writer = csv.writer(fichier, delimiter=";")
        writer.writerow(COLONNES)
        writer.writerows(lignes)

def main():
    token = jeton()
    appareils = equipements(token)
    lignes = lignes_inventaire(appareils)

    print("Mode :", "Plan B" if PLAN_B else "Sandbox réelle")
    print()

    afficher_tableau(lignes)
    exporter_csv(lignes)

    print(f"\n{len(appareils)} équipements")
    print(f"Fichier : {FICHIER_CSV.name}")


if __name__ == "__main__":
    executer(main)