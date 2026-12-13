# Homelab Security & Post-Quantum Hardening Plan

## Scope & Threat Model Clarification (`P = NP` vs. Quantum `BQP`)

- **If `P = NP` is solved with a practical polynomial-time algorithm:** No computational cryptography—classical *or* post-quantum (ML-KEM, ML-DSA, SLH-DSA, AES, SHA-256, Argon2, WireGuard)—remains secure. In that scenario, the only effective defenses are:
  1. **Disconnecting from the public internet** (remove WAN port forwards `8443/tcp`, `3478/udp`, `41641/udp`, disable `ddclient`, operate LAN-only with physical access controls).
  2. **Information-theoretic encryption** (e.g., true One-Time Pad with physically pre-shared key material for any offsite backups/transfers).
- **If the threat is a Cryptographically Relevant Quantum Computer (`BQP`, Shor's & Grover's algorithms, assuming `P ≠ NP`):**
  - **Shor's algorithm** breaks RSA, ECDSA, Ed25519, and ECDH/X25519 (currently protecting TLS, SSH, WireGuard/Headscale, RustDesk, and OIDC JWTs).
  - **Grover's algorithm** reduces symmetric/hash strength by roughly half in bit-security, requiring **256-bit symmetric keys** and **≥256-bit hashes** (384-bit preferred).

This plan prioritizes:
1. **Immediate classical vulnerabilities** discovered during the audit (privilege escalation, plaintext credentials, overly broad secret access).
2. **Harvest Now, Decrypt Later (HNDL) mitigations** using hybrid Post-Quantum key exchange (TLS 1.3 + SSH + VPN).
3. **Post-quantum authentication, symmetric hygiene, and PKI migration**.

---

## Phase 1: Immediate Classical Criticals (Fix Before Exposure)

### 1.1 Fix World-Writable Permissions on Host-Executed Code
- **Finding:** `services/dashboard/host-api/` and `services/dashboard/api/` have `drwxrwxrwx` (`0777`) permissions. `services/host/systemd/system/homelab-host-api.service` runs `tsx server.ts` directly from `services/dashboard/host-api/` as `${PUID}`, and `${PUID}` is in the root-equivalent `docker` group (`ansible/roles/docker/tasks/main.yml`) with passwordless `sudo` for `pacman-sync.service`.
- **Actions:**
  - [ ] Lock down directory and file permissions on the host:
    ```bash
    chmod -R go-w /home/aneedham/homelab/services/dashboard/host-api /home/aneedham/homelab/services/dashboard/api
    find /home/aneedham/homelab/services/dashboard/host-api /home/aneedham/homelab/services/dashboard/api -type d -exec chmod 750 {} +
    ```
  - [ ] Verify `umask` / Git fileMode so `setup.py` and `ansible` preserve `0750`/`0640` permissions.

### 1.2 Secure `host-api` Transport, Bind Address, and Docs
- **Finding:** `services/dashboard/host-api/server.ts` binds `0.0.0.0:5001` over **plain HTTP**. `host_api_token` and plaintext user passwords (`/smb/set-password`) traverse HTTP cleartext. `/docs` and `/docs.json` are in `PUBLIC_PATHS` without auth.
- **Actions:**
  - [ ] Bind `host-api` specifically to the Docker bridge gateway IP (or `127.0.0.1` + TLS proxy) rather than `0.0.0.0`.
  - [ ] Serve `host-api` over HTTPS (or mTLS) using a dedicated internal cert signed by `homelab-ca.crt` and update `HOST_API_URL` in `setup/utils.py`, `services/dashboard/compose.yaml`, and `services/authentik/compose.yaml`.
  - [ ] Remove `/docs` and `/docs.json` from `PUBLIC_PATHS` in `services/dashboard/host-api/server.ts` (or disable Swagger UI in production).

### 1.3 Scope Secret Mounts & POSIX ACLs (Least Privilege)
- **Finding:**
  - `setup/utils.py` (`ensure_secrets_container_access`) grants UIDs `1000` and `2000` read ACLs across **every** file in `volumes/secrets/`.
  - `services/dashboard/compose.yaml` mounts the entire `./volumes/secrets` directory (`/app/secrets:ro`).
  - `services/traefik/compose.yaml` mounts the entire `./volumes/secrets` directory (`/secrets:ro`).
- **Actions:**
  - [ ] Replace the blanket directory bind mount in `services/dashboard/compose.yaml` with explicit Docker Compose `secrets:` entries for only the secrets `dashboard` actually needs (`homelab_password`, `homelab_api_session_secret`, `dashboard_oidc_secret`, `host_api_token`).
  - [ ] Replace the blanket directory bind mount in `services/traefik/compose.yaml` with explicit `secrets:` entries (`cf_dns_api_token` for `traefik`; `stalwart_admin_password` for `traefik-certs-dumper`).
  - [ ] Update `ensure_secrets_container_access()` in `setup/utils.py` to apply per-UID ACLs only to the specific secret files each UID (`1000` Authentik, `2000` Stalwart) needs rather than all files in `volumes/secrets/`.

