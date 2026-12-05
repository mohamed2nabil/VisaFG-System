"""Request-scoped browser profiles and the visible session (Phase 8).

Form helpers live in `visafg.agent.browser.forms` and the browser adapter in
`visafg.agent.provider.browser`; keeping them out of this package initializer
avoids a provider/browser import cycle.
"""
from visafg.agent.browser.profiles import (
    InvalidRequestId,
    ProfileBusy,
    ProfileConflict,
    ProfileError,
    ProfileManager,
    ProfileNotFound,
    RequestProfile,
)
from visafg.agent.browser.session import BrowserSession, BrowserSessionError

__all__ = [
    "BrowserSession",
    "BrowserSessionError",
    "InvalidRequestId",
    "ProfileBusy",
    "ProfileConflict",
    "ProfileError",
    "ProfileManager",
    "ProfileNotFound",
    "RequestProfile",
]
