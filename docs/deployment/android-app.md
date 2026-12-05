# Android Relay Application Deployment Guide (T10.2)

## Overview

The VisaFG Android relay application is a consent-based SMS verification relay that forwards only eligible verification events to the central backend. This document describes the distribution procedure, upgrade process, and revocation/offboarding workflow.

**Status:** Phase 6 implementation is BLOCKED in this environment (no Android SDK, adb, or Gradle installed). This document provides the distribution and operational procedures based on the resolved specifications.

## Supported Platforms

### Android Version Matrix

| Requirement | Value | Rationale |
|-------------|-------|-----------|
| **Minimum SDK** | 26 (Android 8.0 Oreo) | D-013: Broad compatibility with ordinary Android phones |
| **Target SDK** | 34 (Android 14) | D-024: Resolved implementation details |
| **Architecture** | ARM64 (arm64-v8a), ARM (armeabi-v7a) | Standard APK splits |

### Device Prerequisites

- Android 8.0 or later
- Google Play Store access (recommended) **OR** manual APK installation capability
- Physical SMS capability (cannot be fulfilled by VOIP or web-based numbers)
- At least 10MB free storage

## Distribution Method

### Primary: Internal Distribution (Recommended for Phase 6)

Since D-012 (distribution channel) remains OPEN, the recommended approach for initial deployment is:

1. **Manual APK Distribution** - Distribute through secure channels (encrypted email, secure file share, or physical USB)
2. **MD5/SHA-256 Checksum** - Published alongside the APK for integrity verification
3. **QR Code Installation** - For simplified sideloading on test devices

### Alternative: Google Play Store

**Important:** SMS permissions in Android 13+ (API 32+) are subject to Google Play policy review. Before using Play Store distribution:

1. Complete Google Play's SMS/MMS permissions policy review
2. Demonstrate that SMS reading is the core functionality, not incidental
3. Provide privacy policy and user consent flows

**Policy Requirements:**
- App must be the primary and only SMS-related functionality
- Explicit user consent must be obtained before reading SMS
- Users must understand what data is accessed

## Installation Procedure

### Step 1: Download and Verify

```bash
# Verify checksum (example)
echo "expected-sha256  app-release.apk" | sha256sum -c
```

### Step 2: Enable Installation from Unknown Sources

On Android 8.0+:
1. Go to **Settings** → **Apps & notifications** → **Special app access** → **Install unknown apps**
2. Select the source app (Files, Chrome, etc.)
3. Toggle **Allow from this source**

### Step 3: Install the APK

1. Open the downloaded APK file (via file manager or browser)
2. Tap **Install**
3. Review and accept permissions:
   - `RECEIVE_SMS` - To receive verification codes
   - `INTERNET` - To send events to backend gateway
   - (Optional) `FOREGROUND_SERVICE` - For background operation

### Step 4: Launch and Register

1. Open the VisaFG Relay app
2. Tap **Enroll Device**
3. Enter the enrollment code provided by the owner through the dashboard
4. Confirm phone number ownership (app will display a test message in the app)
5. Grant consent when prompted for SMS access

### Step 5: Verify Connection

The app will send a test heartbeat to the backend. The dashboard should show:
- Device status: `active`
- Last seen: recent timestamp
- Consent status: `granted`

## Required Permissions

| Permission | Required | Purpose | Consent Required |
|------------|----------|---------|------------------|
| `RECEIVE_SMS` | Yes | Receive verification codes from providers | Yes |
| `INTERNET` | Yes | Send events to backend gateway | Yes |
| `FOREGROUND_SERVICE` | Yes | Maintain background operation | No (runtime behavior) |
| `WAKE_LOCK` | Optional | Keep CPU during message processing | No |
| `ACCESS_NETWORK_STATE` | Optional | Detect connectivity | No |

### Permission Rationale

**D-008 Resolution:** SMS reading permission is only granted after explicit user consent during enrollment. The app never reads SMS in bulk; it only processes verification messages that are explicitly armed by the operator through the dashboard.

**Privacy Protection:**
- Only messages from verified senders (providers) are processed
- No message content is stored beyond the 5-minute verification window
- OTP values are never logged, stored, or exposed in audit events

## Secure Pairing Between Phone and Owner

