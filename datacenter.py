import argparse
import requests

TYPES_OBJETS = {
    "fvCtx": "VRF",
    "fvBD": "Bridge Domain",
    "fvAEPg": "EPG",
    "vzBrCP": "Contrat"
}

OBJETS_ATTENDUS = {
    ("fvCtx", "vrf-prod"),
    ("fvBD", "bd-boutique"),
    ("fvAEPg", "web"),
    ("fvAEPg", "db"),
    ("vzBrCP", "web-vers-db")
}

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

def objet(classe, attributs, *enfants):
    """Construit un objet du modèle ACI."""

    contenu = {"attributes": attributs}

    if enfants:
        contenu["children"] = list(enfants)

    return {classe: contenu}


def modele_tenant():
    """Construit l'infrastructure complète du tenant Atlas."""

    vrf = objet(
        "fvCtx", {"name": "vrf-prod"}
    )

    bd = objet(
        "fvBD", {"name": "bd-boutique"},
        objet("fvRsCtx", {"tnFvCtxName": "vrf-prod"}),
        objet("fvSubnet", {"ip": sous_reseau()})
    )

    filtre = objet(
        "vzFilter", {"name": "postgresql"},
        objet("vzEntry", {
            "name": "tcp-5432",
            "etherT": "ip",
            "prot": "tcp",
            "dFromPort": "5432",
            "dToPort": "5432"
        })
    )

    contrat = objet(
        "vzBrCP", {"name": "web-vers-db"},
        objet(
            "vzSubj", {"name": "sql"},
            objet("vzRsSubjFiltAtt", {
                "tnVzFilterName": "postgresql"
            })
        )
    )

    web = objet(
        "fvAEPg", {"name": "web"},
        objet("fvRsBd", {"tnFvBDName": "bd-boutique"}),
        objet("fvRsCons", {"tnVzBrCPName": "web-vers-db"})
    )

    db = objet(
        "fvAEPg", {"name": "db"},
        objet("fvRsBd", {"tnFvBDName": "bd-boutique"}),
        objet("fvRsProv", {"tnVzBrCPName": "web-vers-db"})
    )

    application = objet(
        "fvAp", {"name": "boutique"},
        web, db
    )

    return objet(
        "fvTenant",
        {
            "name": nom_tenant(),
            "descr": f"Projet NetOps, etudiant {ETUDIANT}"
        },
        vrf, bd, filtre, contrat, application
    )

def chercher_tenant(s):
    """Recherche uniquement le tenant de l'étudiant."""

    return next(
        (
            tenant for tenant in attributs_tenants(s)
            if tenant["name"] == nom_tenant()
        ),
        None
    )


def chemin_tenant():
    return f"/api/mo/uni/tn-{nom_tenant()}.json"


def parcourir_objets(modele):
    """Parcourt récursivement les objets ACI."""

    for classe, contenu in modele.items():
        yield classe, contenu["attributes"]

        for enfant in contenu.get("children", []):
            yield from parcourir_objets(enfant)


def contenu_tenant(s):
    """Relit les cinq objets principaux du tenant."""

    if PLAN_B:
        modele = lire_objet("datacenter")

        if modele is None:
            return []

        return [
            (classe, attributs["name"])
            for classe, attributs in parcourir_objets(modele)
            if classe in TYPES_OBJETS
        ]

    r = requete(
        s, "GET", chemin_tenant(),
        params={
            "query-target": "subtree",
            "target-subtree-class": "fvCtx,fvBD,fvAEPg,vzBrCP"
        }
    )

    return [
        (classe, contenu["attributes"]["name"])
        for objet_aci in r.json()["imdata"]
        for classe, contenu in objet_aci.items()
        if classe in TYPES_OBJETS
    ]

