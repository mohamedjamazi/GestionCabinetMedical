# Gestion du cabinet médical

Projet Django 5.2, Python 3.12, classe 3A9. Base SQLite locale `3A9.sqlite3`.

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
| Exemple de paramètre dynamique | `/accounts/bonjour/3A9/` |
| Administration et comptes utilisateurs | `/admin/` |
| Inscription, connexion patient | `/accounts/register/`, `/accounts/login/` |
| Mes rendez-vous (patient connecté) | `/rdv/mes-rdv/` |
| Prendre rendez-vous (patient connecté) | `/rdv/mes-rdv/prendre/` |
| API REST | `/api/` |
| Jetons JWT | `/api/token/`, `/api/token/refresh/` |

Les modifications dépendent des permissions Django. Un rendez-vous en attente
peut être modifié. L'annulation utilise POST et une suppression demande confirmation.
Le CIN et le numéro de licence sont en lecture seule après création.
Un patient s'inscrit lui-même avec un mot de passe ; un médecin est créé avec son mot de
passe dans l'administration. Les fiches créées par les formulaires du personnel ou par
`donnees_demo` ont un mot de passe inutilisable, à définir ensuite dans l'administration
(les comptes de démonstration sont aussi à activer).
Les ordonnances sont accessibles au patient et au médecin du rendez-vous, et au personnel
autorisé. L'API accepte un jeton JWT (`Authorization: Bearer <access>`) ou une session, et
reste soumise aux permissions Django : un patient sans permission y reçoit 403.

```powershell
.\env\Scripts\python.exe manage.py check
.\env\Scripts\python.exe manage.py test --parallel
```
