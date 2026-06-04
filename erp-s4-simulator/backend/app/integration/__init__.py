"""Integration layer - SAP BTP side-by-side simulation."""
from app.integration.webhook import WebhookAdapter  # noqa: F401
from app.integration.rfc_mock import RFCMock  # noqa: F401
from app.integration.event_mesh import EventMeshClient  # noqa: F401
