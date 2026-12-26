# Projet Atlas NetOps — Réponses aux questions

Étudiant : TIJANI Abdelbarie
Code étudiant : E97

## Niveau 0 — Découverte avec Postman

### 1. Quelle méthode HTTP sert à obtenir le jeton ?
Pourquoi pas GET ?

La méthode POST est utilisée pour demander la génération
d'un jeton d'authentification. GET est principalement
destinée à la consultation de ressources existantes.

### 2. Dans quel en-tête le jeton est-il envoyé ?
Que se passe-t-il quand il expire ?

Le jeton est transmis dans l'en-tête HTTP X-Auth-Token.
Lorsqu'il expire, il faut demander un nouveau jeton.
Une requête avec un jeton expiré peut renvoyer une erreur 401.

### 3. Combien d'équipements compte le campus ?
Lesquels sont injoignables ?

Le campus compte 4 équipements.

| Équipement | Adresse IP | État |
|---|---|---|
| sw1 | 10.10.20.175 | Reachable |
| sw2 | 10.10.20.176 | Reachable |
| sw3 | 10.10.20.177 | Reachable |
| sw4 | 10.10.20.178 | Reachable |

Tous les équipements sont joignables lors du test
effectué le 26/12/2026.

### 4. Quel code renvoie la requête sans jeton ?

La requête renvoie le code HTTP 401 Unauthorized.
Cela signifie que l'authentification nécessaire
pour accéder à la ressource est absente ou invalide.

### 5. Signification des codes HTTP

| Code | Signification |
|---|---|
| 200 | Requête réussie |
| 201 | Ressource créée |
| 204 | Requête réussie sans contenu retourné |
| 401 | Authentification absente ou invalide |
| 404 | Ressource introuvable |

### 6. Quelle clé contient la liste des équipements ?
Citez trois champs d'un équipement.

La clé response contient la liste des équipements.

Exemples de champs :
- hostname : nom de l'équipement.
- managementIpAddress : adresse IP de gestion.
- reachabilityStatus : état d'accessibilité.

## Preuve d'une requête réussie

- Méthode : GET
- URL : https://sandboxdnac.cisco.com/dna/intent/api/v1/network-device
- En-tête X-Auth-Token : jeton d'authentification
- En-tête Accept : application/json
- Corps de la requête : aucun
- Code HTTP : 200 OK
- Temps de réponse : 721 ms
- Corps de la réponse : objet JSON contenant la liste
  des quatre équipements dans la clé response.

  ## Niveau 1 — Inventaire réseau

### 1. À quoi sert le paramètre timeout ?

Le paramètre timeout limite le temps d'attente d'une
requête HTTP. Sans cette limite, le programme risque de
rester bloqué longtemps si la sandbox ne répond pas.

Dans notre projet, DELAI est fixé à 15 secondes.

### 2. Que fait raise_for_status() ?

Cette méthode vérifie le statut de la réponse HTTP.
Si le serveur retourne une erreur 4xx ou 5xx, elle
déclenche une exception HTTPError.

### 3. Pourquoi ranger les mots de passe dans .env
plutôt que dans le code ?

Le fichier .env permet de séparer les identifiants
du code source. Il est exclu de Git par .gitignore,
ce qui réduit le risque de divulgation des secrets.

### 4. Quel est le risque de verify=False en production ?

Ce paramètre désactive la vérification du certificat TLS.
Il expose la communication aux attaques de type
Man-in-the-Middle.

Son utilisation est limitée aux sandboxes du projet.
En production, la vérification TLS doit rester activée.

## Niveau 2 — Supervision du campus

### 1. Les trois ressources renvoient-elles la même
structure JSON ?

Non. Les trois ressources possèdent une clé response,
mais leur structure interne est différente.

Network Health contient les scores et compteurs du réseau.
Issues contient une liste d'incidents avec leur état
et leur priorité.

Client Health est la ressource la plus difficile à lire,
car elle contient plusieurs structures imbriquées,
notamment scoreDetail et scoreCategory.

### 2. Combien de requêtes le rapport nécessite-t-il ?
Comment le rendre plus rapide ?

Le rapport nécessite 5 requêtes HTTP :

- 1 requête POST pour obtenir le jeton.
- 1 requête GET pour la santé du réseau.
- 1 requête GET pour la santé des clients.
- 1 requête GET pour les incidents.
- 1 requête GET pour les équipements.

Pour une exécution toutes les cinq minutes, on pourrait
réutiliser le jeton tant qu'il reste valide et exécuter
les requêtes GET indépendantes en parallèle.

### 3. Comparez avec la supervision SNMP.