def verifier_relations(s):
    """Vérifie les liens et le filtre de l'application."""

    if PLAN_B:
        conforme = lire_objet("datacenter") == modele_tenant()
        print("Modèle simulé :", "conforme" if conforme else "non conforme")
        return conforme

    r = requete(
        s, "GET", chemin_tenant(),
        params={
            "query-target": "subtree",
            "target-subtree-class": (
                "fvSubnet,fvRsCtx,fvRsBd,fvRsCons,"
                "fvRsProv,vzEntry,vzRsSubjFiltAtt"
            )
        }
    )

    objets = {
        (classe, contenu["attributes"]["dn"]): contenu["attributes"]
        for element in r.json()["imdata"]
        for classe, contenu in element.items()
    }

    prefixe = f"uni/tn-{nom_tenant()}"

    attendus = [
        ("fvSubnet", f"BD-bd-boutique/subnet-[{sous_reseau()}]",
         {"ip": sous_reseau()}),

        ("fvRsCtx", "BD-bd-boutique/rsctx",
         {"tnFvCtxName": "vrf-prod"}),

        ("fvRsBd", "ap-boutique/epg-web/rsbd",
         {"tnFvBDName": "bd-boutique"}),

        ("fvRsBd", "ap-boutique/epg-db/rsbd",
         {"tnFvBDName": "bd-boutique"}),

        ("fvRsCons", "ap-boutique/epg-web/rscons-web-vers-db",
         {"tnVzBrCPName": "web-vers-db"}),

        ("fvRsProv", "ap-boutique/epg-db/rsprov-web-vers-db",
         {"tnVzBrCPName": "web-vers-db"}),

        ("vzRsSubjFiltAtt",
         "brc-web-vers-db/subj-sql/rssubjFiltAtt-postgresql",
         {"tnVzFilterName": "postgresql"}),

        ("vzEntry", "flt-postgresql/e-tcp-5432",
         {"prot": "tcp", "dFromPort": "5432", "dToPort": "5432"})
    ]

    valides = 0

    for classe, chemin, attributs in attendus:
        trouve = objets.get((classe, f"{prefixe}/{chemin}"), {})

        if all(trouve.get(k) == v for k, v in attributs.items()):
            valides += 1
        else:
            print(f"Non conforme : {chemin}")

    print(f"Relations validées : {valides}/{len(attendus)}")

    return valides == len(attendus)

def verifier(s):
    """Vérifie les objets principaux du tenant."""

    if chercher_tenant(s) is None:
        print(f"{nom_tenant()} : absent")
        return False

    objets = contenu_tenant(s)

    print(f"Vérification de {nom_tenant()} :")

    for classe, nom in objets:
        print(f"  {TYPES_OBJETS[classe]:<15} {nom}")

    conforme = (
        set(objets) == OBJETS_ATTENDUS
        and len(objets) == len(OBJETS_ATTENDUS)
    )
    conforme = verifier_relations(s) and conforme
    print("Configuration :", "conforme" if conforme else "non conforme")

    return conforme


def deployer(s):
    """Déploie le tenant complet en une seule requête POST."""

    existant = chercher_tenant(s)
    description = f"Projet NetOps, etudiant {ETUDIANT}"

    if existant and existant.get("descr") != description:
        raise SystemExit("Tenant existant : modification refusée.")

    modele = modele_tenant()

    if PLAN_B:
        enregistrer_objet("datacenter", modele)
        etat = "déjà présent" if existant else "déployé"
        print(f"[Plan B] {nom_tenant()} : {etat}")

    else:
        r = requete(s, "POST", "/api/mo/uni.json", json=modele)

        etat = "déjà présent" if existant else "déployé"
        print(f"{nom_tenant()} : {etat} (HTTP {r.status_code})")

    if not verifier(s):
        raise SystemExit("Échec de la vérification du tenant.")

def supprimer(s):
    """Supprime uniquement le tenant de l'étudiant."""

    existant = chercher_tenant(s)

    if existant is None:
        print(f"{nom_tenant()} : déjà absent")
        return

    if existant.get("descr") != f"Projet NetOps, etudiant {ETUDIANT}":
        raise SystemExit("Tenant non autorisé : suppression refusée.")

    if PLAN_B:
        supprimer_objet("datacenter")
        print(f"[Plan B] {nom_tenant()} : supprimé")

    else:
        r = requete(s, "DELETE", chemin_tenant())
        print(f"{nom_tenant()} : supprimé (HTTP {r.status_code})")

    if chercher_tenant(s) is not None:
        raise SystemExit("Échec de la vérification après suppression.")

    print("Vérification : tenant absent.")

def main():
    parser = argparse.ArgumentParser(
        description="Gestion du datacenter Atlas"
    )

    actions = {
        "lister": lister,
        "deployer": deployer,
        "verifier": verifier,
        "supprimer": supprimer
    }

    parser.add_argument(
        "action",
        choices=list(actions),
        nargs="?"
    )

    args = parser.parse_args()
    s = connexion()

    try:
        print("Mode :", "Plan B" if PLAN_B else "Sandbox réelle")

        if args.action:
            actions[args.action](s)
        else:
            lister(s)
            deployer(s)
            verifier(s)

    finally:
        if s is not None:
            s.close()


if __name__ == "__main__":
    executer(main)