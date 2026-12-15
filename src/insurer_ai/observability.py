"""Optional OpenTelemetry export to Application Insights (the store behind Foundry tracing)."""

import logging

from insurer_ai.config.settings import Settings

logger = logging.getLogger("insurer_ai.observability")


def configure_tracing(settings: Settings) -> bool:
    """Returns True when telemetry export was switched on."""
    connection_string = settings.applicationinsights_connection_string
    if not connection_string:
        return False
    try:
        from azure.monitor.opentelemetry import configure_azure_monitor
    except ImportError:
        logger.warning("azure-monitor-opentelemetry is not installed; tracing stays off")
        return False
    configure_azure_monitor(connection_string=connection_string)
    return True
