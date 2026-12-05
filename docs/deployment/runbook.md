# VisaFG Operations Runbook (T10.3)

## Overview

This runbook provides operating instructions for the VisaFG coordination system, including incident response, backup/restore procedures, monitoring, and maintenance operations.

---

## Incident Response

### Types of Incidents

| Type | Contact Owner | Runbook Step |
|------|---------------|--------------|
| Data breach / unauthorized access | Security lead | IR-1 |
| Lost Windows agent device | Device owner | IR-2 |
| Lost Android device | Phone owner | IR-3 |
| Backend unavailable | Infrastructure lead | IR-4 |
| Provider site blocked/challenge | Operator | IR-5 |
| SMS relay malfunction | Device owner | IR-6 |

### IR-1: Data Breach / Unauthorized Access

**Immediate Actions:**
1. Isolate the affected system (disable network access if needed)
2. Document the incident details (time, scope, access logs)
3. Alert security lead and legal contact
4. Generate backup evidence (unredacted logs, database snapshot) if policy requires

**Recovery:**
1. Change compromised credentials (owner password, device tokens)
2. Revoke all affected device enrollments from dashboard
3. Rotate encryption keys if secret compromise is confirmed
4. Review audit events for unauthorized actions

### IR-2: Lost Windows Agent Device

**Recovery Steps:**
1. **Owner Action:** Open dashboard → Devices/Agents → Find affected Windows agent
2. **Revoke:** Click "Revoke Agent" - this immediately invalidates the local identity
3. **Verify:** Check that heartbeat stops and task assignments are rejected
4. **Re-enroll:** On new device, run `visafg-agent.exe enroll --code <new-code>`

**Data on Lost Device:**
- Local identity (DPAPI-protected, tied to Windows account)
- Session cookies (ephemeral, cleared when agent stops)
- No permanent storage of OTPs or sensitive data

### IR-3: Lost Android Device

**Recovery Steps:**
1. Open dashboard → Devices → Find affected Android relay
2. Click "Revoke Device"
3. Set new verification window preference before re-enrolling
4. Install app on replacement device and enroll with new code

**Data on Lost Device:**
- Bearer token (stored in Android Keystore, no export)
- No persistent OTP or SMS content storage

### IR-4: Backend Unavailable

**Diagnostic Steps:**
1. Check `GET /api/v1/health` endpoint
2. Verify database connectivity
3. Check logs for errors (database, migration, or external service issues)
4. Check resource usage (disk, memory, CPU)

**Recovery Options:**
1. Restart backend service (`systemctl restart visa-backend`)
2. If database issue: restore from backup (see Backup/Restore section)
3. If migration required: run `visafg-backend migrate`

### IR-5: Provider Site Blocked/Challenge

**Operator Action:**
1. Check dashboard → Requests → Affected request
2. Mark status as `needs_manual`
3. Review challenge details in request's audit events
4. Document the challenge in the support channel
5. Wait for operator guidance or provider resolution

**System Behavior:**
- The system automatically pauses at challenges
- No blind retry occurs
- Operator must manually acknowledge

### IR-6: SMS Relay Malfunction

**Diagnostic Steps:**
1. Phone owner: Open app → Check status message
2. Dashboard: Device should show `offline` or error state
3. Check: Network connectivity, SMS permission, app background restrictions

**Recovery:**
1. Restart app
2. Resend enrollment code from dashboard
3. Re-grant SMS permission if denied
4. Disable battery optimization for the app

---

## Backup and Restore

### Current Backup Strategy (D-022)

Database: SQLite in WAL mode with foreign keys enforced.

**Backup Command:**
```bash
# Create a consistent backup
sqlite3 visafg.db "VACUUM INTO 'visafg-backup.db';"
# Or copy the WAL+floor files
cp visafg.db visafg-backup.db
cp visafg.db-wal visafg-backup.db-wal
```

**Backup Location:**
- Default: Local file system (owner-controlled)
- Recommended: Encrypted external storage or cloud object storage

### Restore Procedure

1. Stop the backend service
2. Replace the database file (include -wal for SQLite)
3. Re-apply migrations if schema version changed: `visafg-backend migrate`
4. Verify application startup

### Retention Policy (D-028 - OPEN)

