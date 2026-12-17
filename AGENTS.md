# AGENTS.md — Guide des agents IA (et contributeurs)

Ce fichier décrit les règles de travail sur ce dépôt pour les agents IA
(Claude, GPT, etc.) et tout contributeur humain. Il complète le
`README.md` (documentation utilisateur) sans le dupliquer.

## Le projet

Intégration Home Assistant **« Llama Meter »** : elle interrogue le serveur
de métriques **llama-tokmeter** (`/metrics`, format OpenMetrics) et expose
les économies (EUR puis CHF), les tokens LLM et la rentabilité GPU.

Structure :

```
custom_components/llama_meter/   # l'intégration (const, coordinator, sensor,
                                 # config_flow, manifest, translations)
.github/workflows/release.yml    # automatisation des releases GitHub
hacs.json                        # spécification lue par HACS / Marketplace
README.md                        # documentation utilisateur
```

## Topologie git — IMPORTANT

- **Gitea** (`http://gitea.local:3000/user/llama-meter-ha`) est **l'unique
  source de vérité** : tout le développement se fait ici.
- **GitHub** (`jonathanuser/llama-meter-ha`) n'est qu'une **copie** alimentée
  par un *push-mirror* Gitea (sync à chaque commit + toutes les 8 h).
- **Ne jamais pousser directement vers GitHub** : le mirror écraserait la
  divergence, et les releases GitHub ne sont pas synchronisées dans ce sens.
- Le Marketplace de HA ne lit que le miroir GitHub ; les releases doivent
  donc exister côté GitHub (créées par le workflow, voir ci-dessous).

## Accès git sur cette machine (deploy key SSH)

- Une **deploy key SSH** (`~/.ssh/deploy_llama_meter`, ed25519, sans
  passphrase) est configurée via `~/.ssh/config` pour les push/pull vers
  Gitea (`git@gitea.local`) et GitHub (`git@github.com`).
- Toutes les discussions Open WebUI de cette machine la partagent : **aucun
  token n'est nécessaire** pour les opérations git.
- Remotes : `origin` = `ssh://git@gitea.local/user/llama-meter-ha.git`
  (Gitea, source de vérité — c'est vers `origin` qu'on pousse) ;
  `github` = `git@github.com:jonathanuser/llama-meter-ha.git` (miroir,
  lecture seule — jamais de push direct).
- La clé privée ne quitte **jamais** la machine : ne jamais la coller dans
  un chat, un commit ou un dépôt. En cas de doute : supprimer la deploy key
  dans les réglages des dépôts et la régénérer (`ssh-keygen`).

## Processus de release (automatisé)

1. Pousser un **tag annoté** vers Gitea : `git tag -a vX.Y.Z -m "résumé"`
   puis `git push <gitea> vX.Y.Z`.
2. Le mirror synchronise le tag vers GitHub.
3. Le workflow GitHub Actions (`.github/workflows/release.yml`) :
   - zippe `custom_components/llama_meter` (dossier **à la racine du zip**,
     exigence HACS) ;
   - crée la GitHub Release avec le zip en pièce jointe.

Règles :

