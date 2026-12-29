# Réponses — Projet NetOps Atlas (E98)

## Niveau 0 : Découverte avec Postman
1. **POST** (et non GET) : l'authentification envoie des identifiants et demande la création/émission d'un jeton côté serveur (pas une simple lecture idempotente).
2. **En-tête `X-Auth-Token`** : à l'expiration, l'API rejette les requêtes avec **401 Unauthorized** ; il faut redemander un jeton.
3. **Équipements** : 4 équipements (`sw1`, `sw2`, `sw3`, `sw4`), tous `Reachable` dans mes captures.
4. **Sans jeton** : **401 Unauthorized** (authentification manquante ou invalide).
5. **Codes HTTP** : `200` OK, `201` Created, `204` No Content, `401` Unauthorized, `404` Not Found.
6. **JSON** : clé `response` ; exemples de champs : `hostname`, `managementIpAddress`, `platformId`, `softwareVersion`, `reachabilityStatus`.

### Preuve : une requête réussie décrite partie par partie (`captures/n0_jeton.png`)
- **Méthode** : `POST`
- **URL** : `https://sandboxdnac2.cisco.com/dna/system/api/v1/auth/token`
- **En-têtes** : `Content-Type: application/json` et `Authorization: Basic` (identifiant et mot de passe encodés, ajoutés par Postman)
- **Code** : `200 OK`
- **Corps de la réponse** : un objet JSON dont la clé `Token` contient le jeton

## Niveau 1 : Inventaire Python
1. **`timeout`** : borne la durée d'attente réseau ; sans lui, le script peut rester bloqué indéfiniment.
2. **`raise_for_status()`** : lève une exception HTTP si le code de statut indique une erreur (4xx/5xx).
3. **`.env`** : évite d'exposer les mots de passe et secrets dans le code et l'historique Git.
4. **`verify=False`** : désactive la vérification du certificat TLS, exposant au risque d'attaque Man-in-the-Middle.

## Niveau 2 : Supervision Catalyst Center
1. **Structures JSON** : les trois ont une clé `response`, mais son contenu diffère. La santé des clients est la plus difficile à lire : les valeurs sont imbriquées et chaque type (`ALL`, `WIRED`, `WIRELESS`) se trouve dans `scoreCategory.value`.
2. **Requêtes et rapidité** : le rapport fait 5 requêtes (jeton, équipements, santé du réseau, santé des clients, incidents). Pour un lancement toutes les 5 minutes, réutiliser le jeton tant qu'il est valide et envoyer les lectures en parallèle.
3. **Vs SNMP** : un contrôleur centralise l'authentification, l'inventaire riche, la supervision applicative/incidents et une API unifiée.

## Niveau 3 : Routeur IOS XE (RESTCONF & NETCONF)
1. **Deux `creer`** : le premier renvoie `201 Created` (la Loopback n'existait pas), le second `204 No Content` (elle existait déjà : `PUT` la remplace par le même contenu, sans doublon).
2. **PUT / PATCH / POST** : `PUT` remplace/crée à l'URI cible, `PATCH` modifie partiellement, `POST` crée une ressource sous une collection.
3. **RESTCONF vs NETCONF** : même modèle YANG (`ietf-interfaces`), encodages différents (JSON vs XML).
4. **CLI SSH** : `show running-config interface Loopback198` affiche l'adresse IP `/32` et la description configurées.

## Niveau 4 : Datacenter SDN (ACI)
1. **Deux `deployer`** : les deux renvoient HTTP 200 ; le second indique « déjà là » et ne crée aucun doublon. Cette idempotence permet de relancer le script sans risque.
2. **Contrat `web-vers-db`** : `db` fournit, `web` consomme ; un flux HTTP (port 80) non autorisé par le filtre TCP 5432 est bloqué.
3. **APIC Web vs JSON** : chaque nœud/attribut de l'arbre GUI correspond aux classes (`fvTenant`, `fvCtx`, `fvBD`, `fvAp`, `fvAEPg`, `vzBrCP`) et relations (`fvRs*`, `vzRs*`).
4. **Niveau 3 vs Niveau 4** : en ACI, on déclare une intention/modèle applicatif centralisé plutôt que de pousser des commandes par équipement.