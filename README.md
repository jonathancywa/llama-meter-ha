# Llama Meter — Home Assistant Integration

Track the money you save and the tokens consumed by your local LLM
(llama.cpp) thanks to **llama-tokmeter**, the Prometheus/OpenMetrics
metrics server.

## Overview

This integration periodically polls the metrics endpoint
`http://<tokmeter-host>:9101/metrics` (OpenMetrics text format) and exposes the
values in Home Assistant:

- **Money saved (local LLM)**: the euros saved by using the local LLM
  compared to an equivalent cloud API, with a **Swiss franc (CHF) equivalent**
  (since v1.1.0, rate refreshed every 12 h).
- **LLM tokens (total / input / output)**: permanent counters of the tokens
  processed.
- **GPU payback (24 h / 7 d)**: return-on-investment (payback) period of the
  GPU, in days.
- **Tokmeter online**: binary sensor indicating whether the tokmeter answers.

No external dependency: Python standard library and Home Assistant
utilities only.

## Prerequisites

- A **llama-tokmeter** server (`meter.py`, v4 or later) reachable at
  **`<your-tokmeter-host>:9101`**, with the `/metrics` endpoint in
  OpenMetrics format.
- The `input_tokens_permanent_total`, `output_tokens_permanent_total`,
  `gpu_payback_days_24h` and `gpu_payback_days_7d` metrics only exist since
  **v4** on the server side. The integration also works with an earlier
  version: those sensors simply stay "unavailable" (None), without any
  error.
- Home Assistant **2025.1.0** or later.

## Installation via Home Assistant Marketplace (formerly HACS, built-in since HA 2026.11) (recommended)

1. Open **Settings → Marketplace** in Home Assistant.
2. Go to **Custom repositories** (⋮ menu → **Repositories** in older UIs).
3. Add a **custom repository**:
   - URL: `https://github.com/jonathanuser/llama-meter-ha` (owner:
     `jonathanuser`)
   - Category: **Integration**
4. Click **Discover**, then find **Llama Meter** and download it.
5. **Restart Home Assistant.**
6. Go to **Settings → Devices & services → Add integration**, search for
   **Llama Meter** and fill in:
   - Host: the IP or hostname of your llama-tokmeter server
   - Port: `9101` (default)
   - Polling interval: `60` s (default)

   The integration tests the connection (`GET /metrics`) before accepting
   the configuration.

   > **Changing the configuration later (v1.3.0+).** From
   > **Settings → Devices & services → Llama Meter → ⋮ → Configure /
   > Modify options**, the host, port and polling interval can be changed
   > at any time without re-adding the integration; the integration
   > reloads automatically with the new values.

> **Note (HACS → Marketplace).** On Home Assistant **older than 2026.11**,
> the classic **HACS** UI applies with identical steps (HACS sidebar → ⋮ →
> Repositories → Custom repositories). The repository spec is the same
> `hacs.json` file in both cases: it is what both HACS and the built-in
> Marketplace read. Existing custom repositories added in HACS migrate
> automatically to the Marketplace on first start after the 2026.11 upgrade.