SNMP permet de collecter des informations directement
auprès des équipements réseau.

Catalyst Center centralise les données du campus et
fournit une API permettant d'obtenir des informations
agrégées, des scores de santé et des incidents.

Cela facilite l'automatisation et la supervision
centralisée du réseau.

### Validation du seuil de santé

Le score réel étant de 100/100, le test avec un seuil
de 100 a été effectué en mode Plan B sur un score de 75.

Les trois règles d'alerte ont été validées sans
modifier les équipements de la sandbox.

## Niveau 3 — Configuration IOS XE

### 1. Quels codes HTTP obtient-on après deux créations ?

La première exécution renvoie HTTP 201 Created,
car Loopback197 n'existe pas encore.

La deuxième renvoie HTTP 204 No Content,
car la configuration est réappliquée à une
ressource existante sans créer de doublon.

Le PUT est une opération idempotente.

### 2. Différence entre PUT, PATCH et POST

- PUT : crée ou remplace une ressource à une URI connue.
- PATCH : modifie partiellement une ressource existante.
- POST : permet notamment de créer une ressource
  sous une collection.

### 3. Comparaison RESTCONF et NETCONF

Les deux protocoles utilisent les mêmes modèles
YANG ietf-interfaces et ietf-ip.

RESTCONF transmet les données au format JSON
via HTTPS, tandis que NETCONF utilise XML via SSH.

Les deux lectures confirment la même configuration
de Loopback197.

### 4. Vérification avec la CLI

La commande show running-config interface Loopback197
affiche :

interface Loopback197
 description Projet Atlas - etudiant E97
 ip address 10.100.97.1 255.255.255.255

Cette configuration correspond exactement à celle
envoyée par RESTCONF.

### Validation du Plan B

Un module de simulation locale permet de conserver
l'état des objets créés hors ligne et de vérifier
leur création, leur idempotence et leur suppression.

Les fichiers originaux fournis par le professeur
restent inchangés.

## Niveau 4 — Datacenter SDN avec ACI

### 1. Que se passe-t-il après deux déploiements ?

Les deux requêtes POST renvoient HTTP 200 OK.

L'APIC conserve les mêmes objets et ne crée pas
de doublons, car les ressources sont identifiées
par leur nom et leur Distinguished Name (DN).

Cette idempotence permet de réexécuter une
automatisation sans multiplier les ressources.

### 2. Quel EPG fournit et consomme le contrat ?

L'EPG db fournit le contrat web-vers-db.
L'EPG web consomme ce contrat.

Le filtre postgresql autorise les communications
TCP vers le port 5432.

Un flux HTTP vers le port 80 n'est pas autorisé
par ce contrat. Dans un environnement appliquant
la politique ACI par défaut, ce trafic est bloqué
en l'absence d'une autre autorisation.

### 3. Lien entre l'interface APIC et le JSON

Chaque objet visible dans l'interface graphique
correspond à une classe du modèle ACI.

- fvTenant : Tenant
- fvCtx : VRF
- fvBD : Bridge Domain
- fvAp : Application Profile
- fvAEPg : EPG
- vzBrCP : Contrat
- vzFilter : Filtre

La hiérarchie des objets dans le JSON correspond
à leur organisation dans l'interface APIC.

### 4. Comparaison avec le niveau 3

Au niveau 3, nous configurons directement
un équipement à travers ses modèles YANG.

Au niveau 4, nous décrivons une intention réseau
sous forme de politiques transmises au contrôleur
SDN APIC, qui se charge de leur application.

### Vérification approfondie

En plus des cinq objets principaux demandés,
le script vérifie huit relations et paramètres,
notamment les associations VRF, Bridge Domain,
EPG, contrat et filtre TCP 5432.

Le déploiement et le nettoyage ont aussi été
validés en mode Plan B.

## Niveau 5 — Orchestration centralisée

Le script `atlas.py` centralise les opérations réseau dans une interface CLI unique.

| Commande | Fonction |
|---|---|
| inventaire | Inventorier les équipements du campus |
| sante | Générer le rapport de santé |
| deployer | Déployer la Loopback197 et le tenant Atlas-E97 |
| etat | Vérifier la présence des ressources |
| nettoyer | Supprimer les ressources créées |

### Idempotence

Deux déploiements successifs ne créent pas de ressources en double. Deux nettoyages successifs ne provoquent pas d'erreur lorsque les ressources sont déjà absentes.

### Résultats des tests

- Sandbox réelle : succès.
- Plan B : succès.
- Vérification des relations ACI : 8/8.
- Nettoyage final : confirmé.
- Interface CLI et aide intégrée : fonctionnelles.