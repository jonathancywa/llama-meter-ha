# Llama Meter — Intégration Home Assistant

Suivez vos économies et votre consommation de jetons générées par votre LLM
local (llama.cpp) grâce à **llama-tokmeter**, le serveur de métriques
Prometheus/OpenMetrics.

## Présentation

Cette intégration interroge périodiquement le endpoint de métriques
`http://localhost:9101/metrics` (format texte OpenMetrics) et expose les
valeurs dans Home Assistant :

- **Argent économisé (LLM local)** : les euros économisés grâce au LLM local
  par rapport à une API cloud équivalente.
- **Jetons LLM (total / input / output)** : compteurs permanents de jetons
  traités.
- **Rentabilité GPU (24 h / 7 j)** : délai de retour sur investissement
  (payback) du GPU, en jours.
- **Tokmeter en ligne** : capteur binaire indiquant si le tokmeter répond.

Aucune dépendance externe : uniquement la bibliothèque standard Python et
les utilitaires Home Assistant.

## Prérequis

- Un serveur **`meter.py` v4** (llama-tokmeter) joignable sur
  **`localhost:9101`**, avec le endpoint `/metrics` au format OpenMetrics.
- Les métriques `input_tokens_permanent_total`, `output_tokens_permanent_total`,
  `gpu_payback_days_24h` et `gpu_payback_days_7d` n'existent que depuis la
  **v4** côté serveur. L'intégration fonctionne aussi avec une version
  antérieure : ces capteurs restent simplement « indisponibles » (None),
  sans erreur.
- Home Assistant **2025.1.0** ou supérieur.

## Installation via HACS (recommandé)

1. Ouvrez **HACS** dans Home Assistant.
2. Menu ⋮ → **Dépôts** (Repositories).
3. Ajoutez un **dépôt personnalisé** :
   - URL : `http://gitea.local:3000/user/llama-meter-ha.git`
   - Catégorie : **Integration**
4. Cliquez sur **Rechercher**, puis trouvez **Llama Meter** et téléchargez-le.
5. **Redémarrez Home Assistant.**
6. Allez dans **Paramètres → Appareils et services → Ajouter une intégration**,
   recherchez **Llama Meter** et renseignez :
   - Hôte : `localhost` (par défaut)
   - Port : `9101` (par défaut)
   - Intervalle d'interrogation : `60` s (par défaut)

   L'intégration teste la connexion (`GET /metrics`) avant d'accepter la
   configuration.

## Installation manuelle (secours)

Si HACS n'est pas disponible :

1. Copiez le dossier `custom_components/llama_meter` de ce dépôt vers
   `/config/custom_components/llama_meter` sur votre serveur Home Assistant.
2. **Redémarrez Home Assistant.**
3. Ajoutez l'intégration via **Paramètres → Appareils et services →
   Ajouter une intégration → Llama Meter**.

## Entités exposées

Un seul appareil « **Llama Meter** » (fabricant « Llama Meter ») regroupe :

| Entité | Métrique | Unité | Classe | Notes |
|---|---|---|---|---|
| Argent économisé (LLM local) | `llamacpp:money_saved_eur_total` | € | total_increasing | 3 décimales |
| Jetons LLM (total) | `llamacpp:all_tokens_permanent_total` | — | total_increasing | |
| Jetons LLM (input) | `llamacpp:input_tokens_permanent_total` | — | total_increasing | v4 serveur requise |
| Jetons LLM (output) | `llamacpp:output_tokens_permanent_total` | — | total_increasing | v4 serveur requise |
| Rentabilité GPU (24 h) | `llamacpp:gpu_payback_days_24h` | j | measurement | `-1` → indisponible |
| Rentabilité GPU (7 j) | `llamacpp:gpu_payback_days_7d` | j | measurement | `-1` → indisponible |
| Tokmeter en ligne (capteur binaire) | `llamacpp:tokmeter_up` | — | connectivity | `on` si valeur = 1 |

Une métrique absente du endpoint rend l'entité **indisponible** (None),
jamais d'erreur.

## Migration depuis les anciens sensors `rest:`

Si vous suiviez déjà le endpoint avec des capteurs `rest:` dans
`configuration.yaml`, supprimez le bloc suivant (puis redémarrez HA) :

```yaml
# ===== À SUPPRIMER : anciens sensors rest: llama-tokmeter =====
sensor:
  - platform: rest
    name: "Llama Meter"
    resource: http://localhost:9101/metrics
    scan_interval: 60
    value_template: >-
      {% set ns = namespace(money=0) %}
      ...
```

L'intégration HACS prend le relais avec les mêmes données, sans
configuration YAML.

## Dépannage

- **« Rentabilité GPU (24 h / 7 j) » indisponible** : la valeur `-1` renvoyée
  par le tokmeter signifie « **pas encore rentable** » (le payback n'est pas
  encore atteint). L'intégration traduit volontairement `-1` en entité
  **indisponible** : c'est normal, pas un bug.
- **Capteurs input/output absents** : votre serveur `meter.py` n'est pas
  encore en v4 ; mettez-le à jour pour les voir apparaître.
- **Vérifier le endpoint** :
  ```bash
  curl http://localhost:9101/metrics | grep '^llamacpp:'
  ```
- **Journaux** : Paramètres → Journal, ou activez le niveau `debug` pour le
  loader `custom_components.llama_meter`.

## Licence

MIT
