"""Niveau 1 : inventaire du campus Atlas via l'API de Catalyst Center."""
import csv
import json

import requests

from commun import DELAI, DOSSIER, PLAN_B, VERIFIER_TLS, executer, param, planb

CHEMIN_EQUIPEMENTS = "/dna/intent/api/v1/network-device"
FICHIER_CSV = DOSSIER / "inventaire.csv"
ENTETES = ["Nom", "Adresse IP", "Modèle", "Version", "État"]
CHAMPS = ["hostname", "managementIpAddress", "platformId",
          "softwareVersion", "reachabilityStatus"]


def jeton():
    """Demande un jeton d'authentification à Catalyst Center."""
    if PLAN_B:
        return "plan-b"  # aucune requête envoyée
    r = requests.post(f"{param('DNAC_URL')}/dna/system/api/v1/auth/token",
                      auth=(param("DNAC_USER"), param("DNAC_PASSWORD")),
                      verify=VERIFIER_TLS, timeout=DELAI)
    r.raise_for_status()
    return r.json()["Token"]


def lire(chemin, token, fichier_planb):
    """GET sur Catalyst Center ; renvoie le contenu de 'response'."""
    if PLAN_B:
        return planb(fichier_planb)["response"]
    r = requests.get(f"{param('DNAC_URL')}{chemin}",
                     headers={"X-Auth-Token": token},
                     verify=VERIFIER_TLS, timeout=DELAI)
    r.raise_for_status()
    return r.json()["response"]


def fichier_equipements():
    """Cherche dans planb la réponse enregistrée qui liste les équipements."""
    for fichier in sorted((DOSSIER / "planb").glob("*.json")):
        donnees = json.loads(fichier.read_text(encoding="utf-8"))
        liste = donnees.get("response") if isinstance(donnees, dict) else None
        if isinstance(liste, list) and liste and "managementIpAddress" in liste[0]:
            return fichier.name
    raise SystemExit("Aucune liste d'équipements trouvée dans le dossier planb")


def equipements(token):
    """Liste des équipements du campus."""
    fichier = fichier_equipements() if PLAN_B else ""
    return lire(CHEMIN_EQUIPEMENTS, token, fichier)


def main():
    liste = equipements(jeton())
    lignes = [[e.get(champ) or "-" for champ in CHAMPS] for e in liste]

    modele = "{:<28} {:<16} {:<24} {:<12} {}"
    print(modele.format(*ENTETES))
    for ligne in lignes:
        print(modele.format(*ligne))

    with open(FICHIER_CSV, "w", newline="", encoding="utf-8-sig") as f:
        sortie = csv.writer(f, delimiter=";")
        sortie.writerow(ENTETES)
        sortie.writerows(lignes)
    print(f"\n{len(lignes)} équipements · fichier : {FICHIER_CSV.name}")


if __name__ == "__main__":
    executer(main)
