from __future__ import annotations

import logging
from unittest.mock import Mock

import pytest

from app import telemetry


@pytest.fixture(autouse=True)
def reset_telemetry(monkeypatch: pytest.MonkeyPatch):
    application_logger = logging.getLogger(telemetry.LOGGER_NAMESPACE)
    original_level = application_logger.level
    monkeypatch.setattr(telemetry, "_configured", False)
    monkeypatch.delenv("APPLICATIONINSIGHTS_CONNECTION_STRING", raising=False)
    monkeypatch.delenv("AZURE_CLIENT_ID", raising=False)
    yield
    application_logger.setLevel(original_level)


def test_telemetry_is_skipped_without_complete_settings() -> None:
    assert telemetry.configure_telemetry() is False


def test_telemetry_uses_managed_identity_and_privacy_bounded_options(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("APPLICATIONINSIGHTS_CONNECTION_STRING", "not-a-real-secret")
    monkeypatch.setenv("AZURE_CLIENT_ID", "test-client-id")
    credential = object()
    credential_factory = Mock(return_value=credential)
    configurator = Mock()
    monkeypatch.setattr(
        telemetry,
        "_load_azure_monitor",
        lambda: (credential_factory, configurator),
    )

    assert telemetry.configure_telemetry() is True
    assert telemetry.configure_telemetry() is True
    credential_factory.assert_called_once_with(client_id="test-client-id")
    configurator.assert_called_once_with(
        connection_string="not-a-real-secret",
        credential=credential,
        logger_name="ttb_label_verifier",
        traces_per_second=1.0,
        enable_live_metrics=False,
        disable_offline_storage=True,
    )
    assert logging.getLogger("ttb_label_verifier").level == logging.INFO


def test_telemetry_failure_does_not_prevent_startup(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    monkeypatch.setenv("APPLICATIONINSIGHTS_CONNECTION_STRING", "not-a-real-secret")
    monkeypatch.setenv("AZURE_CLIENT_ID", "test-client-id")

    def fail_to_load() -> tuple[Mock, Mock]:
        raise ImportError("dependency unavailable")

    monkeypatch.setattr(telemetry, "_load_azure_monitor", fail_to_load)

    with caplog.at_level(logging.WARNING, logger="ttb_label_verifier.telemetry"):
        assert telemetry.configure_telemetry() is False

    assert "telemetry_configuration_failed error_type=ImportError" in caplog.text
    assert "dependency unavailable" not in caplog.text
