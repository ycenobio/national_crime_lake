# Homelab Security Engineering Roadmap & ITIL Backlog
**Maintainer:** Yovanny Cenobio  
**Guiding Principles (ITIL 4):** Start where you are • Progress iteratively with feedback • Keep it simple and practical • Optimize and automate  
**Primary Goal:** Reinforce CompTIA Security+ (SY0-701) & Infrastructure/Detection Security Engineer skills on lean hardware (`8 GB` -> `16 GB` RAM upgrade planned).

---

## Completed Milestones (Sprints 1–10)
- [x] **Sprint 1 — Multi-City Crime Data Lake:** Normalized 1.09M+ public records across 5 U.S. jurisdictions into MariaDB (`national_crime_lake`) with composite deduplication.
- [x] **Sprint 2 — RBAC Portal & Audit Telemetry:** Built Python/Flask query portal with `admin`/`analyst` RBAC, parameterized SQL, and MariaDB `access_audit_log`.
- [x] **Sprint 3 — Zero-Trust Mesh & SIEM Pipeline:** Deployed Tailscale WireGuard access (`100.110.124.79`) and UDP/5514 JSON log streaming to Raspberry Pi SIEM (`dc1` / `192.168.50.10`).
- [x] **Sprint 4 — Automated SOAR Containment:** Built forced-command SSH (`id_ed25519_soar`) + `soar-block-ip` active response (`UFW` block on `TCP/5050`) with strict IPv4 validation and safety allowlists.
- [x] **Sprint 5 — Windows AD Telemetry, Bridge Quarantine & 15m TTL Recovery:** Streamed Windows Security Event IDs (`4625`, `4720`, `4728`) from `WIN2K22-SRV` (`10.10.10.75`), added `LIBVIRT_FWI` VM quarantine, and implemented 15-minute (`900s`) self-healing TTL auto-unblocking.
- [x] **Sprint 6 — Linux HIDS & Privilege Escalation Detection:** Streamed `systemd-journald` / `auth.log` authentication and `sudo` privilege events from Debian host to `dc1` SIEM with automated `SSH_BRUTE_FORCE` and `SUDO_PRIV_ESCALATION` alerting.
- [x] **Sprint 7 — Suricata IDS + SIEM Cross-Source Correlation:** Integrated Suricata `eve.json` alerts on `dc1` (`192.168.50.10`) with host/AD telemetry for multi-vector intrusion correlation.
- [x] **Sprint 8 — Automated ITIL Post-Incident RCA & Timeline Generator (`~/projects/itil-rca`):** Built Python log parser, cross-source correlator, and Markdown RCA generator (`INC-20261219-1021`).
- [x] **Sprint 9 — Cross-Jurisdiction Crime & Missing-Persons Intelligence Module (`national_crime_lake`):** Added FBI/public missing-persons ETL, multi-city incident ingestion, `/api/search` audit logging, and green GitHub Actions CI (`Flake8`, `Bandit`, MariaDB 10.11 schema validation).
- [x] **Sprint 10 — ITIL Change Management, CMDB & CAB Simulation (`~/projects/itil-cab`):** Built SQLite CMDB/RFC CLI (`itsm_cab.db`, `rfc_manager.py`), executed `RFC-20261219-001` (`nftables` + `ufw` containment & Samba DNS AXFR hardening), and completed Post-Implementation Review (`CLOSED_SUCCESSFUL`).
- [x] **Sprint 11 — SOAR Kernel/CMDB State Reconciler & Crash-Recovery Verification (`~/projects/itil-cab`):** Enabled boot-persistent `nftables.service` (`inet zero_trust_lab` / `@soar_blocklist`), built `soar_state_reconciler.py` + `soar-state-reconciler.service` (with least-privilege `/etc/sudoers.d/soar-nft`), and validated mid-flight `SIGKILL` split-brain recovery (`test_partial_apply_recovery.py`) with zero duplicate rules or RFC tickets.
- [x] **Sprint 12 — Zero-Trust Multi-VLAN Segmentation & Inter-VLAN ACL Lab (`~/labs/ccna`):** Built and verified a Cisco Packet Tracer Router-on-a-Stick topology (`R1` ISR 4331, `SW1` 2960, VLAN 50 Management `192.168.50.0/24`, VLAN 10 Servers `10.10.10.0/24`, VLAN 99 Untrusted `172.16.99.0/24`, Native VLAN 999 trunking) enforcing stateless extended ACLs (`established` / `echo-reply` return rules + lateral isolation).
- [x] **Sprint 13 — Automated CMDB Baseline & Multi-Host Drift Detection (`~/projects/itil-cab`):** Seeded `cmdb_baselines` and `cmdb_drift_events` in `itsm_cab.db`, deployed `cmdb_drift_auditor.py` across `CI-001` (`dc1-raspi4`), `CI-002` (`debian-kvm-host`), and `CI-003` (`win-srv-2022`) on a 15-minute `systemd` timer (`cmdb-drift-auditor.timer`), and validated automated drift detection, RFC deduplication, and auto-resolution (`test_cmdb_drift_detection.py`).

---

## Upcoming Backlog & Hardware Milestones
- [ ] **RAM Expansion (`8 GB` -> `16 GB` DDR3L-1600 SO-DIMM):** Install second 8 GB module (`M471B1G73EB0-YK0`) in HP EliteBook 850 G2 to enable dual-channel memory mode and eliminate SSD swap pressure during concurrent VM + SIEM workloads.
