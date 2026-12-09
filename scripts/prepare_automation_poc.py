"""Offline only: derive a one-router PoC from existing 3C files. No GUI or .pkt writes."""
from pathlib import Path
import argparse
import hashlib
import ipaddress
import json
import re

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "automation/poc"
SOURCE = ROOT / "configs/branches/3c/proposed/BR1-E.txt"
PLAN = ROOT / "planning/3cd_plan.json"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build():
    source = SOURCE.read_text(encoding="utf-8")
    phases = {}
    for name in ("C1", "C2"):
        match = re.search(r"! === " + name + r" .*?\n(.*?)\nend\s*\n", source, re.S)
        if not match:
            raise ValueError("Missing phase " + name)
        lines = [s for s in match[1].splitlines() if s.strip() and not s.startswith("!")]
        if lines[0] != "configure terminal":
            raise ValueError("Unexpected phase mode")
        phases[name] = lines + ["end"]
    if "hostname BR1-E" not in phases["C1"]:
        raise ValueError("Unexpected target hostname")
    branch = next(b for b in json.loads(PLAN.read_text(encoding="utf-8"))["branches"] if b["id"] == 1)
    endpoint = next(e for e in branch["endpoints"] if e["name"] == "BR1-PC10")
    addr = ipaddress.ip_interface(endpoint["address"])
    if ipaddress.ip_address(endpoint["gateway"]) not in addr.network:
        raise ValueError("PC gateway outside subnet")
    manifest = {
        "status": "OFFLINE_ONLY_NOT_GUI_TESTED", "device": "BR1-E", "model": "2911",
        "test_file": "NT113_AUTOMATION_POC.pkt",
        "test_path": str(ROOT / "automation/test/NT113_AUTOMATION_POC.pkt"),
        "source": str(SOURCE.relative_to(ROOT)), "source_sha256": sha(SOURCE),
        "plan_sha256": sha(PLAN), "phases": phases,
        "router_checks": ["show running-config", "show ip interface brief", "show ip protocols",
                          "show ip ospf", "show ip ospf neighbor", "ping " + branch["edge_loopback"]],
        "pc": {"device": endpoint["name"], "ip": str(addr.ip), "mask": str(addr.netmask),
               "gateway": endpoint["gateway"], "dns": "", "port": "FastEthernet0"},
        "pc_checks": ["ipconfig", "ping " + str(addr.ip)],
        "full_branch_checks_source": "configs/branches/3c/checks/BR1-E-SHOW.txt",
        "pc_stage_gate": "Only after BR1-E PoC is reviewed as successful; no batch mode.",
    }
    files = {"manifest.json": json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"}
    for name, lines in phases.items():
        files[f"BR1-E-{name}-CLI.txt"] = "\n".join(lines) + "\n"
        # Running-config style candidate; retain every configuration command in order.
        body = ["!" if s.strip() == "exit" else s for s in lines if s not in ("configure terminal", "end")]
        files[f"BR1-E-{name}-MERGE-CANDIDATE.txt"] = (
            "! UNTESTED MERGE CANDIDATE - isolated BR1-E only\n" + "\n".join(body) + "\nend\n")
    files["BR1-E-POC-SHOW.txt"] = "\n".join(manifest["router_checks"]) + "\n"
    files["BR1-PC10-POC-SHOW.txt"] = "\n".join(manifest["pc_checks"]) + "\n"
    files["BR1-PC10-IP.txt"] = "\n".join(f"{k}: {v}" for k, v in manifest["pc"].items()) + "\n"
    return files


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write", action="store_true", help="Write only automation/poc text artifacts")
    p.add_argument("--check", action="store_true", help="Compare existing generated text with sources")
    a = p.parse_args()
    if a.write and a.check:
        p.error("Use --write OR --check")
    files = build()
    for name, text in files.items():
        path = OUT / name
        if a.write:
            OUT.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        if a.check and (not path.exists() or path.read_text(encoding="utf-8") != text):
            raise SystemExit("FAIL: stale/missing artifact " + name)
    print(f"PASS: {len(files)} one-device artifacts {'written' if a.write else 'checked' if a.check else 'planned (dry run)'}; no GUI/.pkt operations")


if __name__ == "__main__":
    main()
