"""Privacy-bounded Azure Monitor initialization.

Telemetry is optional so a monitoring outage or missing local dependency never
prevents a reviewer from using the verification workflow.
"""

from __future__ import annotations

import logging
import os
from collections.abc import Callable
from threading import Lock
from typing import Any

LOGGER = logging.getLogger("ttb_label_verifier.telemetry")
LOGGER_NAMESPACE = "ttb_label_verifier"
_CONFIGURATION_LOCK = Lock()
_configured = False


def _load_azure_monitor() -> tuple[Callable[..., Any], Callable[..., None]]:
    from azure.identity import ManagedIdentityCredential
    from azure.monitor.opentelemetry import configure_azure_monitor

    return ManagedIdentityCredential, configure_azure_monitor


def configure_telemetry() -> bool:
    """Configure Azure Monitor once when its managed-identity settings exist."""
    global _configured

    if _configured:
        return True

    connection_string = os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING", "").strip()
    client_id = os.getenv("AZURE_CLIENT_ID", "").strip()
    if not connection_string or not client_id:
        return False

    with _CONFIGURATION_LOCK:
        if _configured:
            return True
        try:
            credential_factory, monitor_configurator = _load_azure_monitor()
            credential = credential_factory(client_id=client_id)
            monitor_configurator(
                connection_string=connection_string,
                credential=credential,
                logger_name=LOGGER_NAMESPACE,
                traces_per_second=1.0,
                enable_live_metrics=False,
                disable_offline_storage=True,
            )
            logging.getLogger(LOGGER_NAMESPACE).setLevel(logging.INFO)
        except Exception as exc:  # monitoring must not take down the review app
            LOGGER.warning("telemetry_configuration_failed error_type=%s", type(exc).__name__)
            return False
        _configured = True
        LOGGER.info("telemetry_configured authentication=managed_identity")
        return True
