#!/usr/bin/env python
# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for VisaFG Windows Agent (T10.1).

This spec produces a single-file executable that bundles:
- Python 3.12 runtime
- All visafg dependencies (FastAPI, Playwright, etc.)
- Playwright Chromium browser

Build:
    pyinstaller packaging/windows/agent.spec

Output:
    dist/visafg-agent.exe

Notes:
- The executable is unsigned by default; code signing requires D-027 resolution.
- Playwright browsers must be installed via: playwright install chromium
- Runtime dependencies: Windows 10/11 with admin rights for browser installation.
"""

import os
import sys
from pathlib import Path

# PyInstaller configuration
block_cipher = None

# Get the project root for relative paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

# Additional data files to include
additional_datas = []

# Hidden imports for Playwright and its dependencies
hidden_imports = [
    # Core visafg modules
    "visafg",
    "visafg.agent",
    "visafg.agent.cli",
    "visafg.agent.runner",
    "visafg.agent.client",
    "visafg.agent.identity",
    "visafg.agent.provider",
    "visafg.agent.provider.base",
    "visafg.agent.provider.browser",
    "visafg.agent.provider.mock",
    "visafg.agent.browser",
    "visafg.agent.browser.session",
    "visafg.agent.browser.profiles",
    "visafg.agent.browser.forms",
    "visafg.common",
    "visafg.common.config",
    "visafg.common.crypto",
    "visafg.common.errors",
    "visafg.common.normalization",
    "visafg.common.version",
    # httpx and anyio (Playwright dependencies)
    "httpx",
    "httpx._content",
    "httpx._content.read_to_bytes",
    "anyio",
    "anyio._utils",
    "anyio.from_thread",
    "anyio.from_thread._threads",
    "contextvars",
    "email",
    "email.charset",
    "email.mime",
    "email.mime.base",
    "email.mime.text",
    "email.mime.multipart",
    # Playwright core modules
    "playwright",
    "playwright.sync_api",
    "playwright.sync_api._api_types",
    "playwright.sync_api._impl",
    "playwright._repo",
    "playwright._service",
    "playwright._transport",
    "playwright._utils",
    "playwright._websockets",
    "playwright_stubs",
    # Cryptography / JWT
    "cryptography",
    "cryptography.fernet",
    "cryptography.hazmat",
    "cryptography.hazmat.backends",
    "cryptography.hazmat.backends.windows",
    "cryptography.hazmat.primitives",
    "cryptography.hazmat.primitives.asymmetric",
    "cryptography.hazmat.primitives.ciphers",
    "jwt",
    "jwt.api_jwt",
    "jwt.api_jwt",
    "jwt.algorithms",
    "jwt.exceptions",
    "jwt.utils",
    # SQLAlchemy
    "sqlalchemy",
    "sqlalchemy.engine",
    "sqlalchemy.engine.url",
    "sqlalchemy.orm",
    "sqlalchemy.orm.session",
    "sqlalchemy.pool",
    # Alembic (migrations)
    "alembic",
    "alembic.config",
    "alembic.runtime",
    "alembic.script",
    "alembic.environment",
    # FastAPI/Uvicorn
    "fastapi",
    "fastapi.applications",
    "fastapi.routing",
    "starlette",
    "starlette.applications",
    "uvicorn",
    "uvicorn._config",
    "uvicorn._main",
    # JSON handling
    "json",
    "json.scanner",
    # Typing extensions
    "typing_extensions",
    # UUID
    "uuid",
    # Timezone handling  
    "zoneinfo",
    # Base64 encoding
    "base64",
    "binascii",
    # Datetime
    "datetime",
    "time",
    # Platform-specific
    "ctypes",
    "ctypes.wintypes",
    # pathlib
    "pathlib",
]

# PyInstaller analysis
a = Analysis(
    [PROJECT_ROOT / "src" / "visafg" / "agent" / "cli.py"],
    pathex=[str(PROJECT_ROOT / "src"), str(PROJECT_ROOT)],
    binaries=[],
    datas=additional_datas,
    hiddenimports=hidden_imports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "tkinter",
        "test",
        "unittest",
        "email.mime.audio",
        "email.mime.image",
        "email.mime.video",
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

# PyInstaller collection
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

# Executables
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="visafg-agent",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,  # GUI app - no console window
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,  # Set via build.ps1 after obtaining D-027 resolution
    entitlements_file=None,
)

# Collateral (installation metadata)
collateral = COLLECT(
    exe,
    a.binaries,
    a.datas,
    a.scripts,
    strip=False,
    upx=True,
    name="visafg-agent",
)