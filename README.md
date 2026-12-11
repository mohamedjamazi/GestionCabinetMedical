# Gestion du cabinet médical

Projet Django 5.2, Python 3.12, classe 3A17. Base SQLite locale `3A17.sqlite3`.

## Démarrer sous Windows (PowerShell)

```powershell
py -3.12 -m venv env
.\env\Scripts\python.exe -m pip install -r requirements.txt
.\env\Scripts\python.exe manage.py migrate
.\env\Scripts\python.exe manage.py createsuperuser
.\env\Scripts\python.exe manage.py donnees_demo
.\env\Scripts\python.exe manage.py runserver
```

Ouvrir http://127.0.0.1:8000/ et se connecter via Administration. La commande
`donnees_demo` remplit la base locale avec des données fictives. Pour tester le groupe
Secrétaires, définir un mot de passe via `manage.py changepassword secretaire1`.

| Interface | Route |
| --- | --- |
| Médecins (ListView) | `/accounts/listview/` |
| Patients | `/accounts/patients/` |
| Spécialités | `/accounts/specialites/` |
| Rendez-vous | `/rdv/` |
| Filtre des rendez-vous | `/rdv/rendez-vous/en-attente/` |
| Exemple de paramètre dynamique | `/accounts/bonjour/3A17/` |
| Administration et comptes utilisateurs | `/admin/` |
| API REST | `/api/` |

Les modifications dépendent des permissions Django. Un rendez-vous en attente
peut être modifié. L'annulation utilise POST et une suppression demande confirmation.
Le CIN et le numéro de licence sont en lecture seule après création.
Les comptes associés aux fiches sont créés avec un mot de passe inutilisable.
Les ordonnances sont accessibles depuis les rendez-vous pour les comptes autorisés.

```powershell
.\env\Scripts\python.exe manage.py check
.\env\Scripts\python.exe manage.py test
```
