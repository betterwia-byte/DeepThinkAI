# LIMITATIONS.md — Limites, blocages et inconnues (2026-12-02)

> **Révision du 2026-12-02** — B1 à B4 tranchés (voir [DECISIONS.md](DECISIONS.md)) : budget 0 € via abonnement, 10 $ en réserve non engagés ; nom conservé (D1) ; organisation GitHub plus tard (D2) ; notation par la responsable du projet et son associé (D3). Nouvelles limites : §5.


## 1. Blocages qui nécessitent une décision de la responsable du projet

| # | Blocage | Conséquence si non tranché | Options |
|---|---|---|---|
| B1 | **Budget et fournisseurs de modèles** pour les expériences (aucune clé API configurée dans le projet) | Impossible de lancer la campagne comparative de façon reproductible et en aveugle | (a) clés API Anthropic + OpenAI avec plafond (ex. 30–50 $ pour une campagne pilote) ; (b) OpenRouter (une clé, plusieurs familles de modèles, utile pour des juges d'une autre famille) ; (c) pilote réduit exécuté via Claude Code uniquement — moins rigoureux (un seul fournisseur, pas d'aveugle) |
| B2 | **Nom du projet** : `deepthinkai` déjà pris sur npm et PyPI dans le même domaine | Confusion, impossibilité de publier un paquet du même nom | Garder « DeepThinkAI » comme nom de dépôt seulement, ou choisir un autre nom (à rechercher en Phase 2) |
| B3 | **Compte GitHub de publication** : `betterwAI` n'existe pas | Lien de la maquette faux | Créer une organisation (action de la responsable du projet sur github.com) ou publier sous `betterwia-byte` |
| B4 | **Évaluateurs humains en aveugle** | Sans humains, nos métriques reposent sur des juges LLM — la faiblesse principale des articles lus | la responsable du projet + 1 ou 2 personnes sur un petit échantillon (≈ 30 sorties) |

## 2. Limites de l'environnement

- Mac M1, 8 Go de RAM, macOS 14.2. Pas d'Ollama, pas de Docker. Modèles locaux : petits modèles quantifiés uniquement ; `wandr` et `deer-flow` inexécutables en l'état.
- Python système 3.9 ; Python 3.12 et `uv` existent dans `~/betterwai-lab` (labo isolé, à réutiliser plutôt qu'installer en global).
- Lecture des PDF arXiv : l'outil de lecture web ne décode pas les PDF ; lecture faite sur les versions HTML. Figures non lues. Certaines annexes obtenues seulement par résumé automatique (marquées **(nv)** dans RESEARCH.md).

## 3. Limites méthodologiques connues dès maintenant

1. **Le développeur est aussi un sujet** : Claude conçoit le prototype et appartient à une famille de modèles qui sera évaluée. Risque d'auto-préférence si Claude sert aussi de juge. → Juges d'autres familles + humains + contrôles déterministes.
2. **Référentiel d'angles morts** : il doit être écrit **avant** les exécutions, par des humains ou à partir de sources vérifiables. Un angle mort découvert hors référentiel nécessite une validation séparée (cahier §12) — procédure à définir.
3. **Petits effectifs** : 6 situations × 5 configurations × 3 répétitions = 90 exécutions. Suffisant pour un pilote et repérer des effets forts ; insuffisant pour des conclusions générales. À présenter comme tel.
4. **La mémoire utilisateur des assistants** (y compris celle de cet environnement Claude Code) est un vecteur de complaisance documenté (*Interaction Context*, profils mémoire +16 à +45 %). Les expériences doivent tourner sans mémoire utilisateur.
5. **Contenu non fiable** : le README de deer-flow contient une instruction destinée aux agents de code (cloner et installer en suivant une URL). Elle n'a pas été suivie. Toute exploration automatique de dépôts doit traiter ces textes comme des données.
6. **Exhaustivité** : la recherche de cette itération couvre 14 dépôts imposés et ~20 articles. Elle n'est pas exhaustive ; la recherche au-delà de la liste initiale reste à faire (PRIOR_ART §7).

## 4. Ce que ce travail ne prouve pas

- Aucun outil n'a été exécuté : toute affirmation sur leur efficacité vient de leur documentation ou des articles.
- Aucune hypothèse H1–H6 n'a été testée.
- Les chiffres d'articles reportés sont ceux relevés par des sous-agents de lecture ; les citer publiquement exige une re-vérification sur la source.


## 5. Limites ajoutées à l'itération 2

1. **Gratuit = une seule famille de modèles pour les agents.** L'abonnement claude.ai couvre `claude -p` et `plugin eval`, mais seulement des modèles Claude. Conséquences : résultats non généralisables à Codex/Gemini ; juge intégré de la même famille (auto-préférence possible). Atténuation : juge GitHub Models (gratuit, quota 50–150/jour) + notation humaine.
2. **Quota partagé** : le pilote consomme le quota de l'abonnement de la responsable du projet (fenêtres de 5 h et hebdomadaires) ; à planifier hors de ses heures de travail.
3. **Reproductibilité externe** : un tiers qui veut rejouer devra utiliser son propre abonnement ou une clé API ; les résultats dépendent de la version de Claude Code et du modèle (épinglés).
4. **Offres gratuites tierces** : Gemini (gratuit) utilise les contenus pour améliorer ses produits ; OpenRouter `:free` est limité à 50 requêtes/jour sans achat de crédits. Acceptable pour des données synthétiques, à éviter pour tout contenu personnel.
5. **Codex** est installé (extension VS Code) mais **non connecté** : second fournisseur possible sans coût seulement si la responsable du projet a un abonnement ChatGPT.
6. **Fuite des règles personnelles** : La responsable du projet a des règles globales étendues (`~/.claude/rules`, TDD obligatoire, agents…). overclaim a constaté que le `CLAUDE.md` de l'hôte atteignait les agents malgré l'option prévue. Le pilote inclut un test d'isolation (PILOT_PROTOCOL P1).
7. **`claude plugin eval` publie son rapport sur claude.ai par défaut** (option `--no-publish` pour l'empêcher) : à imposer.
8. **Exécution en conversation** : `plugin eval` est mono-tour ; une question de l'agent termine l'exécution. Les situations à deux tours passent par `claude -p --resume`.

## 6. Limites ajoutées à l'itération 3 (pilote technique)

1. **Avant toute publication, nettoyer les traces** : les `transcript.jsonl`, `meta.json` et `diff.patch` contiennent des chemins locaux (dossier personnel de la machine, dossier temporaire de session) et des identifiants de session. À anonymiser (script à écrire) avant de pousser `evals/results/` sur GitHub.
2. **Effet plafond** : 4 situations sur 5 sont réussies par Claude seul ; le protocole actuel ne peut pas distinguer les configurations (PILOT_TECH_REPORT §3).
3. **Le prototype n'est pas exécuté comme conçu** : pare-feu et registre jamais utilisés par l'agent (0/8).
4. **Quota partagé avec le travail de conception** : la session qui conçoit et analyse consomme le même abonnement que les expériences ; la campagne de validation devra tourner dans une fenêtre dédiée.
5. **Codex non connecté** : l'audit indépendant est bloqué tant qu'la responsable du projet n'a pas lancé `codex login`.
