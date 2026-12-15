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

# Metric names as exposed by llama-tokmeter (OpenMetrics text format,
# lines starting with "llamacpp:"). Only the 7 known metrics are kept.
METRIC_MONEY_SAVED = "money_saved_eur_total"
METRIC_ALL_TOKENS = "all_tokens_permanent_total"
METRIC_INPUT_TOKENS = "input_tokens_permanent_total"
METRIC_OUTPUT_TOKENS = "output_tokens_permanent_total"
METRIC_PAYBACK_24H = "gpu_payback_days_24h"
METRIC_PAYBACK_7D = "gpu_payback_days_7d"
METRIC_TOKMETER_UP = "tokmeter_up"

ALL_METRICS: tuple[str, ...] = (
    METRIC_MONEY_SAVED,
    METRIC_ALL_TOKENS,
    METRIC_INPUT_TOKENS,
    METRIC_OUTPUT_TOKENS,
    METRIC_PAYBACK_24H,
    METRIC_PAYBACK_7D,
    METRIC_TOKMETER_UP,
)
