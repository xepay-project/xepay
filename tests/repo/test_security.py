# Copyright (c) 2026 Aldianokto
# Distributed under the Apache License, see the accompanying
# file LICENSE or https://www.apache.org/licenses/LICENSE-2.0.

"""Static regression checks for security fixes, project rules and policy documents."""

import re
import unittest

from tests.repo.common import exists, read, rel, tomllib, walk

# Names of other coins must not appear in the project documents and packaging text.
FORBIDDEN_WORDS = re.compile(
    r"\b(bitcoin|ethereum|litecoin|monero|dogecoin|ripple|solana|cardano|btc|ltc|xmr|doge)\b", re.I)
POLICY_SCOPE_PREFIXES = ("docs/", "contrib/", "docker/", "packaging/", "fuzz/", "benches/", "tests/")
POLICY_SCOPE_FILES = {"README.md", "SECURITY.md", "AGENTS.md", "CONTRIBUTING.md", "CODE_OF_CONDUCT.md",
                      "Dockerfile", "docker-compose.yml", "NOTICE"}


class WalletRegressionTests(unittest.TestCase):
    def test_passphrase_field_is_never_serialized(self):
        source = read("src/wallet.rs")
        match = re.search(r"((?:\s*#\[[^\]]*\]\s*|\s*///[^\n]*\n)*)\s*pub cached_password: Option<String>", source)
        self.assertIsNotNone(match, "cached_password field not found")
        self.assertIn("#[serde(skip)]", match.group(0),
                      "cached_password must be #[serde(skip)]: it used to be written to wallet.dat")

    def test_wallet_uses_the_strict_key_derivation(self):
        source = read("src/wallet.rs")
        self.assertNotIn("encryption::derive_key(", source)
        self.assertIn("encryption::try_derive_key(", source)

    def test_key_derivation_parameters(self):
        source = read("crypto/src/encryption.rs")
        self.assertIn("600_000", source)
        self.assertIn("pub const MIN_SALT_LEN: usize = 16;", source)

    def test_regression_tests_exist(self):
        tests = read("src/tests/security_hardening_test.rs")
        for name in ("wallet_file_never_contains_the_passphrase",
                     "wallet_file_of_an_older_version_is_cleaned_on_save",
                     "key_derivation_rejects_a_broken_salt"):
            self.assertIn("fn %s" % name, tests)

    def test_wallet_rpc_commands_are_wired(self):
        rpc = read("src/rpc.rs")
        for command in ("walletpassphrase", "walletlock", "encryptwallet"):
            self.assertIn('"%s" =>' % command, rpc)
        self.assertIn("MAX_UNLOCK_SECS", rpc)
        cli = read("src/xepay.rs")
        self.assertIn('"walletlock"', cli)


class ManifestTests(unittest.TestCase):
    @unittest.skipIf(tomllib is None, "Python 3.11 or newer is needed (tomllib)")
    def test_nix_is_unix_only(self):
        data = tomllib.loads(read("Cargo.toml"))
        self.assertNotIn("nix", data.get("dependencies", {}))
        self.assertIn("nix", data["target"]["cfg(unix)"]["dependencies"])

    @unittest.skipIf(tomllib is None, "Python 3.11 or newer is needed (tomllib)")
    def test_toolchain_file(self):
        data = tomllib.loads(read("rust-toolchain.toml"))
        self.assertEqual(data["toolchain"]["channel"], "stable")

    @unittest.skipIf(tomllib is None, "Python 3.11 or newer is needed (tomllib)")
    def test_deny_policy_is_not_loosened(self):
        data = tomllib.loads(read("deny.toml"))
        self.assertEqual(data["advisories"]["yanked"], "deny")
        self.assertEqual(data["bans"]["wildcards"], "deny")
        self.assertEqual(data["sources"].get("unknown-registry"), "deny")
        self.assertEqual(data["sources"].get("unknown-git"), "deny")


class DatadirDocsTests(unittest.TestCase):
    def test_documents_describe_each_platform(self):
        for path in ("docs/GETTING_STARTED.md", "docs/BACKUP_AND_RECOVERY.md"):
            text = read(path)
            self.assertIn("~/.xepay", text, path)
            self.assertIn("Library/Application Support/Xepay", text, path)
            self.assertIn("%APPDATA%", text, path)

    def test_code_and_documents_agree_on_the_unix_names(self):
        spec = read("src/consensus/spec.rs")
        for name in (".xepay", ".xepay-testnet", ".xepay-regtest"):
            self.assertIn('"%s"' % name, spec)
            self.assertIn("~/%s" % name, read("docs/GETTING_STARTED.md"))