### 1.4 Reduce `docker.sock` Root-Equivalent Exposure & Firewall Egress
- **Finding:**
  - `authentik-worker` runs as `user: root` with `/var/run/docker.sock` (`services/authentik/compose.yaml`).
  - `dockhand` mounts `/var/run/docker.sock` rw (`services/dockhand/compose.yaml`).
  - `traefik` mounts `/var/run/docker.sock:ro` (`services/traefik/compose.yaml`).
  - `ansible/roles/firewalld/templates/policy-docker-to-any.xml.j2` allows `ACCEPT` from `docker` zone to both `local` and `vpn`.
- **Actions:**
  - [ ] Deploy a read-only/filtered Docker socket proxy (e.g., `tecnativa/docker-socket-proxy` with `CONTAINERS=1`, `NETWORKS=1`, `EVENTS=1`, all write flags `0`) for `traefik` so Traefik never touches the raw socket.
  - [ ] Evaluate replacing `dockhand` socket access with a scoped socket proxy (or disabling Dockhand when not actively managing containers).
  - [ ] Audit `authentik-worker` scripts (`services/authentik/`) to verify if `user: root` + `docker.sock` can be removed or replaced by `host-api` / non-root execution.
  - [ ] Tighten `ansible/roles/firewalld/templates/policy-docker-to-any.xml.j2` to only allow explicit destination ports/hosts needed by containers (e.g., `host-api` on `${HOST_API_PORT}`), rather than blanket `ACCEPT` to `local` and `vpn`.

### 1.5 Eliminate Plaintext Internal Traffic & `-k` TLS Bypasses
- **Finding:**
  - `services/stalwart/setup.py` configures `ldap://authentik-ldap:3389` (plaintext LDAP).
  - `services/authentik/compose.yaml` sets `AUTHENTIK_INSECURE: "true"` on `authentik-ldap`.
  - `services/nextcloud/compose.yaml` sets `--o:ssl.ssl_verification=false` on Collabora.
  - `setup/utils.py` (`container_curl`, `network_curl`) passes `-k` (insecure TLS).
- **Actions:**
  - [ ] Configure `authentik-ldap` with a TLS certificate from `homelab-ca.crt` and switch `services/stalwart/setup.py` to `ldaps://authentik-ldap:6636` with CA trust mounted.
  - [ ] Remove `AUTHENTIK_INSECURE: "true"` once `authentik-ldap` trusts `homelab-ca.crt` (`SSL_CERT_FILE` / CA bundle) against `https://authentik-server` or Traefik.
  - [ ] Pass `--cacert` in `setup/utils.py` (`container_curl` / `network_curl`) instead of `-k` where HTTPS endpoints are queried.
  - [ ] Enable TLS verification in Collabora (`services/nextcloud/compose.yaml`) by mounting `homelab-ca.crt` rather than disabling `ssl_verification`.

### 1.6 Pin Container Images
- **Finding:** Floating `:latest` / `:v3` tags are used across `traefik`, `vaultwarden`, `stalwart`, `pihole`, `unbound`, `dockhand`, `gatus`, `gotify`, `rustdesk-server`, `samba`, `ollama`, `ddclient`, `collabora`, and `traefik-certs-dumper`.
- **Actions:**
  - [ ] Pin explicit release tags and SHA256 image digests in every `services/*/compose.yaml` (and automate updates via Renovate/manual review).

---

## Phase 2: Defeat "Harvest Now, Decrypt Later" (Hybrid Post-Quantum Transport)

### 2.1 Enforce Hybrid PQ TLS 1.3 in Traefik
- **Files:** `services/traefik/dynamic_conf.yml`, `services/traefik/compose.yaml`
- **Actions:**
  - [ ] Pin `traefik` to a Go 1.24+ v3 image (e.g., `traefik:v3.3+` or current pinned v3.x digest) where `X25519MLKEM768` is natively supported in `crypto/tls`.
  - [ ] Add a `tls.options.default` block in `services/traefik/dynamic_conf.yml`:
    ```yaml
    tls:
      options:
        default:
          minVersion: VersionTLS13
          curvePreferences:
            - X25519MLKEM768
            - CurveP384
            - X25519
    ```
  - [ ] Verify with `openssl s_client` or a PQ-capable client against `https://<service>.<hostname>` and `https://<headscale>:8443` that `X25519MLKEM768` is negotiated.