### Enrollment Flow

1. **Owner initiates** device enrollment from the dashboard
2. Backend generates a **single-use, expiring challenge code** (D-021)
3. **Phone owner receives** the code (via secure channel)
4. **App submits** code to `/devices/enrollments` endpoint
5. Backend validates code and issues a **bearer token**
6. Token is **stored in Android Keystore** (D-024)

### Device Credentials

- **Token Storage:** Android Keystore (AES-256 encrypted, hardware-backed when available)
- **Token Scope:** `device` scope (D-021)
- **Token Lifetime:** Long-lived until revoked
- **Revocation Check:** Performed on each heartbeat

### Verification: Connected Status

The phone owner can verify connection by checking:

1. **In App:** Device status shows "Connected" with last-seen timestamp
2. **In Dashboard:** Device appears in the Devices list with:
   - `online: true` (if heartbeat received within 60s)
   - `status: active`
   - Valid `last_seen_at` timestamp

## Upgrade Procedure

### Version Numbering

Follow Semantic Versioning 2.0.0:

```
MAJOR.MINOR.PATCH
e.g., 1.2.3
```

| Segment | When to Increment |
|---------|-------------------|
| MAJOR | Breaking changes, token format incompatibility |
| MINOR | New features, backward compatible |
| PATCH | Bug fixes, security patches |

### Upgrade Process

#### OTA Update (When Available)

If distributed via Google Play:
1. Updates are delivered automatically or prompted
2. Users tap **Update** in Play Store
3. App migrates data on first launch
4. Old version is uninstalled automatically

#### Manual Update (Sideloaded)

1. Download new APK version
2. Verify checksum
3. Uninstall old version (recommended for token migration)
4. Install new version
5. **Re-enroll** (tokens are not migrated between versions for security)

### Token Behavior During Upgrades

```
┌─────────────────┐
│  Old Version    │  New Version
│  Token expires  │  Re-enrollment required
│  on upgrade     │  (security boundary)   
└────────┬────────┘              
         │                       
         v                       
┌─────────────────┐              
│  Revoke old     │              
│  device         │              
└─────────────────┘              
```

**Rationale:** Security best practice - tokens stored in Keystore cannot be safely migrated. Users must re-enroll to establish new device identity.

### Compatibility Expectations

| App Version | Backend API Version | Compatible |
|-------------|---------------------|------------|
| 1.x         | 1.x                 | Yes        |
| 2.x         | 1.x                 | No - re-enroll required |
| 1.x         | 2.x                 | Yes (backward compatible) |

## Revocation and Offboarding

### Backend Revocation (Primary Method)

**Procedure:**

1. Owner opens Dashboard → Devices
2. Finds target device in the list
3. Clicks **Revoke Device** button
4. System:
   - Sets `status = revoked`
   - Sets `revoked_at = now()`
   - Invalidates bearer token
   - Creates audit event `device.revoked`

**Result:**
- Device cannot authenticate subsequent requests
- Device appears as `revoked` in dashboard
- Any pending verification windows are terminated

### Lost or Replaced Phone

**When the phone is lost or replaced:**

1. **Immediate Action (if remotely possible):**
   - Owner revokes the old device from dashboard
   - New device must re-enroll with fresh code

2. **If device is stolen:**
   - Token is stored in Android Keystore (device-level encryption)
   - No remote wipe possible - physical device required
   - Revocation is the only protection mechanism
   - Owner should also consider Google Account security actions

3. **New Device Setup:**
   - Owner generates new enrollment code from dashboard
   - Install APK on new phone
   - Complete enrollment with new code
   - Verify connection

### Removing Stored Credentials (Local App Data)

**App Uninstall:**
- App data (including Keystore entries) is removed on uninstall
- No separate deletion step needed

**Manual Data Removal (if needed):**
```bash
# On rooted device, or via Settings
Settings → Apps → VisaFG Relay → Storage → Clear storage
Settings → Apps → VisaFG Relay → Force stop
```

### Uninstalling the App

**Standard Uninstall:**

1. Long-press app icon
2. Tap **Uninstall**
3. Confirm

**Result:**
- APK removed from device
- App data removed (including Keystore entries)
- No further communication with backend
- Device record becomes stale (offline after 60s)

