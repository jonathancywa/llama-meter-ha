"""Constants for the Llama Meter integration."""

from __future__ import annotations

DOMAIN = "llama_meter"

DEFAULT_HOST = "localhost"
DEFAULT_PORT = 9101
DEFAULT_SCAN_INTERVAL = 60  # seconds

CONF_HOST = "host"
CONF_PORT = "port"
CONF_SCAN_INTERVAL = "scan_interval"

# Request timeout (seconds) when polling the metrics endpoint.
REQUEST_TIMEOUT = 10

# EUR -> CHF exchange rate: free APIs (no key required), tried in order.
# Primary source is Frankfurter (ECB reference rates); the fallback is
# open.er-api.com. The rate is refreshed at most every FX_REFRESH_INTERVAL
# and retried on the next coordinator update after a failure.
FX_REFRESH_INTERVAL = 12 * 3600  # seconds (12 h)
FX_PROVIDERS: tuple[str, ...] = (
    "https://api.frankfurter.dev/v1/latest?from=EUR&to=CHF",
    "https://open.er-api.com/v6/latest/EUR",
)

# Metric names as exposed by llama-tokmeter (OpenMetrics text format,
# lines starting with "ai:" since meter v6; the legacy "llamacpp:"
# prefix from meters <= v5 is still accepted by the parser). Only the
# known metrics are kept.
METRIC_MONEY_SAVED = "money_saved_eur_total"
METRIC_ALL_TOKENS = "all_tokens_permanent_total"
METRIC_INPUT_TOKENS = "input_tokens_permanent_total"
METRIC_OUTPUT_TOKENS = "output_tokens_permanent_total"
METRIC_PAYBACK_24H = "gpu_payback_days_24h"
METRIC_PAYBACK_7D = "gpu_payback_days_7d"
# Not yet exposed by meter.py (checked 2026-12-17): the sensor stays
# "unavailable" until the server starts reporting this metric.
METRIC_PAYBACK_3D = "gpu_payback_days_3d"
# Added for llama-tokmeter v5 (2026-12-16).
METRIC_SERVER_STATE = "server_state"
METRIC_AVG_TOKENS_3D = "avg_tokens_per_day_3d"
METRIC_AVG_MONEY_3D = "avg_money_eur_per_day_3d"
METRIC_CACHE_HIT_RATIO = "cache_hit_ratio"
# Added for llama-tokmeter v7.4 (2026-12-21): 24 h sliding-window cache
# hit ratio (increase(cached[24h]) / increase(input[24h])).
METRIC_CACHE_HIT_RATIO_24H = "cache_hit_ratio_24h"
# Added for llama-tokmeter v7.8 (2026-12-31): instant decode/prompt
# throughput (tokens/s), smoothed over 3 polls; 0 when the matching state
# is not active (meter v7.8+).
METRIC_DECODE_SPEED = "decode_tokens_per_second"
METRIC_PROMPT_SPEED = "prompt_tokens_per_second"
# v1.13.0-pre4 fix: these two were defined but never listed in
# ALL_METRICS below, so the coordinator never parsed them and the
# sensors stayed unavailable ("inconnu") even on meter v7.8+.
METRIC_TOKMETER_UP = "tokmeter_up"
# Added for llama-tokmeter v6 (multi-backend llama.cpp + maya):
# ai:backend reports the detected engine (0 unknown, 1 llama.cpp,
# 2 maya). The meter also gained a "queued" server state (3) for maya.
METRIC_BACKEND = "backend"
# Added for llama-tokmeter v7 (multi-source monitoring):
# ai:backends_count = number of distinct backends monitored.
# ai:backends_types = comma-separated list (e.g. "llamacpp,maya").
METRIC_BACKENDS_COUNT = "backends_count"
METRIC_BACKENDS_TYPES = "backends_types"
# Added for llama-tokmeter v7.1: meter version (info metric, stored as string).
METRIC_TOKMETER_VERSION = "tokmeter_version"
# Added for llama-tokmeter v7.5 (2026-12-25): caller attribution.
# ai:caller_info{caller,detail,model} 1 — in-flight request (absent when idle).
# ai:caller_recent_info{caller,detail,model,index} 1 — 10 most recent
# completed requests (index 0 = most recent).
METRIC_CALLER_INFO = "caller_info"
METRIC_CALLER_RECENT_INFO = "caller_recent_info"

# Derived metrics computed locally (not from the tokmeter endpoint).
METRIC_EUR_CHF_RATE = "eur_chf_rate"
METRIC_MONEY_SAVED_CHF = "money_saved_chf_total"

ALL_METRICS: tuple[str, ...] = (
    METRIC_MONEY_SAVED,
    METRIC_ALL_TOKENS,
    METRIC_INPUT_TOKENS,
    METRIC_OUTPUT_TOKENS,
    METRIC_PAYBACK_24H,
    METRIC_PAYBACK_7D,
    METRIC_PAYBACK_3D,
    METRIC_SERVER_STATE,
    METRIC_AVG_TOKENS_3D,
    METRIC_AVG_MONEY_3D,
    METRIC_CACHE_HIT_RATIO,
    METRIC_CACHE_HIT_RATIO_24H,
    METRIC_DECODE_SPEED,
    METRIC_PROMPT_SPEED,
    METRIC_TOKMETER_UP,
    METRIC_BACKEND,
    METRIC_BACKENDS_COUNT,
    METRIC_BACKENDS_TYPES,
    METRIC_TOKMETER_VERSION,
    METRIC_CALLER_INFO,
    METRIC_CALLER_RECENT_INFO,
)