class PolicyDocumentTests(unittest.TestCase):
    def test_root_security_policy(self):
        text = read("SECURITY.md")
        for needle in ("Supported versions", "Reporting a vulnerability", "Do not open a public issue",
                       "docs/SECURITY.md", "walletlock"):
            self.assertIn(needle, text)
        self.assertRegex(text, r"[\w.+-]+@[\w-]+\.[\w.]+", "the policy needs a contact address")

    def test_technical_security_document_points_to_the_policy(self):
        self.assertIn("SECURITY.md", read("docs/SECURITY.md"))

    def test_agents_file_keeps_the_project_rules(self):
        text = read("AGENTS.md")
        for needle in ("Genesis and consensus are frozen", "Never weaken validation",
                       "No commits or pushes", "checked arithmetic", "`#[serde(skip)]`",
                       "Do not run `cargo"):
            self.assertIn(needle, text)

    def test_contributing_names_the_make_targets_that_exist(self):
        makefile = read("Makefile")
        text = read("CONTRIBUTING.md")
        for target in re.findall(r"`make ([a-z-]+)`", text):
            self.assertRegex(makefile, r"(?m)^%s:" % re.escape(target), "make %s does not exist" % target)

    def test_no_other_coin_names_in_project_documents(self):
        offenders = []
        for path in walk(suffixes={".md", ".yml", ".yaml", ".json", ".rb", ".spec", ".sh", ".service",
                                   ".example", ".toml", ".py", ".rs"},
                         names={"Dockerfile", "Dockerfile.alpine", "control.in"}):
            name = rel(path)
            if name == "tests/repo/test_security.py":
                continue  # this file holds the list of forbidden words
            if not (name in POLICY_SCOPE_FILES or name.startswith(POLICY_SCOPE_PREFIXES)):
                continue
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if FORBIDDEN_WORDS.search(line):
                    offenders.append("%s:%d" % (name, number))
        self.assertEqual(offenders, [], "other coin names in the documents")

    def test_release_note_says_there_is_no_consensus_change(self):
        from tests.repo.common import cargo_version
        text = read("docs/release-history/release-v%s.md" % cargo_version())
        self.assertIn("no consensus change", text.lower())


class SourceGuardTests(unittest.TestCase):
    """Static guards for bugs that were found by reading (nothing is compiled here)."""

    def test_backupwallet_never_truncates_or_overwrites(self):
        rpc = read("src/rpc.rs")
        body = rpc[rpc.index("fn m_backupwallet"):]
        body = body[: body.index("\nfn ")]
        self.assertIn("create_new(true)", body)
        self.assertNotIn("fs::copy", body, "fs::copy truncates the destination (it could be wallet.dat)")

    def test_p2p_loop_never_waits_for_one_peer(self):
        net = read("src/p2p/network.rs")
        # a peer that never reads must not freeze the single task that serves all peers
        body = net[net.index("async fn flush_write"):]
        body = body[: body.index("async fn drain_read_buffer")]
        self.assertNotIn("write_all", body)
        self.assertIn("try_write", body)
        self.assertIn("WRITE_STALL_TIMEOUT", body)
        self.assertNotIn("write_all", net, "a blocking write on one connection stalls all of them")
        # an idle connection costs this long in every pass of the loop (about 120 connections)
        m = re.search(r"const IDLE_READ_POLL: Duration = Duration::from_millis\((\d+)\)", net)
        self.assertIsNotNone(m)
        self.assertLessEqual(int(m.group(1)), 5)

    def test_rpc_panic_stops_the_node(self):
        # a panic in the RPC thread must not leave a half-dead node (P2P up, RPC gone)
        d = read("src/bin/xepayd.rs")
        i = d.index("spawn_blocking(move ||")
        block = d[i:i + 700]
        self.assertIn("catch_unwind", block)
        self.assertIn("process::exit(1)", block)

    def test_dependency_pairs_that_must_match(self):
        crypto = read("crypto/Cargo.toml")
        pbkdf2 = re.search(r'^pbkdf2 = \{ version = "([^"]+)"', crypto, re.M).group(1)
        sha2 = re.search(r'^sha2 = \{ version = "([^"]+)"', crypto, re.M).group(1)
        # pbkdf2 0.12 works with digest 0.10 (sha2 0.10); pbkdf2 0.13 needs digest 0.11 (sha2 0.11)
        self.assertEqual({"0.12": "0.10", "0.13": "0.11"}[pbkdf2], sha2)

    def test_bincode_is_not_the_compile_error_stub(self):
        # bincode 3.0 only contains compile_error!("https://xkcd.com/2347/")
        manifest = read("Cargo.toml")
        version = re.search(r'^bincode = "([^"]+)"', manifest, re.M).group(1)
        self.assertFalse(version.startswith("3"), version)
        lock = read("Cargo.lock")
        m = re.search(r'name = "bincode"\nversion = "([^"]+)"', lock)
        if m:
            self.assertFalse(m.group(1).startswith("3"), "Cargo.lock still has bincode " + m.group(1) +
                             ": run cargo update -p bincode --precise 1.3.3")


if __name__ == "__main__":
    unittest.main()
