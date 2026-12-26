from pathlib import Path

import requests

import sante
from commun import PLAN_B, ETUDIANT, DELAI, param, executer


def envoyer_rapport():
    if PLAN_B:
        raise SystemExit(
            "Envoi Webex desactive en mode Plan B."
        )

    token = param("WEBEX_TOKEN")
    room_id = param("WEBEX_ROOM_ID")

    # Generer un nouveau rapport de sante
    sante.main()

    fichier = Path(__file__).resolve().parent / "rapport_sante.md"
    rapport = fichier.read_text(encoding="utf-8")

    # Envoyer le rapport vers Webex
    reponse = requests.post(
        "https://webexapis.com/v1/messages",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        },
        json={
            "roomId": room_id,
            "markdown": (
                f"## Notification NetOps Atlas - {ETUDIANT}\n\n"
                + rapport
            )
        },
        timeout=DELAI
    )

    reponse.raise_for_status()

    print(f"Rapport envoye sur Webex (HTTP {reponse.status_code}).")


if __name__ == "__main__":
    executer(envoyer_rapport)