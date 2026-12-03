"""Azure Application Insights, optional (part F0, 3 Dec 2026). Active only when the app setting
APPLICATIONINSIGHTS_CONNECTION_STRING is set AND the package azure-monitor-opentelemetry is installed
(requirements-monitoring.txt; not in requirements.txt, so the site never needs it): then every request (its timing and
status), every error and the "rightprice" log lines go to Application Insights. Otherwise nothing is imported and
nothing happens. Whatever goes wrong here is said in one line on stderr and never stops the app.
docs/adr/0012-monitoring.md."""
import os
import sys

ENV = "APPLICATIONINSIGHTS_CONNECTION_STRING"
_state = {"active": False, "why": "not configured"}


def setup(app):
    if not os.environ.get(ENV, "").strip():
        _state.update(active=False, why=f"{ENV} is not set")
        return False
    try:
        from azure.monitor.opentelemetry import configure_azure_monitor
    except Exception as e:      # not installed, or installed with clashing OpenTelemetry parts: never stop the app
        _state.update(active=False, why="azure-monitor-opentelemetry could not be loaded" + ("" if isinstance(e, ImportError) else f" ({type(e).__name__})"))
        print(f"RightPrice: {ENV} is set but {_state['why']}: Application Insights is off", file=sys.stderr, flush=True)
        return False
    try:
        configure_azure_monitor(logger_name="rightprice")
        try:
            from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
            FastAPIInstrumentor.instrument_app(app, excluded_urls="mcp/health")
        except Exception as e:          # requests not traced; the logs still go
            print(f"RightPrice: Application Insights without request tracing ({type(e).__name__}: {e})", file=sys.stderr, flush=True)
        _state.update(active=True, why="on")
        return True
    except Exception as e:
        _state.update(active=False, why=f"{type(e).__name__}: {e}"[:300])
        print(f"RightPrice: Application Insights could not start: {_state['why']}", file=sys.stderr, flush=True)
        return False


def state():
    return dict(_state)
