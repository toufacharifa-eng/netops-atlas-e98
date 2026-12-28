# Projet NetOps Atlas (E98) — Atlas Distribution

Outil Python d'automatisation réseau interrogeant et configurant trois environnements Cisco DevNet Sandbox :
- **Catalyst Center** (inventaire et supervision santé — Niveaux 0, 1, 2, 5)
- **Catalyst 8000v / IOS XE** (RESTCONF et NETCONF — Niveaux 3, 5)
- **Cisco ACI / APIC** (déploiement déclaratif de tenant — Niveaux 4, 5)

## Prérequis et installation

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt