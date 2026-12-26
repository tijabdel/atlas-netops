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