# ITIL Service Operations & Incident Response Runbook
**Service:** National Crime Data Lake, SIEM Collector & SOAR Containment Pipeline  
**Primary Hosts:** Debian Trixie (`10.0.0.226` / Tailscale `100.110.124.79`), Raspberry Pi SIEM (`dc1` / `192.168.50.10`), Windows Server 2022 (`WIN2K22-SRV` / `10.10.10.75`)

---

## 1. Service Lifecycle & Health Checks

### Start & Stop Homelab Stack (Debian Host)
- **Start Lab & VMs:** `lab-up`
- **Graceful Shutdown:** `lab-down`
- **Start Flask Portal (`TCP/5050`):**
  ```bash
  cd /home/yovanny/projects/crime-lake && nohup python3 app.py > flask.log 2>&1 &
  ```
- **Verify Flask & Tailscale Listeners:**
  ```bash
  ss -tlnp | grep 5050
  tailscale status
  ```

### Verify SIEM & SOAR Collector (`dc1` — `192.168.50.10`)
- **Check Daemon Status:**
  ```bash
  sudo systemctl status crime-lake-siem.service --no-pager
  ```
- **Restart SIEM Engine:**
  ```bash
  sudo systemctl restart crime-lake-siem.service
  ```
- **Inspect Live Alerts:**
  ```bash
  python3 -c 'import json; [print(json.dumps(json.loads(l), indent=2)) for l in open("/opt/crime-lake-siem/alerts.log")]' | tail -n 20
  ```

### Verify Windows AD Event Forwarder (`WIN2K22-SRV` — `10.10.10.75`)
- **Check Scheduled Task (`PowerShell Admin`):**
  ```powershell
  Get-ScheduledTask -TaskName "CrimeLake-AD-SIEM-Forwarder" | Select-Object TaskName, State
  ```

---

## 2. Incident Response & Containment Procedures

### Automated SOAR Containment (`soar-block-ip`)
- **Trigger Conditions:**
  - `BRUTE_FORCE_AUTH` (`>= 5` HTTP `401` events on `/login` in 60s) -> `UFW` deny on `TCP/5050`.
  - `AD_BRUTE_FORCE` (`>= 5` Windows Event `4625` failures in 60s) -> `iptables` `DROP` in `LIBVIRT_FWI`.
- **Default TTL:** `900` seconds (15 minutes), after which the block auto-expires.
- **Audit Trail:** `/var/log/crime-lake/soar_actions.log`

### Manual Override: Inspect or Lift Active Containment Early
- **Check Active UFW Rules (Web Tier):**
  ```bash
  sudo ufw status numbered
  ```
- **Manually Remove a UFW Block:**
  ```bash
  sudo ufw delete deny from <TARGET_IP> to any port 5050 proto tcp
  ```
- **Check Active `LIBVIRT_FWI` Quarantine Rules (VM Tier):**
  ```bash
  sudo iptables -L LIBVIRT_FWI -n -v --line-numbers
  ```
- **Manually Release a Quarantined VM:**
  ```bash
  sudo iptables -D LIBVIRT_FWI -s <TARGET_IP> -j DROP
  ```

---

## 3. Troubleshooting Guide

| Symptom | Diagnostic Command | Resolution |
| :--- | :--- | :--- |
| **Mobile client cannot reach `:5050` over 5G** | `tailscale status` & `ss -tlnp \| grep 5050` | Ensure Tailscale is active on both nodes and Flask is bound to `0.0.0.0:5050`. |
| **Alerts fire on `dc1` but UFW/iptables rule is not added** | `tail -n 5 /opt/crime-lake-siem/alerts.log` | Check `soar_action` field. Verify `192.168.50.10` is allowed to `TCP/22` on Debian and `~/.ssh/authorized_keys` contains the forced-command `id_ed25519_soar` key. |
| **Windows `4625` events missing on `dc1`** | `auditpol /get /subcategory:"Logon"` (on `win2k22`) | Enable failure auditing via `auditpol /set /subcategory:"Logon" /failure:enable` and verify `CrimeLake-AD-SIEM-Forwarder` is `Running`. |
