# Homelab Security Engineering Roadmap & ITIL Backlog
**Maintainer:** Yovanny Cenobio  
**Guiding Principles (ITIL 4):** Start where you are • Progress iteratively with feedback • Keep it simple and practical • Optimize and automate  
**Primary Goal:** Reinforce CompTIA Security+ (SY0-701) & Infrastructure/Detection Security Engineer skills on lean hardware (`8 GB` -> `16 GB` RAM upgrade planned).

---

## Completed Milestones (Sprints 1–5)
- [x] **Sprint 1 — Multi-City Crime Data Lake:** Normalized 1.09M+ public records across 5 U.S. jurisdictions into MariaDB (`national_crime_lake`) with composite deduplication.
- [x] **Sprint 2 — RBAC Portal & Audit Telemetry:** Built Python/Flask query portal with `admin`/`analyst` RBAC, parameterized SQL, and MariaDB `access_audit_log`.
- [x] **Sprint 3 — Zero-Trust Mesh & SIEM Pipeline:** Deployed Tailscale WireGuard access (`100.110.124.79`) and UDP/5514 JSON log streaming to Raspberry Pi SIEM (`dc1` / `192.168.50.10`).
- [x] **Sprint 4 — Automated SOAR Containment:** Built forced-command SSH (`id_ed25519_soar`) + `soar-block-ip` active response (`UFW` block on `TCP/5050`) with strict IPv4 validation and safety allowlists.
- [x] **Sprint 5 — Windows AD Telemetry, Bridge Quarantine & 15m TTL Recovery:** Streamed Windows Security Event IDs (`4625`, `4720`, `4728`) from `WIN2K22-SRV` (`10.10.10.75`), added `LIBVIRT_FWI` VM quarantine, and implemented 15-minute (`900s`) self-healing TTL auto-unblocking.

---

## Queued Backlog (Next Projects)

### Project A: Linux Host-Based Intrusion & Privilege Escalation Detection (`auth.log` -> `dc1`)
- **Objective:** Stream `/var/log/auth.log` authentication and privilege events from the Debian host and `Debian-Automation-Gateway` over UDP/5514 to `siem_detector.py` on `dc1`.
- **Planned Detection Rules:**
  - `SSH_BRUTE_FORCE` (`CRITICAL`): `>= 5` `Failed password` or `Invalid user` entries within 60s -> trigger `soar-block-ip`.
  - `SUDO_PRIV_ESCALATION` (`HIGH`): Any failed `sudo` attempt (`authentication failure` / `user NOT in sudoers`) or unexpected root shell escalation.
- **Security+ (SY0-701) Alignment:** Linux endpoint auditing, PAM authentication logs, and HIDS alerting.

### Project B: Suricata IDS + Custom SIEM Cross-Source Correlation (`eve.json` -> `siem_detector.py`)
- **Objective:** Tail `/var/log/suricata/eve.json` (`alert` events) on `dc1` (`192.168.50.10`) and correlate network IDS signatures (e.g., port scans or SQLi/XSS payloads against DVWA) with host/application/AD logs.
- **Planned Detection Rule:**
  - `MULTI_VECTOR_INTRUSION` (`CRITICAL`): Trigger automated SOAR containment when the same source IP fires both a Suricata IDS alert and an application/AD authentication failure within 5 minutes.
- **Security+ (SY0-701) Alignment:** Multi-source SIEM correlation, false-positive reduction, and IDS/IPS integration.

### Project C: Automated ITIL Post-Incident RCA & Timeline Generator
- **Objective:** Trigger a Python reporting script whenever `soar-block-ip` executes containment to correlate all matching events for the attacker IP across `audit.json`, `events.json`, `alerts.log`, and `soar_actions.log`.
- **Deliverable:** Auto-generated Markdown **ITIL Incident & Root Cause Analysis (RCA) Report** (`incident_<timestamp>_<ip>.md`).
- **Security+ (SY0-701) Alignment:** NIST Incident Response lifecycle (Post-Incident Activity / Lessons Learned) & ITIL Incident Management.

### Hardware Upgrade Milestone
- [ ] **RAM Expansion (`8 GB` -> `16 GB` DDR3L-1600 SO-DIMM):** Install second 8 GB module (`M471B1G73EB0-YK0`) in HP EliteBook 850 G2 to enable dual-channel memory mode and eliminate SSD swap pressure during concurrent VM + SIEM workloads.
