# Projet NetOps Atlas (E98)

Outil Python qui inventorie, supervise et configure le réseau d'Atlas Distribution à travers les API de Cisco Catalyst Center, IOS XE (RESTCONF, NETCONF) et ACI.

## Installation (Windows, PowerShell)

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.exemple .env
```

## Configuration du fichier .env

Le fichier `.env` contient les mots de passe. Il n'est jamais publié dans Git.

| Variables | Rôle |
|---|---|
| `ETUDIANT` | code étudiant : `E98` |
| `DNAC_URL`, `DNAC_USER`, `DNAC_PASSWORD` | Catalyst Center |
| `XE_HOST`, `XE_USER`, `XE_PASSWORD` | routeur IOS XE |
| `XE_RESTCONF_PORT`, `XE_NETCONF_PORT` | 443 et 830 |
| `APIC_URL`, `APIC_USER`, `APIC_PASSWORD` | APIC (ACI) |
| `PLAN_B` | `1` pour utiliser les réponses enregistrées |
| `VERIFIER_TLS` | `0` sur les sandboxes uniquement |

Les adresses et identifiants figurent sur la page de chaque sandbox DevNet.

## Routeur : accès par VPN

Le niveau 3 a été réalisé sur la sandbox réservée Catalyst 8000v. Il faut connecter OpenConnect (protocole Cisco AnyConnect) avec l'adresse et les identifiants VPN de la réservation, puis utiliser `XE_HOST=10.10.20.48`.

## Commandes

| Commande | Effet |
|---|---|
| `python inventaire.py` | inventaire et export `inventaire.csv` |
| `python sante.py` | rapport `rapport_sante.md` |
| `python routeur.py [lire\|creer\|verifier\|netconf\|supprimer]` | Loopback198 (10.100.98.1/32) |
| `python datacenter.py [lister\|deployer\|verifier\|supprimer]` | tenant Atlas-E98 |
| `python atlas.py -h` | aide de l'outil unique |
| `python atlas.py inventaire` | inventaire |
| `python atlas.py sante` | rapport de santé |
| `python atlas.py deployer` | crée la Loopback et le tenant, puis les vérifie |
| `python atlas.py etat` | indique si les deux sont présents |
| `python atlas.py nettoyer` | supprime les deux |

Relancer `deployer` affiche « déjà là » ; relancer `nettoyer` affiche « déjà absent(e) », sans erreur.

## Plan B

Avec `PLAN_B=1` dans `.env`, les scripts lisent les réponses du dossier `planb/` et n'envoient aucune requête.

- 28/12/2026, Catalyst Center (`sandboxdnac2.cisco.com`) : « Login Failed » (HTTP 401) avec les identifiants affichés par la sandbox. Les essais suivants sur Catalyst Center ont réussi.
- La preuve du seuil à 100 (`captures/n2_seuil100.png`) a été obtenue en plan B, car le score réel de la sandbox était de 100 et ne déclenchait pas l'alerte.

## Preuves

Les captures sont dans `captures/`, nommées par niveau (`n0_` à `n5_`).