### 2.2 Enforce Hybrid PQ Key Exchange in OpenSSH
- **Files:** `ansible/roles/ssh/tasks/main.yml`, `docs/2-host-config.md`
- **Actions:**
  - [ ] Check supported KEX algorithms on the target Arch Linux host (`ssh -Q kex`).
  - [ ] Update `/etc/ssh/sshd_config.d/10-homelab.conf` in `ansible/roles/ssh/tasks/main.yml` to enforce hybrid PQ key exchange and 256-bit symmetric ciphers:
    ```sshconfig
    KexAlgorithms mlkem768x25519-sha256,sntrup761x25519-sha512@openssh.com
    Ciphers aes256-gcm@openssh.com,chacha20-poly1305@openssh.com
    MACs hmac-sha2-512-etm@openssh.com,hmac-sha2-256-etm@openssh.com
    ```
    *(Note: if any older client still runs OpenSSH 9.6 like the local dev box, `sntrup761x25519-sha512@openssh.com` provides hybrid PQ KEX compatibility across both 9.6 and 9.9+/10.0; upgrade clients to OpenSSH ≥9.9/10.0 for NIST-standardized `mlkem768x25519-sha256`.)*
  - [ ] Disable unused SSH host key types (`ssh_host_rsa_key`, `ssh_host_ecdsa_key`) if all clients support `ed25519`.

### 2.3 Protect the WAN VPN Tunnel (`headscale` / `headscale-router`)
- **Files:** `services/headscale/compose.yaml`, `services/headscale/config.yaml.template`, `ansible/roles/firewalld/templates/service-headscale-public.xml.j2`
- **Finding:** `41641/udp` carries WireGuard encrypted with classical Curve25519 ECDH (vulnerable to HNDL). Control plane `8443/tcp` goes through Traefik (can be protected by `X25519MLKEM768` TLS 1.3 once Phase 2.1 is applied). `derp.server.verify_clients` is `false`.
- **Actions:**
  - [ ] **Option A (Strongest PQ VPN):** Deploy a WireGuard + **Rosenpass** (`rosenpass` exchanges ML-KEM-768 + Classic McEliece keys and rotates WireGuard `preshared-key` every ~2 minutes) gateway for untrusted WAN access, or tunnel WireGuard inside a TLS 1.3 `X25519MLKEM768` carrier.
  - [ ] **Option B (Reduce DERP exposure):** Set `derp.server.verify_clients: true` in `services/headscale/config.yaml.template` (test Wi-Fi/cellular handover) so random internet clients cannot abuse your embedded DERP relay.
  - [ ] Keep `3478/udp` and `41641/udp` restricted or monitor for Headscale/Tailscale upstream PQ WireGuard support.

### 2.4 DNS Upstream Encryption
- **Files:** `services/unbound/unbound.conf`, `dns/resolv.conf`, `dns/resolved.conf`
- **Actions:**
  - [ ] Ensure host fallback DNS in `dns/resolv.conf` / `dns/resolved.conf` does not silently leak queries over unencrypted UDP `8.8.8.8`/`1.1.1.1` (enable `DNSOverTLS=yes` in `resolved.conf` if fallback is kept, or rely strictly on local Pi-hole → Unbound).

---

## Phase 3: Post-Quantum Authentication, Symmetric Keys & Service Hardening

### 3.1 Enforce MFA & Shorten Session Lifetimes in Authentik
- **Files:** `services/authentik/blueprints/homelab.yaml`
- **Actions:**
  - [ ] Add an Authentik Authenticator Validation Stage (requiring **WebAuthn/FIDO2** hardware key or TOTP) to `default-authentication-flow`.
  - [ ] Reduce `session_duration` / `remember_me_offset` on `default-authentication-login` and `access_token_validity` / `refresh_token_validity` across OAuth2/Proxy providers from `days=30` to `hours=12` / `days=1` (or `days=7` max for mobile apps).
  - [ ] Keep `mfa_support: false` on LDAP only if Stalwart/Samba clients cannot pass TOTP tokens—otherwise create dedicated app passwords/service accounts and disable interactive password-only login for humans where possible.

### 3.2 Upgrade Passwords & 256-bit Symmetric Key Margins (Grover)
- **Files:** `setup/restic_backup.py`, `setup.py`, `services/authentik/blueprints/homelab.yaml`, `setup/utils.py`
- **Actions:**
  - [ ] Increase `min_length` for `restic_password` in `setup/restic_backup.py` from `12` to `24+` (or auto-generate a 32-byte / 256-bit random key stored offline in a printed/hardware backup) so Restic's AES-256-CTR + Poly1305-AES maintains full 128-bit PQ security.
  - [ ] Increase `length_min` in `services/authentik/blueprints/homelab.yaml` (`password-policy-12-char`) and `setup.py` (`homelab_password`) to `16–20+` characters.
  - [ ] Confirm all `gen_secret(..., 32)` and `gen_secret(..., 50)` keys in `setup/` remain ≥32 bytes (256-bit). Rotate any user-chosen secrets (`restic_password`, `homelab_password`).

