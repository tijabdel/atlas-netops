from commun import PLAN_B, executer
from inventaire import jeton, lire, equipements

SEUIL_SANTE = 80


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

def main():
    token = jeton()
    donnees = collecter(token)
    alertes = generer_alertes(donnees)

    print("Mode :", "Plan B" if PLAN_B else "Sandbox réelle")
    print("Alertes :")

    if alertes:
        for alerte in alertes:
            print("-", alerte)
    else:
        print("Aucune alerte.")


if __name__ == "__main__":
    executer(main)