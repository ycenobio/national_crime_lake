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

## Sprint 5: Active Directory Telemetry, KVM Bridge Quarantine & 15-Minute TTL Auto-Recovery
- **Windows AD Security Event Forwarding:** Deployed native PowerShell JSON forwarder (`C:\SIEM\Forward-ADEvents.ps1`) via a `SYSTEM`-level scheduled task (`CrimeLake-AD-SIEM-Forwarder`) on `WIN2K22-SRV` (`10.10.10.75`), streaming Security Event IDs `4625` (Failed Logon), `4720` (Account Created), and `4728` (Added to Security-Enabled Global Group) over `UDP/5514` to `dc1` (`192.168.50.10`).
- **AD Correlation Rules (`siem_detector.py`):**
  - `AD_BRUTE_FORCE` (`CRITICAL`): Flags `>= 5` Windows Event `4625` logon failures within 60 seconds per source IP and triggers automated containment.
  - `AD_PRIV_ESCALATION` (`CRITICAL`): Flags any Event `4728` addition to `Domain Admins`.
- **Subnet-Aware Containment & Self-Healing TTL (`soar-block-ip`):**
  - **Internal KVM Bridge (`10.10.10.0/24`):** Inserts a priority `#1` `DROP` rule in `LIBVIRT_FWI` (`iptables -I LIBVIRT_FWI 1 -s <IP> -j DROP`) to quarantine compromised VMs from traversing the bridge.
  - **External / Web Tier:** Inserts a priority `#1` `UFW DENY` rule on `TCP/5050`.
  - **Automated 15-Minute (`900s`) TTL Auto-Unblock:** Spawns a detached background recovery timer that automatically deletes the firewall block upon expiration and logs `UNBLOCKED_IP_TTL` / `UNQUARANTINED_VM_TTL` to `/var/log/crime-lake/soar_actions.log`.
