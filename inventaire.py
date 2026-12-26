import requests

from commun import DELAI, PLAN_B, VERIFIER_TLS, executer, param, planb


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

def main():
    token = jeton()
    appareils = equipements(token)

    for appareil in appareils:
        print(appareil["hostname"])

    print(f"\nTotal : {len(appareils)} équipements")


if __name__ == "__main__":
    executer(main)