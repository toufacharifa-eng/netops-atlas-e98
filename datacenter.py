"""Niveau 4 : déploiement d'un tenant SDN sur Cisco ACI (APIC)."""
import sys

import requests

from commun import DELAI, ETUDIANT, PLAN_B, VERIFIER_TLS, executer, numero_etudiant, param, planb


def nom_tenant():
    return f"Atlas-{ETUDIANT}"


def connexion():
    """Ouvre une session authentifiée sur l'APIC (cookie APIC-cookie)."""
    if PLAN_B:
        return None
    s = requests.Session()
    url = f"{param('APIC_URL').rstrip('/')}/api/aaaLogin.json"
    payload = {
        "aaaUser": {
            "attributes": {
                "name": param("APIC_USER"),
                "pwd": param("APIC_PASSWORD"),
            }
        }
    }
    r = s.post(url, json=payload, verify=VERIFIER_TLS, timeout=DELAI)
    r.raise_for_status()
    return s


def lister_tenants(s):
    """Retourne la liste des noms de tenants présents sur l'APIC."""
    if PLAN_B:
        data = planb("aci_tenants.json")
    else:
        url = f"{param('APIC_URL').rstrip('/')}/api/class/fvTenant.json"
        r = s.get(url, verify=VERIFIER_TLS, timeout=DELAI)
        r.raise_for_status()
        data = r.json()
    imdata = data.get("imdata", [])
    return [item["fvTenant"]["attributes"]["name"] for item in imdata if "fvTenant" in item]


def modele_tenant():
    """Construit le modèle JSON complet du tenant Atlas-Exx et de ses enfants."""
    num = numero_etudiant()
    tn = nom_tenant()
    ip_gw = f"10.{100 + num}.1.1/24"

    return {
        "fvTenant": {
            "attributes": {
                "name": tn,
                "descr": f"Projet Atlas - etudiant {ETUDIANT}",
            },
            "children": [
                {
                    "fvCtx": {
                        "attributes": {"name": "vrf-prod"},
                    }
                },
                {
                    "fvBD": {
                        "attributes": {"name": "bd-boutique"},
                        "children": [
                            {
                                "fvRsCtx": {
                                    "attributes": {"tnFvCtxName": "vrf-prod"},
                                }
                            },
                            {
                                "fvSubnet": {
                                    "attributes": {"ip": ip_gw},
                                }
                            },
                        ],
                    }
                },
                {
                    "vzFilter": {
                        "attributes": {"name": "postgresql"},
                        "children": [
                            {
                                "vzEntry": {
                                    "attributes": {
                                        "name": "tcp-5432",
                                        "etherT": "ip",
                                        "prot": "tcp",
                                        "dFromPort": "5432",
                                        "dToPort": "5432",
                                    }
                                }
                            }
                        ],
                    }
                },
                {
                    "vzBrCP": {
                        "attributes": {"name": "web-vers-db"},
                        "children": [
                            {
                                "vzSubj": {
                                    "attributes": {"name": "sql"},
                                    "children": [
                                        {
                                            "vzRsSubjFiltAtt": {
                                                "attributes": {"tnVzFilterName": "postgresql"},
                                            }
                                        }
                                    ],
                                }
                            }
                        ],
                    }
                },
                {
                    "fvAp": {
                        "attributes": {"name": "boutique"},
                        "children": [
                            {
                                "fvAEPg": {
                                    "attributes": {"name": "web"},
                                    "children": [
                                        {
                                            "fvRsBd": {
                                                "attributes": {"tnFvBDName": "bd-boutique"},
                                            }
                                        },
                                        {
                                            "fvRsCons": {
                                                "attributes": {"tnVzBrCPName": "web-vers-db"},
                                            }
                                        },
                                    ],
                                }
                            },
                            {
                                "fvAEPg": {
                                    "attributes": {"name": "db"},
                                    "children": [
                                        {
                                            "fvRsBd": {
                                                "attributes": {"tnFvBDName": "bd-boutique"},
                                            }
                                        },
                                        {
                                            "fvRsProv": {
                                                "attributes": {"tnVzBrCPName": "web-vers-db"},
                                            }
                                        },
                                    ],
                                }
                            },
                        ],
                    }
                },
            ],
        }
    }


