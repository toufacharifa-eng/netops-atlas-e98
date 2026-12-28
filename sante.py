"""Niveau 2 : supervision du campus Atlas via Catalyst Center."""
from datetime import datetime

from commun import DOSSIER, executer
from inventaire import equipements, jeton, lire

SEUIL_SANTE = 80
FICHIER_RAPPORT = DOSSIER / "rapport_sante.md"

CHEMIN_SANTE_RESEAU = "/dna/intent/api/v1/network-health"
CHEMIN_SANTE_CLIENTS = "/dna/intent/api/v1/client-health"
CHEMIN_INCIDENTS = "/dna/intent/api/v1/issues"


def _premier_element(donnees):
    return donnees[0] if isinstance(donnees, list) and donnees else {}


def _extraire_sante_reseau(donnees):
    bloc = _premier_element(donnees)
    score = bloc.get("healthScore")
    if score is None:
        score = bloc.get("badCount", 0)
    bons = bloc.get("goodCount", 0)
    mauvais = bloc.get("badCount", 0)
    total = bloc.get("totalCount", 0)
    return {
        "score": bloc.get("healthScore", -1),
        "bons": bons,
        "mauvais": mauvais,
        "total": total,
    }


def _extraire_sante_clients(donnees):
    bloc = _premier_element(donnees)
    categories = {}
    for detail in bloc.get("scoreDetail", []):
        cat = detail.get("scoreCategory", {})
        valeur = cat.get("value")
        if valeur in ("ALL", "WIRED", "WIRELESS"):
            categories[valeur] = {
                "score": detail.get("scoreValue", -1),
                "nombre": detail.get("clientCount", 0),
            }
    return categories


def _extraire_incidents(donnees):
    if not isinstance(donnees, list):
        return []
    ordre = {"P1": 1, "P2": 2, "P3": 3, "P4": 4}
    incidents = [i for i in donnees if i.get("status", "active").lower() != "resolved"]
    return sorted(incidents, key=lambda x: ordre.get(x.get("priority", "P4"), 99))


def generer_rapport(seuil=SEUIL_SANTE):
    token = jeton()
    liste_equip = equipements(token)
    sante_res = _extraire_sante_reseau(lire(CHEMIN_SANTE_RESEAU, token, "dnac_network_health.json"))
    sante_cli = _extraire_sante_clients(lire(CHEMIN_SANTE_CLIENTS, token, "dnac_client_health.json"))
    incidents = _extraire_incidents(lire(CHEMIN_INCIDENTS, token, "dnac_issues.json"))

    injoignables = [
        e.get("hostname", "?")
        for e in liste_equip
        if e.get("reachabilityStatus") != "Reachable"
    ]
    critiques = [i for i in incidents if i.get("priority") in ("P1", "P2")]

    alertes = []
    if sante_res["score"] != -1 and sante_res["score"] < seuil:
        alertes.append(f"Santé du réseau à {sante_res['score']}, sous le seuil de {seuil}")
    if injoignables:
        alertes.append(f"Équipements injoignables : {', '.join(injoignables)}")
    if critiques:
        alertes.append(f"{len(critiques)} incident(s) actif(s) de priorité P1 ou P2")

    maintenant = datetime.now().strftime("%d/%m/%Y %H:%M")
    lignes = [
        f"# État du campus Atlas — {maintenant}",
        "",
        "## Alertes",
    ]
    if alertes:
        for a in alertes:
            lignes.append(f"- {a}")
    else:
        lignes.append("- Aucune alerte active.")

    lignes.extend([
        "",
        "## Équipements",
        f"- Score global de santé réseau : **{sante_res['score']}** (seuil : {seuil})",
        f"- Équipements en bonne santé : {sante_res['bons']} / {sante_res['total']}",
        f"- Équipements en mauvaise santé : {sante_res['mauvais']}",
        f"- Total inventorié : {len(liste_equip)}",
        "",
        "## Clients",
    ])
    for cle, label in (("ALL", "Total"), ("WIRED", "Filaires"), ("WIRELESS", "Sans fil")):
        info = sante_cli.get(cle, {"score": -1, "nombre": 0})
        score_txt = "aucun client (-1)" if info["score"] == -1 else str(info["score"])
        lignes.append(f"- **{label}** : {info['nombre']} client(s), score : {score_txt}")

    lignes.extend(["", "## Incidents ouverts (triés par priorité)"])
    if incidents:
        for inc in incidents:
            prio = inc.get("priority", "?")
            nom = inc.get("name") or inc.get("issueId") or "Incident"
            lignes.append(f"- **[{prio}]** {nom}")
    else:
        lignes.append("- Aucun incident ouvert.")

    contenu = "\n".join(lignes) + "\n"
    FICHIER_RAPPORT.write_text(contenu, encoding="utf-8")
    print(contenu)
    print(f"Rapport écrit dans : {FICHIER_RAPPORT.name}")


def main():
    generer_rapport(SEUIL_SANTE)


if __name__ == "__main__":
    executer(main)