- Le **message du tag annoté** devient le résumé « ## Changes » de la
  release (récupéré via l'API GitHub — voir « Pièges connus »).
- **Tag stable** (sans tiret, ex. `v1.2.0`) → release finale ; le changelog
   agrège les commits **depuis la dernière release stable** (les pre-releases
   intermédiaires sont sautées).
- **Tag pre-release** (avec tiret, ex. `v1.2.0-pre1`) → release marquée
   *pre-release* ; changelog depuis le tag précédent.
- La version dans `manifest.json` doit correspondre au tag (sans le `v`).
- **Versioning (semver)** : `X.Y.Z` — le **dernier chiffre (Z, PATCH) est
  réservé aux correctifs de bugs** d'une même version ; une **nouvelle
  fonctionnalité incrémente Y (MINOR)** (ex. `v1.2.0` → `v1.3.0`) ; un
  changement cassant incrémente X. Versions de test : `vX.Y.Z-preN`.

## Principe des pre-releases de test

Objectif : **tester une version dans HA sans impacter la version proposée
par le Marketplace**, celui-ci ne retenant que la dernière release *non*
pre-release.

Déroulé :

1. Les changements sont fusionnés sur `main` (via Gitea).
2. `git tag -a vX.Y.Z-preN -m "résumé"` puis push du tag vers Gitea.
3. Attendre 1–2 min : sync du mirror puis workflow → pre-release visible
   sur GitHub (asset zip).
4. Installer/tester dans HA (télécharger le zip de la pre-release, ou
   installation manuelle dans `/config/custom_components/`).
5. Si tout est bon → taguer `vX.Y.Z` (stable) → release finale.
6. Si problème → corriger, itérer avec `preN+1`.

Les pre-releases ne sont **jamais supprimées** (elles conservent l'historique
des tests).

## Agents IA — sous-agents

Un agent IA travaillant sur ce dépôt peut déléguer à **un seul sous-agent**
(par exemple pour de la recherche ou des tests en parallèle). Pas de
délégation supplémentaire au-delà de ce sous-agent.

## Conventions de code

- Python compatible Home Assistant : `CoordinatorEntity`,
  `DataUpdateCoordinator`, type hints, pas de dépendance externe (stdlib HA
  uniquement, cf. `requirements` vide dans `manifest.json`).
- Chaînes visibles par l'utilisateur (traductions, logs) **en français**,
  conformément au style existant.
- **Ajouter un capteur** = checklist complète :
  1. clé de métrique dans `const.py` ;
  2. alimentée dans `coordinator.py` (données ou valeur dérivée) ;
  3. classe dans `sensor.py` + ajout dans `async_setup_entry` ;
  4. noms dans `strings.json`, `translations/en.json` et `translations/fr.json` ;
  5. `unique_id` stable (`{entry_id}_{metric}`) ;
  6. mettre à jour le tableau des entités du `README.md`.
- **Taux de change** : Frankfurter (données BCE) en source principale,
  `open.er-api.com` en repli ; rafraîchissement toutes les 12 h ; en cas
  d'échec, le dernier taux connu est conservé et un nouvel essai a lieu à la
  mise à jour suivante. Le choix **sans clé d'API** est volontaire : n'en
  ajoutez pas.
- **Icônes** : vérifier que l'icône MDI existe avant usage
  (ex. `mdi:currency-chf` n'existe pas → utiliser `mdi:alpha-c-box`).

## Vérifications avant commit

```bash
python3 -m py_compile custom_components/llama_meter/*.py
# valider aussi : manifest.json, hacs.json, strings.json, translations/*.json
```

Aucun secret ni token dans le dépôt (les identifiants du mirror GitHub sont
stockés côté Gitea, jamais dans le code).

## Pièges connus (CI / releases)

- Syntaxe git `--pretty` : utiliser le **deux-points** `format:`
  (`--pretty=format:'...'`). La forme `format=` n'est pas reconnue par git
  et produit un préfixe parasite.
- Le comportement de `%(contents)` (for-each-ref / tag -l) varie selon la
  version de git sur le runner : le workflow récupère donc le message du tag
  **via l'API GitHub**, de façon déterministe.
- `softprops/action-gh-release` échoue si une release existe déjà pour le
  tag. Pour régénérer une release : supprimer la release + le tag côté
  GitHub (API), supprimer le tag côté Gitea, re-taguer, repousser vers
  Gitea.

## Documentation — toujours à jour

Tout changement qui modifie le comportement ou une fonctionnalité visible
par l'utilisateur doit mettre la documentation à jour **dans le même commit** :

- **README.md** (doc utilisateur) : tableau des entités (ajout/rename/retrait),
  nouvelles fonctionnalités, options de configuration, dépannage.
- **Traductions** (`strings.json`, `translations/en.json`,
  `translations/fr.json`) : toute nouvelle chaîne visible par l'utilisateur.
- **AGENTS.md** (ce fichier) : si le processus de release, la topologie git,
  les conventions ou les règles de pre-release changent.
- Toute note documentée comme « volontaire » (ex. `-1` → indisponible, taux
  de change sans clé d'API) doit être vérifiée/mise à jour si le comportement
  évolue.

Règle : si la doc et le code divergent, le code fait foi — mais la doc est
corrigée avant la fusion, jamais après.