def lister(s):
    tenants = lister_tenants(s)
    apercu = ", ".join(tenants[:5])
    if len(tenants) > 5:
        apercu += ", ..."
    print(f"{len(tenants)} tenants sur l'APIC : {apercu}")


def existe(s):
    """Indique si le tenant de l'étudiant est présent sur l'APIC."""
    if PLAN_B:
        return False
    url = f"{param('APIC_URL').rstrip('/')}/api/mo/uni/tn-{nom_tenant()}.json"
    r = s.get(url, verify=VERIFIER_TLS, timeout=DELAI)
    r.raise_for_status()
    return bool(r.json().get("imdata"))


def deployer(s):
    """Déploie le tenant complet en un seul POST sur /api/mo/uni.json."""
    tn = nom_tenant()
    if PLAN_B:
        print(f"{tn} : déployé en mode plan B (HTTP 200)")
        return 200

    url = f"{param('APIC_URL').rstrip('/')}/api/mo/uni.json"
    deja_la = existe(s)
    r = s.post(url, json=modele_tenant(), verify=VERIFIER_TLS, timeout=DELAI)
    r.raise_for_status()
    statut = "déjà là" if deja_la else "créé"
    print(f"{tn} : {statut} (HTTP {r.status_code})")
    return r.status_code


def verifier(s):
    """Relit le tenant et affiche chaque objet trouvé (VRF, BD, EPG, Contrat)."""
    tn = nom_tenant()
    if PLAN_B:
        data = planb("aci_tenant_contenu.json")
    else:
        url = (
            f"{param('APIC_URL').rstrip('/')}/api/mo/uni/tn-{tn}.json"
            "?query-target=subtree&target-subtree-class=fvCtx,fvBD,fvAEPg,vzBrCP"
        )
        r = s.get(url, verify=VERIFIER_TLS, timeout=DELAI)
        r.raise_for_status()
        data = r.json()

    imdata = data.get("imdata", [])
    if not imdata:
        print(f"{tn} : absent")
        return []
    labels = {
        "fvCtx": "VRF",
        "fvBD": "Bridge domain",
        "fvAEPg": "EPG",
        "vzBrCP": "Contrat",
    }
    objets = []
    for item in imdata:
        for classe, contenu in item.items():
            if classe in labels:
                nom = contenu.get("attributes", {}).get("name", "?")
                objets.append((labels[classe], nom))
                print(f"  {labels[classe]:<15} {nom}")
    return objets


def supprimer(s):
    """Supprime le tenant de l'étudiant."""
    tn = nom_tenant()
    if PLAN_B:
        print(f"{tn} : supprimé en mode plan B")
        return

    url = f"{param('APIC_URL').rstrip('/')}/api/mo/uni/tn-{tn}.json"
    if not existe(s):
        print(f"{tn} : déjà absent")
        return
    r = s.delete(url, verify=VERIFIER_TLS, timeout=DELAI)
    r.raise_for_status()
    print(f"{tn} : supprimé (HTTP {r.status_code})")


def main():
    s = connexion()
    actions = {
        "lister": lister,
        "deployer": deployer,
        "verifier": verifier,
        "supprimer": supprimer,
    }
    if len(sys.argv) > 1:
        arg = sys.argv[1].lower()
        if arg not in actions:
            raise SystemExit(f"Action inconnue : {arg}. Choix : {', '.join(actions)}")
        actions[arg](s)
    else:
        lister(s)
        print()
        deployer(s)
        print()
        verifier(s)


if __name__ == "__main__":
    executer(main)