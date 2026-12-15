# National Crime Data Lake & Security Audit Platform

A self-hosted multi-city crime analytics platform and security telemetry lab built on Debian Trixie, MariaDB, and Python Flask, managed using **Scrum** sprints and **ITIL** practices.

## System Architecture

```text
+-----------------------------------------------------------------------------------+

|               NATIONAL CRIME DATA LAKE & SECURITY AUDIT PLATFORM                  |
|                    (Managed via Scrum Sprints & ITIL Practices)                   |
+-----------------------------------------------------------------------------------+

  [ EXTERNAL OPEN DATA APIs ]                        [ REMOTE & LOCAL CLIENTS ]
  +-------------------------+                        +------------------------+

  |  Los Angeles (LAPD)     |                        |  Mobile Browser (4G/5G)|
  |  Chicago PD (Socrata)   |                        |  Desktop Browser (LAN) |
  |  New York City (NYPD)   |                        +-----------+------------+
  |  Seattle PD (Socrata)   |                                    |
  |  Austin PD (Socrata)    |                                    v
  +------------+------------+                        +------------------------+

               |                                     | Encrypted HTTPS Tunnel |
               v                                     | (Cloudflare / Tailscale|
  +-------------------------+                        |   - Sprint 3 Target)   |

  |   PYTHON ETL PIPELINE   |                        +-----------+------------+
  |  - ingest_cities.py     |                                    |
  |  - ingest_nyc.py        |                                    v
  |  - Schema Normalization |                        +------------------------+
  |  - INSERT IGNORE Dedup  |                        |  PYTHON FLASK WEB APP  |
  +------------+------------+                        |  - RBAC (Admin/Viewer) |

               |                                     |  - Parameterized SQL   |
               |   (Least-Privilege User: crime_app) |  - Device/IP Telemetry |
               +------------------+------------------+-----------+------------+

                                  |                              |
                                  v                              v
  +-------------------------------------------------------------------------------+

  |                    MARIADB DATA LAKE (Debian Trixie Host)                     |
  |                                                                               |
  |  +-----------------------------------+   +---------------------------------+  |
  |  |  national_crime_lake.incidents    |   |  national_crime_lake.           |  |
  |  |  - 1,094,918+ Normalized Rows     |   |  access_audit_log               |  |
  |  |  - Composite Deduplication Keys   |   |  - User, IP, Mobile/Desktop UA  |  |
  |  |  - Indexed City/Date/Category     |   |  - Endpoint, Query JSON, Status |  |
  |  +-----------------------------------+   +----------------+----------------+  |
  +-----------------------------------------------------------|-------------------+
                                                              |
                                                              v
  +-------------------------------------------------------------------------------+

  |               DEFENSE-IN-DEPTH MONITORING & SIEM PIPELINE                     |
  |  +-----------------------------------+   +---------------------------------+  |
  |  |  MariaDB server_audit Plugin      |-->|  homelab_siem / Suricata /      |  |
  |  |  (CONNECT, QUERY_DDL, QUERY_DML)  |   |  Splunk Anomaly Detection       |  |
  |  +-----------------------------------+   +---------------------------------+  |
  +-------------------------------------------------------------------------------+
```

## Key Features
* **Multi-City Data Normalization:** Consolidates 1.09M+ records across Los Angeles, Chicago, New York City, Seattle, and Austin with composite deduplication (`UNIQUE KEY (city, source_incident_id)`).
* **Mobile-First Web Interface:** Responsive Flask search UI with parameterized SQL queries to prevent SQL injection.
* **Defense-in-Depth Auditing:** Combines MariaDB's `server_audit` plugin with an application-level `access_audit_log` tracking users, IPs, Mobile vs. Desktop devices, endpoints visited, and search filters executed.

## Sprint 3: Zero-Trust Remote Access & SIEM Anomaly Detection
- **Encrypted Mobile Tunnel:** Deployed Tailscale WireGuard mesh (`100.110.124.79`) for encrypted cellular access without exposing ports to the public WAN.
- **Real-Time SIEM Telemetry:** `log_audit()` in `app.py` dual-writes structured JSON events to `/var/log/crime-lake/audit.json` and streams UDP/5514 telemetry to the Raspberry Pi SIEM sensor (`192.168.50.10`).
- **Automated Detection Rules (`siem_detector.py`):**
  - `RBAC_PRIVILEGE_PROBE` (`HIGH`): Flags `403` unauthorized access attempts against `/audit`.
  - `BRUTE_FORCE_AUTH` (`CRITICAL`): Flags `>= 5` failed `401` logins within 60 seconds per source IP.
  - `DATA_SCRAPING_BURST` (`MEDIUM`): Flags `>= 10` search queries within 60 seconds per user/IP pair.

## Sprint 4: Automated SOAR Active Containment
- **Closed-Loop Incident Response:** Upgraded `siem_detector.py` on `dc1` (`192.168.50.10`) to trigger automated active response upon `BRUTE_FORCE_AUTH` (`CRITICAL`) detection.
- **Least-Privilege Execution:** Uses a dedicated `ed25519` SSH key (`id_ed25519_soar`) locked via `authorized_keys` forced-command restriction (`command="/usr/local/bin/soar-block-ip $SSH_ORIGINAL_COMMAND"`) and scoped passwordless `sudoers`.
- **Containment Guardrails:** `/usr/local/bin/soar-block-ip` validates strict IPv4 syntax, enforces an infrastructure allowlist (`127.0.0.1`, `10.0.0.226`, `100.110.124.79`, `192.168.50.10`), inserts a priority `#1` `UFW DENY` rule on `TCP/5050`, and logs actions to `/var/log/crime-lake/soar_actions.log`.
