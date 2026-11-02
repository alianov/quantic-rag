"""Run the real guard against fake native commands; never touch host rules."""
import configparser
import ipaddress
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
FAKE = r'''
import copy, json, os, pathlib, shlex, sys
name = pathlib.Path(sys.argv[0]).name
root = pathlib.Path(os.environ["FAKE_FIREWALL"])
state_path = root / "state.json"
state = json.loads(state_path.read_text())
args = sys.argv[1:]
text = sys.stdin.read() if name.endswith("-restore") else ""
with (root / "calls.jsonl").open("a") as stream:
    stream.write(json.dumps([name, args, text]) + "\n")
if name == os.environ.get("FAKE_FAIL"):
    sys.exit(1)
if name == "sysctl":
    print(os.environ.get("FAKE_IPV6", "net.ipv6.conf.all.disable_ipv6 = 0"))
    sys.exit(0)
family = "6" if name.startswith("ip6") else "4"
chains = state[family]
assert args[:2] == ["--wait", "10"]
if name.endswith("-restore"):
    assert args[2:] == ["--noflush"]
    updated = copy.deepcopy(chains)
    lines = text.splitlines()
    assert lines[0] == "*filter" and lines[-1] == "COMMIT"
    for line in lines[1:-1]:
        if line.startswith(":"):
            updated[line.split()[0][1:]] = []
            continue
        operation, chain, *rule = shlex.split(line)
        if operation == "-I":
            position = int(rule.pop(0))
            updated[chain].insert(position - 1, " ".join(rule))
        elif operation == "-A":
            updated[chain].append(" ".join(rule))
        elif operation == "-D":
            updated[chain].remove(" ".join(rule))
        else:
            raise AssertionError(line)
    state[family] = updated
else:
    operation, chain, *rule = args[2:]
    if operation == "-S":
        if chain not in chains:
            sys.exit(1)
        print("-N " + chain)
        for rule in chains[chain]:
            print("-A " + chain + " " + rule)
    elif operation == "-N":
        assert chain not in chains
        chains[chain] = []
    elif operation == "-C":
        if " ".join(rule) not in chains[chain]:
            sys.exit(1)
    else:
        raise AssertionError(args)
state_path.write_text(json.dumps(state))
'''


class MetadataFirewallTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="quantic-firewall-test-")
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        binary = self.root / "fake.py"
        binary.write_text("#!" + sys.executable + "\n" + FAKE)
        binary.chmod(0o755)
        for name in ("iptables", "iptables-restore", "ip6tables", "ip6tables-restore", "sysctl"):
            (self.root / name).symlink_to(binary)
        self.environment = {**os.environ, "PATH": str(self.root) + os.pathsep + os.environ["PATH"],
                            "FAKE_FIREWALL": str(self.root)}
        self.initial = {family: {"FORWARD": ["-j EXISTING"], "EXISTING": ["-j RETURN"],
                                 "OUTPUT": ["-j HOST-EXISTING"], "HOST-EXISTING": ["-j RETURN"]}
                        for family in ("4", "6")}
        self.save(self.initial)

    def save(self, state):
        (self.root / "state.json").write_text(json.dumps(state))

    def state(self):
        return json.loads((self.root / "state.json").read_text())

    def run_guard(self, **environment):
        return subprocess.run(["/bin/sh", str(ROOT / "infra/metadata-firewall.sh")],
                              env={**self.environment, **environment}, text=True, capture_output=True)

    def test_first_install_precreates_chain_and_only_model_bridge_can_reach_metadata(self):
        result = self.run_guard()
        self.assertEqual(result.returncode, 0, result.stderr)
        calls = [json.loads(line) for line in (self.root / "calls.jsonl").read_text().splitlines()]
        for family, address, command in (("4", "169.254.169.254/32", "iptables"),
                                         ("6", "fd20:ce::254/128", "ip6tables")):
            chains = self.state()[family]
            self.assertEqual(chains["FORWARD"], ["-j DOCKER-USER", *self.initial[family]["FORWARD"]])
            self.assertEqual(chains["EXISTING"], self.initial[family]["EXISTING"])
            self.assertEqual(chains["OUTPUT"], ["-j QUANTIC-METADATA-HOST", *self.initial[family]["OUTPUT"]])
            self.assertEqual(chains["HOST-EXISTING"], self.initial[family]["HOST-EXISTING"])
            self.assertEqual(chains["DOCKER-USER"], ["-j QUANTIC-METADATA"])
            self.assertEqual(chains["QUANTIC-METADATA"], [
                f"-i br-quantic-ai -d {address} -j RETURN",
                f"-d {address} -p udp --dport 53 -j RETURN",
                f"-d {address} -p tcp --dport 53 -j RETURN", f"-d {address} -j REJECT"])
            create = next(i for i, call in enumerate(calls) if call[:2] == [command, ["--wait", "10", "-N", "DOCKER-USER"]])
            restore = next(i for i, call in enumerate(calls) if call[0] == command + "-restore")
            self.assertLess(create, restore)
            for bridge in ("br-quantic-ai", "docker0", "br-web", "br-database"):
                for protocol, port in (("tcp", 80), ("tcp", 443), ("udp", 53), ("tcp", 53)):
                    matched = [rule for rule in chains["QUANTIC-METADATA"]
                               if ("-i " not in rule or f"-i {bridge} " in rule)
                               and ("-p " not in rule or f"-p {protocol} " in rule)
                               and ("--dport " not in rule or f"--dport {port} " in rule)
                               and ipaddress.ip_address(address.split("/")[0]) in ipaddress.ip_network(rule.split("-d ")[1].split()[0])]
                    self.assertTrue(matched)
                    self.assertEqual(matched[0].split("-j ")[1], "RETURN" if bridge == "br-quantic-ai" or port == 53 else "REJECT")

    def test_repeat_moves_jump_before_accept_without_duplicates_or_losing_other_rules(self):
        state = self.state()
        for chains in state.values():
            chains["FORWARD"] += ["-j DOCKER-USER", "-j DOCKER-USER"]
            chains["OUTPUT"] += ["-j QUANTIC-METADATA-HOST", "-j QUANTIC-METADATA-HOST"]
            chains["DOCKER-USER"] = ["-j ACCEPT", "-j QUANTIC-METADATA", "-s 192.0.2.0/24 -j DROP", "-j QUANTIC-METADATA"]
            chains["QUANTIC-METADATA"] = ["-j ACCEPT"]
            chains["QUANTIC-METADATA-HOST"] = ["-j ACCEPT"]
        self.save(state)
        self.assertEqual(self.run_guard().returncode, 0)
        installed = self.state()
        self.assertEqual(self.run_guard().returncode, 0)
        self.assertEqual(self.state(), installed)
        for family, chains in installed.items():
            self.assertEqual(chains["DOCKER-USER"], ["-j QUANTIC-METADATA", "-j ACCEPT", "-s 192.0.2.0/24 -j DROP"])
            self.assertEqual(chains["FORWARD"], ["-j DOCKER-USER", "-j EXISTING"])
            self.assertEqual(chains["OUTPUT"], ["-j QUANTIC-METADATA-HOST", "-j HOST-EXISTING"])
            self.assertEqual(chains["HOST-EXISTING"], state[family]["HOST-EXISTING"])

    def test_host_root_allowed_nonroot_http_denied_other_traffic_unchanged(self):
        result = self.run_guard()
        self.assertEqual(result.returncode, 0, result.stderr)
        for family, metadata, other in (("4", "169.254.169.254", "192.0.2.1"),
                                         ("6", "fd20:ce::254", "2001:db8::1")):
            rules = self.state()[family]["QUANTIC-METADATA-HOST"]
            for uid in (0, 991, 1000):
                for destination in (metadata, other):
                    for protocol in ("tcp", "udp", "icmp"):
                        for port in (80, 443, 53, 67, 123):
                            verdict = "RETURN"
                            for rule in rules:
                                terms = shlex.split(rule)
                                if "--uid-owner" in terms and uid != int(terms[terms.index("--uid-owner") + 1]):
                                    continue
                                if "-d" in terms and ipaddress.ip_address(destination) not in ipaddress.ip_network(terms[terms.index("-d") + 1]):
                                    continue
                                if "-p" in terms and protocol != terms[terms.index("-p") + 1]:
                                    continue
                                if "--dport" in terms and port != int(terms[terms.index("--dport") + 1]):
                                    continue
                                verdict = terms[terms.index("-j") + 1]
                                break
                            expected = "REJECT" if uid != 0 and destination == metadata and protocol == "tcp" and port in (80, 443) else "RETURN"
                            self.assertEqual(verdict, expected, (family, uid, destination, protocol, port))

    def test_disabled_ipv6_skips_guard_but_enabled_or_unknown_ipv6_failure_is_fatal(self):
        disabled = "net.ipv6.conf.all.disable_ipv6 = 1\nnet.ipv6.conf.default.disable_ipv6 = 1"
        self.assertEqual(self.run_guard(FAKE_IPV6=disabled, FAKE_FAIL="ip6tables").returncode, 0)
        self.assertNotIn("DOCKER-USER", self.state()["6"])
        self.assertNotEqual(self.run_guard(FAKE_FAIL="ip6tables-restore").returncode, 0)
        self.assertNotEqual(self.run_guard(FAKE_FAIL="sysctl").returncode, 0)

    def test_failed_restore_preserves_rules_and_service_is_required_before_docker(self):
        self.assertEqual(self.run_guard().returncode, 0)
        before = self.state()
        self.assertNotEqual(self.run_guard(FAKE_FAIL="iptables-restore").returncode, 0)
        self.assertEqual(self.state(), before)
        unit = configparser.ConfigParser(interpolation=None)
        unit.read(ROOT / "infra/quantic-metadata-firewall.service")
        self.assertEqual(unit["Unit"]["DefaultDependencies"], "no")
        self.assertEqual(set(unit["Unit"]["Before"].split()), {
            "network-pre.target", "systemd-networkd.service", "systemd-resolved.service", "docker.service"})
        self.assertEqual(set(unit["Unit"]["After"].split()), {"local-fs.target", "systemd-modules-load.service"})
        self.assertIn("network-pre.target", unit["Unit"]["Wants"].split())
        self.assertEqual(set(unit["Install"]["RequiredBy"].split()), {
            "systemd-networkd.service", "systemd-resolved.service", "docker.service"})
        self.assertIn("multi-user.target", unit["Install"]["WantedBy"].split())
        self.assertEqual(unit["Service"]["ExecStart"], "/usr/local/sbin/quantic-metadata-firewall")
        self.assertEqual(unit["Service"]["Type"], "oneshot")
        self.assertEqual(unit["Service"]["RemainAfterExit"], "yes")


if __name__ == "__main__":
    unittest.main()
