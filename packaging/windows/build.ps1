<#
.SYNOPSIS
    Build script for VisaFG Windows Agent executable (T10.1).

.DESCRIPTION
    This script builds an unsigned Windows EXE for the VisaFG Agent using PyInstaller.
    Code signing requires resolution of D-027 (signing certificate purchase/approval).

.PARAMETER InstallBrowser
    Install Playwright Chromium browser before building. Default: $true

.PARAMETER Sign
    Sign the executable after building (requires CODE_SIGN_CERTIFICATE env var).
    Default: $false (unsigned build)

.PARAMETER OutputDir
    Output directory for the built executable. Default: "dist"

.EXAMPLE
    # Build unsigned executable
    .\build.ps1

    # Build and sign (requires certificate)
    $env:CODE_SIGN_CERTIFICATE = "path/to/cert.pfx"
    .\build.ps1 -Sign

.NOTES
    Prerequisites:
    - Python 3.12 (from python.org or Microsoft Store)
    - pip and venv available in PATH
    - Windows 10/11 with admin rights (for Playwright browser install)

    Runtime Dependencies:
    - Windows 10/11 (Windows 7 not supported due to API requirements)
    - 64-bit architecture
    - Internet access for initial browser download
    - ~200MB disk space for browser binaries

    Author: VisaFG Team
    Version: 1.0.0
#>

param(
    [switch]$InstallBrowser = $true,
    [switch]$Sign = $false,
    [string]$OutputDir = "dist"
)

$ErrorActionPreference = "Stop"
$BuildRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectRoot = Split-Path -Parent $BuildRoot
$AgentName = "visafg-agent"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "VisaFG Windows Agent Build Script" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Verify Python 3.12 is available
Write-Host "Checking Python version..." -ForegroundColor Yellow
$pythonVersion = python --version 2>&1
if (-not $pythonVersion -match "Python 3\.12") {
    Write-Error "Python 3.12 is required. Found: $pythonVersion"
    exit 1
}
Write-Host "✓ Found: $pythonVersion"

# Create virtual environment if needed
$venvPath = Join-Path $ProjectRoot ".venv"
if (-not (Test-Path $venvPath)) {
    Write-Host "Creating virtual environment..." -ForegroundColor Yellow
    python -m venv $venvPath
}

# Activate virtual environment
Write-Host "Activating virtual environment..." -ForegroundColor Yellow
& "$venvPath\Scripts\Activate.ps1"

# Install dependencies
Write-Host "Installing dependencies..." -ForegroundColor Yellow
pip install --upgrade pip
pip install pyinstaller playwright cryptography httpx fastapi uvicorn sqlalchemy alembic anyio

# Install Playwright browsers
if ($InstallBrowser) {
    Write-Host "Installing Playwright Chromium browser..." -ForegroundColor Yellow
    playwright install chromium
    # Install system dependencies if needed
    playwright install-deps chromium
}

# Clean previous builds
Write-Host "Cleaning previous builds..." -ForegroundColor Yellow
Remove-Item -Path "$ProjectRoot\dist" -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item -Path "$ProjectRoot\build" -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item -Path "$ProjectRoot\*.spec" -Force -ErrorAction SilentlyContinue

# Copy spec file to project root for PyInstaller
$specSource = Join-Path $BuildRoot "agent.spec"
$specDest = Join-Path $ProjectRoot "agent.spec"
Copy-Item $specSource $specDest

# Build the executable
Write-Host "Building executable with PyInstaller..." -ForegroundColor Yellow
Push-Location $ProjectRoot
try {
    $buildResult = pyinstaller --clean --onefile agent.spec 2>&1
    if ($LASTEXITCODE -ne 0) {
        Write-Error "PyInstaller failed. Output:"; Write-Error $buildResult
        exit 1
    }
    Write-Host "✓ Build completed successfully"
}
finally {
    Pop-Location
}

# Sign the executable (if certificate is available)
if ($Sign) {
    if (-not $env:CODE_SIGN_CERTIFICATE) {
        Write-Warning "CODE_SIGN_CERTIFICATE not set. Skipping signing."
    }
    elseif (-not (Test-Path $env:CODE_SIGN_CERTIFICATE)) {
        Write-Warning "Certificate file not found: $($env:CODE_SIGN_CERTIFICATE)"
    }
    else {
        Write-Host "Signing executable..." -ForegroundColor Yellow
        $certThumbprint = Get-ChildItem $env:CODE_SIGN_CERTIFICATE | Select-Object -ExpandProperty Thumbprint
        $exePath = Join-Path $ProjectRoot "dist\visafg-agent.exe"
        
        if (Test-Path $exePath) {
            # Sign with signtool (requires Windows SDK)
            signtool sign /f $env:CODE_SIGN_CERTIFICATE /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 $exePath
            Write-Host "✓ Executable signed"
        }
    }
}
else {
    Write-Host "⚠ Build is UNSIGNED. Code signing is blocked on D-027." -ForegroundColor Yellow
    Write-Host "  To sign: set CODE_SIGN_CERTIFICATE and run with -Sign"
}

# Verify output
$exePath = Join-Path $ProjectRoot "dist\visafg-agent.exe"
if (Test-Path $exePath) {
    $fileSize = [math]::Round((Get-Item $exePath).Length / 1MB, 2)
    Write-Host ""
    Write-Host "========================================" -ForegroundColor Green
    Write-Host "Build completed!" -ForegroundColor Green
    Write-Host "========================================" -ForegroundColor Green
    Write-Host "Output: $exePath"
    Write-Host "Size: $fileSize MB"
    Write-Host ""
    Write-Host "To install, run on target Windows machine:"
    Write-Host "  1. Copy visafg-agent.exe to user's AppData folder"
    Write-Host "  2. Run: visafg-agent.exe"
    Write-Host ""
    Write-Host "For auto-start configuration, use:"
    Write-Host "  Task Scheduler or registry: HKCU\Software\Microsoft\Windows\CurrentVersion\Run"
}
else {
    Write-Error "Build failed: Executable not found at $exePath"
    exit 1
}

# Cleanup
Remove-Item $specDest -Force -ErrorAction SilentlyContinue