# Architecture

Machine : 8 Go de RAM unifiée.
Llama 3 70B : environ 40 Go de poids même quantifié en 4 bits, ne tient pas en mémoire ; abandonné.
Choix : Llama 3.2 3B quantifié Q4 (environ 2 Go) via Ollama.
Un seul modèle ; planification, lecture et rédaction sont trois étapes séquentielles, pas trois agents simultanés.
