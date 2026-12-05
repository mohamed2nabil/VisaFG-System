# Windows Agent Deployment Guide (T10.1)

## Overview

The VisaFG Windows Agent is packaged as a single-file executable using PyInstaller. This document describes the packaging process, runtime requirements, and deployment procedure.

## Build Process

### Prerequisites

- **Python 3.12**: Required for building the agent (PyInstaller requirement)
- **Windows 10/11**: Target platform; Windows 7 not supported due to API requirements
- **64-bit architecture**: The agent requires x64 Windows
- **Admin rights**: Required for Playwright browser installation (one-time)

### Building from Source

```powershell
# Clone the repository
git clone <repo-url>
cd visa-fg

# Build the executable
cd packaging\windows
.\build.ps1
```

### Build Options

| Parameter | Default | Description |
|-----------|---------|-------------|
| `-InstallBrowser` | `$true` | Install Playwright Chromium browser |
| `-Sign` | `$false` | Sign the executable after building |
| `-OutputDir` | `"dist"` | Output directory |

### Signed Builds

Code signing requires resolution of **D-027** (signing certificate purchase/approval). Until resolved, builds are unsigned.

To sign a build after obtaining a certificate:

```powershell
$env:CODE_SIGN_CERTIFICATE = "path\to\certificate.pfx"
.\build.ps1 -Sign
```

## Output

The build produces:

- `dist/visafg-agent.exe` - Standalone executable (~50-100MB depending on dependencies)

## Runtime Dependencies

### System Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| OS | Windows 10 1809 | Windows 11 22H2+ |
| Architecture | x64 | x64 |
| RAM | 2GB | 4GB+ |
| Disk Space | 500MB | 1GB+ |
| .NET Framework | 4.7.2 | 4.8+ |

### Bundled Dependencies

The executable bundles:

- Python 3.12 runtime
- Playwright Chromium browser (~200MB compressed)
- FastAPI/Uvicorn server components
- SQLAlchemy and Alembic
- Cryptography library (DPAPI integration on Windows)
- httpx HTTP client
- All project dependencies

### External Dependencies (Not Bundled)

- **Internet connection**: Required for backend communication
- **Windows credential storage**: DPAPI used for token encryption

## Installation Procedure

### Per-User Installation

1. Download `visafg-agent.exe` from the approved distribution channel
2. Verify the file hash matches the published SHA-256
3. Place the executable in the user's local AppData folder:
   ```
   %LOCALAPPDATA%\VisaFG\agent\visafg-agent.exe
   ```
4. Run once to enroll:
   ```
   visafg-agent.exe enroll --backend-url https://backend.example.com --code <enrollment-code> --name "My PC"
   ```

### Auto-Start Configuration

The agent does not auto-start by default. Users may enable it via:

**Option 1: Task Scheduler (Recommended)**
```powershell
$action = New-ScheduledTaskAction -Execute "$env:LOCALAPPDATA\VisaFG\agent\visafg-agent.exe" -Argument "run"
$trigger = New-ScheduledTaskTrigger -AtLogOn
Register-ScheduledTask -TaskName "VisaFG Agent" -Action $action -Trigger $trigger -RunLevel Limited
```

**Option 2: Registry**
```reg
[HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Run]
"VisaFG Agent"="\"%LOCALAPPDATA%\\VisaFG\\agent\\visafg-agent.exe\" run"
```

## Update Procedure

### Update Mechanism

Updates are delivered via the backend API. The agent checks for updates during enrollment and can be manually updated by re-running the installer.

### Rollback

To rollback:
1. Stop the agent: `visafg-agent.exe heartbeat --state stopping`
2. Replace the executable with the previous version
3. Restart: `visafg-agent.exe run`

## Uninstallation / Data Deletion

### Complete Removal

The agent stores data in:
- `%LOCALAPPDATA%\VisaFG\agent\identity.bin` - Encrypted agent credentials (DPAPI-protected)
- `%LOCALAPPDATA%\VisaFG\agent\profiles\` - Browser profiles per request

To completely uninstall:

```powershell
Stop-Process -Name "visafg-agent" -Force  # If running
Remove-Item -Path "$env:LOCALAPPDATA\VisaFG" -Recurse -Force
```

### Data Retention Policy

Agent data is:
- **Local only**: No applicant data stored on the backend
- **Ephemeral**: Browser profiles deleted after session completion
- **Encrypted**: Tokens protected by Windows DPAPI

## Distribution Notes

### Blocked Items

- **D-027**: Code signing certificate is OPEN (purchase/approval required)
- **D-014/D-017**: Hosting/provider details are OPEN

### Verification

Before distribution:
1. Verify SHA-256 hash matches the build log
2. Run on a clean Windows 11 VM to verify:
   - Clean install succeeds
   - Enrollment completes
   - Heartbeat establishes connection
   - Browser launches and can navigate

## Troubleshooting

### Common Issues

| Symptom | Cause | Resolution |
|---------|-------|------------|
| "Agent not enrolled" | No identity file | Run `visafg-agent.exe enroll` |
| "Backend connection refused" | Wrong URL or network issue | Verify `VISAFG_BACKEND_URL` environment variable |
| "Browser failed to start" | Chromium not installed | Re-run build with `-InstallBrowser` |
| "Token not valid" | Revocation or expired | Re-enroll with new code |

### Logs

The agent logs to stdout. For debugging:
```powershell
.\visafg-agent.exe run 2>&1 | Tee-Object -FilePath agent.log
```

## Release Checklist

- [ ] PyInstaller build succeeds without errors
- [ ] Executable runs on Windows 11 test machine
- [ ] Clean installation verified
- [ ] Enrollment completes successfully
- [ ] Heartbeat establishes connection
- [ ] Browser launches and can display mock provider
- [ ] SHA-256 hash recorded for distribution
- [ ] Documentation updated with version number

---
*Document version: 1.0.0 (2026-12-05)*