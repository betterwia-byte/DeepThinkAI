# Nouveau CRM — import des contacts (extrait de la documentation, éditeur fictif)

- `POST /v1/contacts` : un contact par requête, JSON `{"name", "email", "phones": [..], "external_id"}`.
- L'e-mail est l'identifiant unique, **sans tenir compte de la casse**. Un second contact avec le même e-mail est
  refusé (409 Conflict) : il n'y a pas de fusion automatique.
- `phones` accepte plusieurs numéros.
- **Un contact importé ne peut pas être supprimé ni fusionné pendant 30 jours** (verrou de conformité).
- Limite : 10 requêtes par seconde.
