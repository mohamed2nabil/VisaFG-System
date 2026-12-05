"""Local synthetic provider used only for tests and demos (D-023)."""
from visafg.mockprovider.server import create_server, serve
from visafg.mockprovider.site import MockSite, MockSlot

__all__ = ["MockSite", "MockSlot", "create_server", "serve"]