### 3.3 Eliminate Weak Samba NTLM (MD4)
- **Files:** `services/samba/compose.yaml`, `services/samba/entrypoint.sh`, `services/authentik/blueprints/homelab.yaml`, `services/dashboard/host-api/server.ts`
- **Actions:**
  - [ ] Enforce SMB3-only with mandatory encryption and disable NTLMv1/LanMan in `services/samba/compose.yaml` (`SAMBA_CONF_SERVER_MIN_PROTOCOL: SMB3`, `SAMBA_CONF_SERVER_SMB_ENCRYPT: required`, `SAMBA_CONF_NTLM_AUTH: ntlmv2-only`).
  - [ ] Long-term: if all clients can use Nextcloud (WebDAV/HTTPS) or SFTP over PQ-hardened SSH, retire Samba and remove the `/smb/set-password` password-sync flow entirely.

### 3.4 Gate Unauthenticated Web Services
- **Files:** `services/gotify/compose.yaml`, `services/gatus/compose.yaml`, `services/alerts/gateway.py`
- **Actions:**
  - [ ] Keep `gotify`, `gatus`, and `rustdesk` strictly on the internal `websecure` entrypoint (never `websecure-public`).
  - [ ] Add `authentik-auth@file` middleware to `gatus` if status endpoints expose internal topology you do not want visible to untrusted LAN guests.
  - [ ] Add a shared-secret header / HMAC check between `gatus`, `stalwart`, and `alerts/gateway.py` so arbitrary containers cannot spoof alert webhooks.

---

## Phase 4: Post-Quantum PKI Migration (ML-DSA / Short-Lived Certs)

- **Current Limitation:** Your local dev environment runs `OpenSSL 3.0.13`, and many browsers/mail clients (Thunderbird, mobile OSes) are still rolling out trust-store support for pure **ML-DSA** X.509 certificates.
- **Actions:**
  - [ ] **Step 1 (Immediate):** Modify `ensure_certificates()` in `setup.py` to upgrade `traefik-default.crt` from RSA-2048 to RSA-4096 (or ECDSA P-384) and shorten certificate validity from `3650` days (10 years) to `90–365` days with automated rotation.
  - [ ] **Step 2 (Short-Term for Stalwart):** Ensure `stalwart` (`volumes/certificates/stalwart-tls`) reloads short-lived certs and restricts IMAPS (`993`) / SMTPS (`465`) to TLS 1.3 (`--tls` cipher/protocol hardening in Stalwart config).
  - [ ] **Step 3 (When OpenSSL ≥3.5 & client trust stores support ML-DSA):**
    - Regenerate `homelab-ca.crt` and leaf certs (`*.homelab.home.arpa`, Stalwart) using **ML-DSA-65** (or ML-DSA-87) via OpenSSL 3.5+ in `setup.py`.
    - Switch Authentik OIDC JWT signing (`signing_key`) to ML-DSA once Authentik supports PQ JWS algorithms (`ML-DSA` / JOSE PQ specs).
    - Re-distribute the new `homelab-ca.crt` to LAN/VPN devices and re-run `setup.py` to update container CA bundles (`nextcloud`, `immich`, `vaultwarden`, `headscale`, `dockhand`, `dashboard`, `alerts`).

---

## Verification Checklist

- [ ] **Permissions:** `stat -c "%a %U:%G %n" services/dashboard/host-api services/dashboard/api` shows `750` (no world-write).
- [ ] **Secrets isolation:** `docker inspect dashboard` and `docker inspect traefik` show only scoped secret mounts, not `./volumes/secrets`.
- [ ] **Traefik PQ TLS:** `openssl s_client -connect <host>:443 -tls1_3` (or Go/curl PQ client) confirms TLS 1.3 + `X25519MLKEM768`.
- [ ] **SSH PQ KEX:** `ssh -vvv -p 2222 <user>@<host>` shows `kex: algorithm: mlkem768x25519-sha256` (or `sntrup761x25519-sha512@openssh.com`) and AES-256-GCM / ChaCha20-Poly1305.
- [ ] **Firewall & ports:** `sudo firewall-cmd --list-all-zones` and `ss -tulpn` confirm `host-api` (`5001`) is not exposed beyond the Docker bridge and no unintended ports are reachable from WAN.
- [ ] **LDAP/Internal TLS:** Stalwart authenticates against `ldaps://authentik-ldap:6636` without `AUTHENTIK_INSECURE` or `-k`.
- [ ] **Backups:** `restic check` succeeds using the rotated high-entropy `restic_password`.
