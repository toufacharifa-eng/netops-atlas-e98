"""Niveau 5 : orchestrateur unifié du projet Atlas (inventaire, santé, SDN)."""
import argparse
import sys

import datacenter
import inventaire
import routeur
import sante
from commun import PLAN_B, executer


def cmd_inventaire(_args):
    """Exporte l'inventaire Catalyst Center."""
    inventaire.main()


def cmd_sante(_args):
    """Génère le rapport de santé Catalyst Center."""
    sante.main()


def cmd_deployer(_args):
    """Déploie la Loopback sur le routeur IOS XE et le tenant sur ACI."""
    print("=== IOS XE (RESTCONF) ===")
    routeur.creer()
    routeur.verifier()

    print("\n=== ACI (APIC) ===")
    s = datacenter.connexion()
    datacenter.deployer(s)
    datacenter.verifier(s)


def cmd_etat(_args):
    """Affiche l'état courant des ressources déployées."""
    print("=== IOS XE ===")
    routeur.verifier()

    print("\n=== ACI ===")
    s = datacenter.connexion()
    datacenter.lister(s)
    datacenter.verifier(s)


def cmd_nettoyer(_args):
    """Supprime les ressources créées par l'étudiant sur IOS XE et ACI."""
    print("=== IOS XE ===")
    routeur.supprimer()

    print("\n=== ACI ===")
    s = datacenter.connexion()
    datacenter.supprimer(s)


def construire_parser():
    parser = argparse.ArgumentParser(
        description="Orchestrateur NetOps Atlas (Catalyst Center, IOS XE, ACI)."
    )
    sous = parser.add_subparsers(dest="commande", required=True)

    sous.add_parser("inventaire", help="Inventaire des équipements Catalyst Center")
    sous.add_parser("sante", help="Rapport de santé Catalyst Center")
    sous.add_parser("deployer", help="Déploie la Loopback IOS XE et le tenant ACI")
    sous.add_parser("etat", help="Vérifie l'état des ressources déployées")
    sous.add_parser("nettoyer", help="Nettoie les ressources déployées sur IOS XE et ACI")
    return parser


def main():
    parser = construire_parser()
    args = parser.parse_args()

    if PLAN_B:
        print("[INFO] Mode PLAN_B=1 actif (réponses simulées).\n")

    actions = {
        "inventaire": cmd_inventaire,
        "sante": cmd_sante,
        "deployer": cmd_deployer,
        "etat": cmd_etat,
        "nettoyer": cmd_nettoyer,
    }
    actions[args.commande](args)


if __name__ == "__main__":
    executer(main)