Retention rules have not been implemented. Current status:
- D-028 remains OPEN - owner must specify retention periods
- Manual deletion supported through API:
  - Individuals: `DELETE /api/v1/applicants/{id}`
  - Requests: `DELETE /api/v1/booking-requests/{id}`

**Evidence retention:** Audit events are immutable and cannot be deleted (compliance requirement).

---

## Monitoring

### Health Endpoints

| Endpoint | Purpose | Expected Response |
|----------|---------|-------------------|
| `GET /api/v1/health` | Liveness/readiness | `{"status": "ok"}` |
| `GET /api/v1/dashboard/overview` | Operational overview | JSON with counts |

### Key Metrics to Monitor

| Metric | Alert Threshold | Action |
|--------|-----------------|--------|
| Agent heartbeat age | > 2 minutes | Check agent connectivity |
| Device heartbeat age | > 2 minutes | Check relay app status |
| Database write errors | Any | Check disk space |
| Failed task rate | > 5% | Check provider availability |
| Request stuck in state > 1 hour | Any | Manual intervention needed |

### Log Locations

- Console output: `journalctl -u visa-backend -f` or container logs
- Application logs: Written to stdout (container-friendly)
- Audit events: In database, query via dashboard or API

---

## Migrations

### Running Migrations

```bash
# Apply pending migrations
visafg-backend migrate

# Check current revision
visafg-backend revision --show-current
```

### Safe Migration Procedure

1. Back up database before migration
2. Apply migration
3. Verify application startup
4. Check dashboard for data integrity

### Rollback Migrations

SQLite migrations are forward-only. If a migration fails:

1. Restore database from pre-migration backup
2. Identify the failing migration
3. Fix the migration script
4. Re-run from backup

---

## Rollback Strategy

### Windows Agent Rollback

**Version:** Tracked by build date/hash in `VERSION` file.

**Rollback Steps:**
1. Stop current agent: `visafg-agent.exe heartbeat --state stopping`
2. Replace executable with previous version
3. Verify agent connects with correct version
4. Dashboard will show agent health restored

**Update Verification:**
- SHA-256 hash must match published checksum
- Version is reported in agent capabilities

### Database Rollback

Use backup files created by `VACUUM INTO` command.

---

## Deployment Checklist

### Pre-Deployment

- [ ] Security review complete (T100)
- [ ] All tests pass
- [ ] Database migrations applied
- [ ] TLS certificates installed
- [ ] Secrets loaded via environment
- [ ] Backup completed
- [ ] Monitoring configured

### Deployment

- [ ] Deploy to staging environment
- [ ] Smoke test critical paths
- [ ] Verify dashboard connectivity
- [ ] Send test enrollment to agent
- [ ] Send test enrollment to device

### Post-Deployment

- [ ] Verify backup schedule
- [ ] Confirm monitoring alerts
- [ ] Document rollout completion
- [ ] Notify operators of new version

---

## Contact and Escalation

| Issue | Contact Method | Response Time |
|-------|----------------|---------------|
| Critical security | security@visafg.local | 1 hour |
| Production outage | ops@visafg.local | 4 hours |
| Data recovery | ops@visafg.local | 24 hours |
| Feature requests | product@visafg.local | 3 days |

---

## Data Flow Diagram

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  Dashboard UI   │────▶│  Backend API    │────▶│  SQLite DB     │
└─────────────────┘     └─────────────────┘     └─────────────────┘
       │                        │
       │              ┌─────────▼─────────┐
       │              │  Device Registry  │
       │              │  (Agents/Devices) │
       │              └─────────┬─────────┘
       │                        │
┌──────┴──────┐          ┌──────▼──────┐
│ Windows     │          │  Android    │
│ Agent       │◄────────▶│  Relay      │
│ (Browser)   │  HTTPS   │  (SMS)      │
└─────────────┘          └─────────────┘
```

---

## Documentation References

- **API Contracts:** `specs/001-visa-appointment-platform/contracts/`
- **Architecture:** `specs/001-visa-appointment-platform/plan.md`
- **Security:** `specs/001-visa-appointment-platform/checklists/security.md`
- **Decisions:** `docs/lean-plan/decisions.md`

---

**Document Version:** 1.0.0 (2026-12-05)
**Related Tasks:** T10.3
**Status:** Documentation complete; automated monitoring/alerting deferred to production deployment