## Stopping SMS Forwarding Without Uninstalling

### Pause Relay Feature

**In-App Action:**
1. Open VisaFG Relay app
2. Navigate to Settings
3. Toggle **Pause Relay** to ON
4. App stops processing incoming SMS

**Backend Action:**
1. Dashboard → Devices → Select device
2. Click **Pause Device**
3. Device status changes to `paused`

**Behavior:**
- App continues running but rejects verification events
- Dashboard shows `status: paused`
- No new events forwarded until resumed
- Existing verification windows are not affected

## Revocation Confirmation

### How to Verify a Revoked Device Can No Longer Authenticate

**Test Method:**
1. Revoke device from dashboard
2. Device attempts to send verification event:
   - Backend validates bearer token → **401 Unauthorized**
   - Event is rejected
   - Audit event `verification_event_redacted` created with reason `device_revoked`
3. Dashboard shows device status as `revoked`

**Expected API Response (if intercepted):**
```http
POST /relay/v1/verification-events HTTP/1.1
Authorization: Bearer <token>

HTTP/1.1 401 Unauthorized
{
  "error": "Device revoked",
  "code": "DEVICE_REVOKED"
}
```

## Consent Withdrawal

### User-Initiated Consent Withdrawal

**In-App Flow:**
1. Open VisaFG Relay app
2. Go to Settings → Privacy
3. Tap **Withdraw Consent**
4. Confirm dialog explains:
   - SMS forwarding will stop
   - Data will be deleted
   - Device will be marked inactive in dashboard

5. App:
   - Sets local consent flag to `false`
   - Stops SMS processing
   - Sends consent withdrawal event to backend
   - Schedules self-uninstall (optional)

### Backend Response to Consent Withdrawal

1. Dashboard marks device as `consent_revoked`
2. Device cannot receive new enrollment challenges
3. Existing tokens become invalid
4. Audit event recorded: `consent.withdrawn`

## Troubleshooting

### Common Issues

| Symptom | Cause | Resolution |
|---------|-------|------------|
| "App won't receive SMS" | SMS permission denied | Go to Settings → Apps → VisaFG → Permissions → SMS → Allow |
| "Device shows offline" | No network or battery optimization | Check internet, disable battery optimization for app |
| "Verification not received" | Wrong phone number or message format | Verify phone number in dashboard, check provider message format |
| "Enrollment failed" | Invalid/corrected code | Request new code from dashboard |
| "Token error" | Token expired or revoked | Re-enroll device |

### Verification Flow Debugging

1. **Check device status in dashboard** - look for errors or offline state
2. **Verify phone number** - ensure it matches what the provider sends to
3. **Check provider messages** - are they in expected format?
4. **Review audit events** - look for `verification_event_redacted` with reasons

### Support Procedure

If users contact support:

1. **Verify ownership** - confirm phone owner identity
2. **Check device status** - dashboard shows active/online
3. **Review audit logs** - no suspicious activity
4. **Remote guidance** - walk through troubleshooting
5. **Escalate if needed** - for lost device security concerns

## Release Checklist

Before distributing an Android release:

- [ ] APK builds successfully with resolved dependencies
- [ ] All unit tests pass (including relay protocol tests)
- [ ] Instrumentation tests pass on real device
- [ ] SMS permissions flow tested on Android 12+
- [ ] Background operation tested (Doze mode, app standby)
- [ ] Token storage verified in Android Keystore
- [ ] Consent flow tested end-to-end
- [ ] Revocation tested - device properly rejects events
- [ ] Audit events recorded correctly
- [ ] SHA-256 checksum generated and published
- [ ] Privacy policy updated for new features
- [ ] Release notes documented with upgrade instructions

## Documentation References

- **API Contracts:** `specs/001-visa-appointment-platform/contracts/sms-api.yaml`
- **Data Model:** `docs/lean-plan/database.md` (especially `android_device`, `verification_window`, `verification_event_redacted`)
- **Decision Register:** `docs/lean-plan/decisions.md` (D-007, D-008, D-012, D-024)
- **Security:** `docs/lean-plan/constitution.md`

---

**Document Version:** 1.0.0 (2026-12-05)
**Related Task:** T10.2
**Status:** Documentation complete; Android SDK build verification BLOCKED (environment limitation)