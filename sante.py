from datetime import datetime
from pathlib import Path
from commun import PLAN_B, executer
from inventaire import jeton, lire, equipements

SEUIL_SANTE = 80
FICHIER_RAPPORT = Path(__file__).resolve().parent / "rapport_sante.md"

def collecter(token):
    """Collecte les données de supervision du campus."""

    return {
        "reseau": lire(
            "/dna/intent/api/v1/network-health",
            token,
            "dnac_network_health.json"
        ),
        "clients": lire(
            "/dna/intent/api/v1/client-health",
            token,
            "dnac_client_health.json"
        ),
        "incidents": lire(
            "/dna/intent/api/v1/issues",
            token,
            "dnac_issues.json"
        ),
        "equipements": equipements(token)
    }

def incidents_ouverts(incidents):
    """Filtre les incidents actifs et les trie par priorité."""

    priorites = {"P1": 1, "P2": 2, "P3": 3, "P4": 4}

    actifs = [
        incident for incident in incidents
        if incident.get("status", "").lower() == "active"
    ]

    return sorted(
        actifs,
        key=lambda incident: priorites.get(
            incident.get("priority"), 99
        )
    )


def generer_alertes(donnees):
    """Génère les alertes selon les trois règles."""

    alertes = []

    score = donnees["reseau"][0]["healthScore"]

    if score < SEUIL_SANTE:
        alertes.append(
            f"Santé du réseau à {score}, sous le seuil de {SEUIL_SANTE}"
        )

    injoignables = [
        appareil["hostname"]
        for appareil in donnees["equipements"]
        if appareil.get("reachabilityStatus", "").lower()
        == "unreachable"
    ]

    if injoignables:
        alertes.append(
            "Équipements injoignables : " + ", ".join(injoignables)
        )

    critiques = [
        incident
        for incident in incidents_ouverts(donnees["incidents"])
        if incident.get("priority") in ("P1", "P2")
    ]

    if critiques:
        alertes.append(
            f"{len(critiques)} incident(s) actif(s) de priorité P1 ou P2"
        )

    return alertes

def generer_rapport(donnees):
    """Construit le rapport Markdown de supervision."""

    date = datetime.now().strftime("%d/%m/%Y %H:%M")
    reseau = donnees["reseau"][0]
    alertes = generer_alertes(donnees)

    mode = "Plan B" if PLAN_B else "Sandbox réelle"

    lignes = [
        f"# État du campus Atlas · {date}",
        "",
        f"Mode : {mode}",
        f"Seuil de santé : {SEUIL_SANTE}",
        "",
        "## Alertes",
        ""
    ]

    if alertes:
        lignes.extend(f"- {alerte}" for alerte in alertes)
    else:
        lignes.append("- Aucune alerte.")

    # Partie 2 : équipements
    lignes.extend([
        "",
        "## Équipements",
        "",
        f"- Score global : {reseau['healthScore']}/100",
        f"- Total surveillé : {reseau['totalCount']}",
        f"- Bonne santé : {reseau['goodCount']}",
        f"- Santé moyenne : {reseau['fairCount']}",
        f"- Mauvaise santé : {reseau['badCount']}",
        "",
        "| Nom | Adresse IP | État |",
        "|---|---|---|"
    ])

    for appareil in donnees["equipements"]:
        lignes.append(
            f"| {appareil['hostname']} "
            f"| {appareil['managementIpAddress']} "
            f"| {appareil['reachabilityStatus']} |"
        )

    # Partie 3 : clients
    lignes.extend([
        "",
        "## Clients",
        "",
        "| Catégorie | Nombre | Score |",
        "|---|---|---|"
    ])

    for detail in donnees["clients"][0]["scoreDetail"]:
        categorie = detail["scoreCategory"]["value"]
        nombre = detail["clientCount"]
        score = detail["scoreValue"]

        score_affiche = "Aucun client" if score == -1 else str(score)

        lignes.append(
            f"| {categorie} | {nombre} | {score_affiche} |"
        )

    # Partie 4 : incidents actifs
    lignes.extend([
        "",
        "## Incidents ouverts",
        ""
    ])

    incidents = incidents_ouverts(donnees["incidents"])

    if incidents:
        lignes.extend([
            "| Priorité | Incident | État |",
            "|---|---|---|"
        ])

        for incident in incidents:
            lignes.append(
                f"| {incident['priority']} "
                f"| {incident['name']} "
                f"| {incident['status']} |"
            )
    else:
        lignes.append("- Aucun incident ouvert.")

    return "\n".join(lignes) + "\n"

def main():
    token = jeton()
    donnees = collecter(token)

    rapport = generer_rapport(donnees)

    FICHIER_RAPPORT.write_text(
        rapport,
        encoding="utf-8"
    )

    print("Mode :", "Plan B" if PLAN_B else "Sandbox réelle")
    print(f"Rapport généré : {FICHIER_RAPPORT.name}")


if __name__ == "__main__":
    executer(main)