# XEPAY CHAIN Release History - v0.2.0

A version bump to 0.2.0 on the maintainer's request. It contains everything that is described in `release-v0.1.1.md` (wallet passphrase fix, unlock timeout and `walletlock`, per-system data directories, Windows and macOS build support, removed panics, Docker, systemd, packaging, fuzz and benchmark crates, `tests/repo/` and the project files). Read that file for the details; nothing in it was reverted.

**There is no consensus change.** The genesis blocks, the rule schedule, the pinned constants and the P2P protocol version (2) are the same as in 0.1.0 and 0.1.1. Nodes of 0.1.0, 0.1.1 and 0.2.0 stay on the same chain. Existing blocks and chain state are compatible.

### 🔢 What changed in this version
- The software version is `0.2.0` in the `Cargo.toml` of the three crates, `Cargo.lock`, `VERSION` in `src/consensus/spec.rs`, the P2P user agent, `docs/SPECIFICATION.md`, `AGENTS.md` and every packaging manifest (`.deb` example, `.rpm`, Homebrew, Scoop, winget).
- No source logic was changed for this release.

### ⚠️ Upgrade notes
- Replace the binaries and restart. No reindex and no new data directory are needed.
- The P2P user agent string is now `/xepay:0.2.0/`; peers do not depend on it.
- If you used wallet encryption in 0.1.0, the warning in `release-v0.1.1.md` and `docs/BACKUP_AND_RECOVERY.md` (section 6) still applies: treat that wallet file and its backups as exposed and move the funds to a new wallet with a new passphrase.
- `getinfo` reports `"version": "0.2.0"`.
- Packaging manifests contain placeholders for the SHA-256 values. After the `v0.2.0` release archives exist, run `packaging/update-checksums.sh 0.2.0`.