> **Note (Marketplace = GitHub only).** The built-in Marketplace (and HACS)
> accepts **GitHub repositories only** (GitLab/Gitea/Forgejo support is a
> known limitation tracked in Home Assistant Discussion #5404), so this
> project is published on GitHub.

## Manual installation (fallback)

If the Marketplace (or HACS) is not available:

1. Copy the `custom_components/llama_meter` folder from this repository to
   `/config/custom_components/llama_meter` on your Home Assistant server.
2. **Restart Home Assistant.**
3. Add the integration via **Settings → Devices & services →
   Add integration → Llama Meter**.

## Exposed entities

A single "**Llama Meter**" device (manufacturer "Llama Meter") groups:

| Entity | Metric | Unit | State class | Notes |
|---|---|---|---|---|
| Argent économisé (LLM local) | `ai:money_saved_eur_total` | € | total_increasing | 3 decimal places |
| Argent économisé (CHF) | dérivé : euros économisés × taux EUR/CHF | CHF | total_increasing | 3 decimal places ; taux rafraîchi toutes les 12 h |
| Taux EUR/CHF | API Frankfurter (BCE), repli open.er-api.com | — | measurement | 4 decimal places |
| Jetons LLM (total) | `ai:all_tokens_permanent_total` | — | total_increasing | |
| Jetons LLM (input) | `ai:input_tokens_permanent_total` | — | total_increasing | server v4 required |
| Jetons LLM (output) | `ai:output_tokens_permanent_total` | — | total_increasing | server v4 required |
| Rentabilité GPU (24 h) | `ai:gpu_payback_days_24h` | days | measurement | `-1` → unavailable |
| Rentabilité GPU (7 j) | `ai:gpu_payback_days_7d` | days | measurement | `-1` → unavailable |
| Rentabilité GPU (3 j) | `ai:gpu_payback_days_3d` | days | measurement | `-1` → unavailable ; meter **v5.1** requis |
| État du serveur LLM | `ai:server_state` | — | enum | « Inactif » / « Lecture du prompt » / « Génération » / « En file d'attente » (meter **v6**) / « Réflexion » / « Appel d'outil » / « Rechargement » (meter **v6.1**, maya) / « Inconnu » ; `-1` → « Inconnu » (visible, pas unavailable) ; meter **v5** requis |
| Backend LLM | `ai:backend` | — | enum | « llama.cpp » / « Maya » / « Inconnu » ; meter **v6** requis |
| Backends surveillés | `ai:backends_count` + `ai:backends_types` | — | (texte) | ex. « 1 backend (Maya) » ou « 2 backends (llama.cpp, Maya) » ; meter **v7** requis |
| Version du tokmeter | `ai:tokmeter_version` | — | (texte) | ex. « 7.1.2 » ; meter **v7.1** requis |
| Jetons LLM / jour (3 j) | `ai:avg_tokens_per_day_3d` | tok/j | measurement | `-1` → unavailable ; meter **v5** requis |
| Argent économisé / jour (3 j) | `ai:avg_money_eur_per_day_3d` | €/jour | measurement | `-1` → unavailable ; meter **v5** requis |
| Taux de cache (prompt) | `ai:cache_hit_ratio` | ratio 0..1 | measurement | 0.967 = 96,7 % ; `-1` → unavailable ; meter **v5** requis |
| Taux de cache (prompt, 24 h) | `ai:cache_hit_ratio_24h` | ratio 0..1 | measurement | fenêtre glissante 24 h ; `-1` → unavailable ; meter **v7.4** requis |
| Appelant (requête en cours) | `ai:caller_info` | — | (texte) | ex. « openwebui-ui », « opencode-cli », « n8n-api », « n8n:builder », « inconnu » ; inconnu quand le moteur est inactif ; attributs `detail` / `model` ; meter **v7.5** requis |
| Derniers appelants | `ai:caller_recent_info` | — | (texte) | appelant de la requête terminée la plus récente ; attribut `recent` = liste des 10 dernières requêtes ; meter **v7.5** requis |
| Tokmeter en ligne (binary sensor) | `ai:tokmeter_up` | — | connectivity | `on` if value = 1 |

Metrics use the neutral `ai:` prefix since llama-tokmeter **v6** (multi-backend
llama.cpp + maya). The legacy `llamacpp:` prefix (meter ≤ v5) is still parsed,
so older meters keep working. Since meter **v7**, the tokmeter can monitor
**multiple endpoints** (`LLAMA_METRICS_URLS`, comma-separated) and cumulates
the totals across all sources; the « Backends surveillés » sensor then reports
how many backends and which types are monitored. Since meter **v7.5**, the
tokmeter can also attribute each request to its **caller** (Open-WebUI audit
log + n8n SQLite DB, read-only): the « Appelant (requête en cours) » and
« Derniers appelants » sensors expose it (see below).

Entity display names come from the integration's translations and stay in
French in the table above (they are defined in
`custom_components/llama_meter/translations/`).

A metric missing from the endpoint makes the entity **unavailable** (None),
never an error.

### Caller attribution sensors (v1.10.0, meter v7.5+)

Two sensors expose **who** is calling the LLM:

- **Appelant (requête en cours)** (`ai:caller_info`): the caller of the
  in-flight request. The meter only exposes the series while a request is
  active, so the sensor is **unknown** when the engine is idle (normal).
  State attributes: `detail` (Open-WebUI audit user or n8n thread) and
  `model`.
- **Derniers appelants** (`ai:caller_recent_info`): the caller of the most
  recent **completed** request. State attribute `recent`: list of up to 10
  `{caller, detail, model}` entries, most recent first.

Known caller values: `openwebui-ui` (browser), `opencode-cli`, `n8n-api`,
`n8n:builder` / `n8n:agent` / `n8n:memory:reflector` / `n8n:memory:observer` /
`n8n:workflow:<id>` (refined through the n8n DB), `inconnu` (no match).

Requires **llama-tokmeter v7.5** with attribution enabled
(`ATTRIB_ENABLED=true`, the default). On older meters — or with attribution
disabled — both entities stay **unavailable**.

### Enum sensors — possible states

Two sensors use an enumerated state instead of a number. Their raw metric
value is mapped by the integration; anything unexpected falls back to
`unknown`.

**LLM server state** (`ai:server_state`) — the live activity of the LLM
backend:

| Raw value | Option | FR | EN | Backend | Meaning |
|---|---|---|---|---|---|
| `0` | `idle` | Inactif | Idle | llama.cpp + maya | No request being processed |
| `1` | `prompt` | Lecture du prompt | Reading prompt | llama.cpp + maya | Reading/processing the prompt (prefill) |
| `2` | `generating` | Génération | Generating | llama.cpp + maya | Generating tokens (decode) |
| `3` | `queued` | En file d'attente | Queued | maya (v6) | Request waiting in queue |
| `4` | `thinking` | Réflexion | Thinking | maya (v6.1) | Generating, reasoning/thinking phase |
| `5` | `tool` | Appel d'outil | Tool call | maya (v6.1) | Generating, calling a tool |
| `6` | `reload` | Rechargement | Reloading | maya (v6.1) | Reloading the context |
| `-1` / other | `unknown` | Inconnu | Unknown | — | Backend unreachable or unrecognised value (stays visible, not unavailable) |

States `3`–`6` require meter **v6/v6.1** (maya backend). On a llama.cpp
backend only `0`/`1`/`2`/`unknown` occur.

**LLM backend** (`ai:backend`) — which engine the meter detected:

| Raw value | Option | FR | EN |
|---|---|---|---|
| `0` | `unknown` | Inconnu | Unknown |
| `1` | `llamacpp` | llama.cpp | llama.cpp |
| `2` | `maya` | Maya | Maya |

Requires meter **v6**. On older meters the entity stays `unavailable`.

### Formatted display sensors (v1.2.0)

Six sensors named "… (formatted)" show the same values in a human-friendly
form with an adaptive unit: `850`, `1.2k`, `12.5k`, `1.5M`, `2.3Md`
(k = thousand, M = million, Md = billion). Their state is a **string**:
use them on dashboards, and keep the original sensors for automations and
exact history (state class and long-term statistics remain on the
originals).

| Formatted sensor | Source sensor |
|---|---|
| Argent économisé (LLM local) (formaté) | Argent économisé (LLM local) |
| Argent économisé (CHF) (formaté) | Argent économisé (CHF) |
| Jetons LLM (total) (formaté) | Jetons LLM (total) |
| Jetons LLM (input) (formaté) | Jetons LLM (input) |
| Jetons LLM (output) (formaté) | Jetons LLM (output) |
| Jetons LLM / jour (3 j) (formaté) | Jetons LLM / jour (3 j) |

## Migration from the old `rest:` sensors

If you were already tracking the endpoint with `rest:` sensors in
`configuration.yaml`, remove the following block (then restart HA):

```yaml
# ===== TO REMOVE: old llama-tokmeter rest: sensors =====
sensor:
  - platform: rest
    name: "Llama Meter"
    resource: http://<your-tokmeter-host>:9101/metrics
    scan_interval: 60
    value_template: >-
      {% set ns = namespace(money=0) %}
      ...
```

The HACS integration takes over with the same data, without any YAML
configuration.

## Troubleshooting

- **"Rentabilité GPU (24 h / 7 j)" unavailable**: the `-1` value returned by
  the tokmeter means "**not yet profitable**" (the payback has not been
  reached yet). The integration deliberately translates `-1` into an
  **unavailable** entity: this is normal, not a bug.
- **Caller sensors unavailable**: the meter must be **v7.5+** with
  attribution enabled (`ATTRIB_ENABLED=true`). Note that « Appelant
  (requête en cours) » is *unknown* when the engine is idle — that is
  normal (the metric series does not exist when idle).
- **Input/output sensors missing**: your `meter.py` server is not yet on v4;
  update it to make them appear.
- **Check the endpoint**:
  ```bash
  curl http://<your-tokmeter-host>:9101/metrics | grep '^ai:'
  ```
- **Logs**: Settings → Logs, or enable the `debug` level for the
  `custom_components.llama_meter` loader.

## License

MIT