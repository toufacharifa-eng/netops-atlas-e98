"""Niveau 3 : configuration d'un routeur IOS XE par RESTCONF et NETCONF."""
import sys
import xml.dom.minidom as minidom

import requests
from ncclient import manager
from ncclient.operations import RPCError

from commun import DELAI, ETUDIANT, PLAN_B, VERIFIER_TLS, executer, numero_etudiant, param, planb

HEADERS_RESTCONF = {
    "Accept": "application/yang-data+json",
    "Content-Type": "application/yang-data+json",
}


def nom_loopback():
    return f"Loopback{100 + numero_etudiant()}"


def adresse_loopback():
    return f"10.100.{numero_etudiant()}.1"


def _base_url():
    hote = param("XE_HOST")
    port = param("XE_RESTCONF_PORT") if not PLAN_B else "443"
    return f"https://{hote}:{port}/restconf/data"


def _auth():
    return (param("XE_USER"), param("XE_PASSWORD"))


def _get(chemin, fichier_planb=None):
    if PLAN_B and fichier_planb:
        return planb(fichier_planb)
    r = requests.get(
        f"{_base_url()}/{chemin}",
        auth=_auth(),
        headers=HEADERS_RESTCONF,
        verify=VERIFIER_TLS,
        timeout=DELAI,
    )
    r.raise_for_status()
    return r.json()


def lire():
    """Affiche le nom du routeur et le tableau de ses interfaces (RESTCONF GET)."""
    data_host = _get("Cisco-IOS-XE-native:native/hostname", "iosxe-hostname.json")
    hostname = data_host.get("Cisco-IOS-XE-native:hostname", "?")
    print(f"Routeur : {hostname}\n")

    data_if = _get("ietf-interfaces:interfaces", "iosxe-interfaces.json")
    interfaces = data_if.get("ietf-interfaces:interfaces", {}).get("interface", [])

    modele = "{:<22} {:<30} {:<8} {}"
    print(modele.format("Interface", "Adresse", "Active", "Description"))
    for itf in interfaces:
        nom = itf.get("name", "-")
        active = str(itf.get("enabled", False))
        desc = itf.get("description", "-")
        ipv4 = itf.get("ietf-ip:ipv4", {}).get("address", [])
        if ipv4:
            ip = ipv4[0].get("ip", "-")
            masque = ipv4[0].get("netmask", "-")
            adr = f"{ip}/{masque}"
        else:
            adr = "-"
        print(modele.format(nom, adr, active, desc))


def creer():
    """Crée la Loopback de l'étudiant (RESTCONF PUT)."""
    nom = nom_loopback()
    ip = adresse_loopback()
    desc = f"Projet Atlas - etudiant {ETUDIANT}"

    payload = {
        "ietf-interfaces:interface": {
            "name": nom,
            "description": desc,
            "type": "iana-if-type:softwareLoopback",
            "enabled": True,
            "ietf-ip:ipv4": {
                "address": [
                    {
                        "ip": ip,
                        "netmask": "255.255.255.255",
                    }
                ]
            },
        }
    }

    if PLAN_B:
        print(f"{nom} : créée en mode plan B (HTTP 201)")
        return 201

    url = f"{_base_url()}/ietf-interfaces:interfaces/interface={nom}"
    r = requests.put(
        url,
        auth=_auth(),
        headers=HEADERS_RESTCONF,
        json=payload,
        verify=VERIFIER_TLS,
        timeout=DELAI,
    )
    r.raise_for_status()
    statut = "créée" if r.status_code == 201 else "mise à jour"
    print(f"{nom} : {statut} (HTTP {r.status_code})")
    return r.status_code


def verifier():
    """Relit les interfaces et confirme la présence et l'adresse de la Loopback."""
    nom = nom_loopback()
    ip_attendue = adresse_loopback()

    if PLAN_B:
        print(f"Vérification (plan B) : {nom} {ip_attendue}/255.255.255.255 « Projet Atlas - etudiant {ETUDIANT} »")
        return True

    url = f"{_base_url()}/ietf-interfaces:interfaces/interface={nom}"
    r = requests.get(
        url,
        auth=_auth(),
        headers=HEADERS_RESTCONF,
        verify=VERIFIER_TLS,
        timeout=DELAI,
    )
    if r.status_code == 404:
        print(f"Vérification : {nom} absente (HTTP 404)")
        return False
    r.raise_for_status()

    itf = r.json().get("ietf-interfaces:interface", {})
    if isinstance(itf, list):
        itf = itf[0] if itf else {}

    desc = itf.get("description", "-")
    ipv4 = itf.get("ietf-ip:ipv4", {}).get("address", [])
    ip = ipv4[0].get("ip", "-") if ipv4 else "-"
    masque = ipv4[0].get("netmask", "-") if ipv4 else "-"

    ok = ip == ip_attendue
    print(f"Vérification : {nom} {ip}/{masque} « {desc} » -> {'OK' if ok else 'ERREUR'}")
    return ok


def netconf():
    """Lit la configuration de la Loopback via NETCONF (SSH port 830)."""
    nom = nom_loopback()
    if PLAN_B:
        print(f"[PLAN B] Lecture NETCONF simulée pour {nom}")
        return

    filtre = f"""
    <interfaces xmlns="urn:ietf:params:xml:ns:yang:ietf-interfaces">
        <interface>
            <name>{nom}</name>
        </interface>
    </interfaces>
    """
    try:
        with manager.connect(
            host=param("XE_HOST"),
            port=int(param("XE_NETCONF_PORT")),
            username=param("XE_USER"),
            password=param("XE_PASSWORD"),
            hostkey_verify=False,
            device_params={"name": "iosxe"},
            timeout=DELAI,
        ) as m:
            reponse = m.get_config(source="running", filter=("subtree", filtre))
            xml_brut = reponse.xml
            xml_propre = minidom.parseString(xml_brut).toprettyxml(indent="  ")
            print(f"--- Configuration NETCONF de {nom} ---")
            print(xml_propre)
    except RPCError as e:
        print(f"Erreur NETCONF RPC : {e}")


def supprimer():
    """Supprime la Loopback de l'étudiant sans erreur si déjà absente."""
    nom = nom_loopback()
    if PLAN_B:
        print(f"{nom} : supprimée en mode plan B")
        return

    url = f"{_base_url()}/ietf-interfaces:interfaces/interface={nom}"
    r = requests.delete(
        url,
        auth=_auth(),
        headers=HEADERS_RESTCONF,
        verify=VERIFIER_TLS,
        timeout=DELAI,
    )
    if r.status_code in (200, 204):
        print(f"{nom} : supprimée (HTTP {r.status_code})")
    elif r.status_code == 404:
        print(f"{nom} : déjà absente (HTTP 404)")
    else:
        r.raise_for_status()


def main():
    actions = {
        "lire": lire,
        "creer": creer,
        "verifier": verifier,
        "netconf": netconf,
        "supprimer": supprimer,
    }
    if len(sys.argv) > 1:
        arg = sys.argv[1].lower()
        if arg not in actions:
            raise SystemExit(f"Action inconnue : {arg}. Choix : {', '.join(actions)}")
        actions[arg]()
    else:
        lire()
        print()
        creer()
        print()
        verifier()
        print()
        netconf()


if __name__ == "__main__":
    executer(main)
    