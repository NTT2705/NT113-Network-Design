"""Read current HQ tables directly from the supplied UTF-8 context; no legacy port map."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
CONTEXT = ROOT / "context/NT113_Moc_03B_Context_v2.md"
DEVICES = ("HQ-C1", "HQ-C2", "HQ-DA1", "HQ-DA2", "HQ-DB1", "HQ-DB2", "HQ-AA1", "HQ-AB1")
L3 = DEVICES[:6]
ZONES = {"A": (10, 20, 60, 70, 80), "B": (30, 40, 50, 61, 81)}
LOOPBACKS = dict(zip(L3, (f"10.100.2.{i}" for i in range(1, 7))))
ACCESS = DEVICES[6:]


def section(text, start, end):
    return text.split(start, 1)[1].split(end, 1)[0]


def rows(text):
    return [[x.strip() for x in line.strip().strip("|").split("|")]
            for line in text.splitlines() if line.startswith("|")]


def zone(device):
    return "A" if device in ("HQ-DA1", "HQ-DA2", "HQ-AA1") else "B"


def interface(port):
    if not re.fullmatch(r"Fa0/(?:[1-9]|1[0-9]|2[0-4])", port):
        raise ValueError(f"Unsupported physical port: {port}")
    return port.replace("Fa", "FastEthernet", 1)


def load_model():
    text = CONTEXT.read_text(encoding="utf-8-sig")
    vlans = []
    for r in rows(section(text, "### HQ\n", "### Chi nhánh")):
        if r[0].isdigit():
            vlans.append(dict(id=int(r[0]), purpose=r[1], subnet=r[2], vip=r[3],
                              active=r[4].replace("D-", "HQ-D")))
    routed = []
    for r in rows(section(text, "### 16.1.", "### 16.2.")):
        if r[0].startswith("HQ-"):
            routed.append(dict(left=r[0], lp=r[1], right=r[2], rp=r[3],
                               subnet=r[4], lip=r[5], rip=r[6]))
    trunks = []
    for r in rows(section(text, "### 16.2.", "### 16.3.")):
        if r[0].startswith("HQ-"):
            trunks.append(dict(left=r[0], lp=r[1], right=r[2], rp=r[3],
                               vlans=[int(v) for v in r[4].split(",")]))
    endpoints = []
    for r in rows(section(text, "### 16.3.", "## 17.")):
        if r[0].startswith(("PC-", "SRV-")):
            device, port = r[1].split()
            interface(port)
            if device not in ACCESS or port in ("Fa0/1", "Fa0/2"):
                raise ValueError(f"Invalid endpoint attachment: {r[0]} -> {device} {port}")
            endpoints.append(dict(name=r[0], switch=device, port=port, remote_port="Fa0",
                                  vlan=int(r[2]), address=r[3], gateway=r[4]))
    if (len(vlans), len(routed), len(trunks), len(endpoints)) != (10, 9, 6, 7):
        raise ValueError("Unexpected source table sizes; review context headings/schema")
    return dict(vlans=vlans, routed=routed, trunks=trunks, endpoints=endpoints)


def links_for(model, device, kind):
    result = []
    for link in model[kind]:
        if device == link["left"]:
            result.append((link["lp"], link["right"], link["rp"], link.get("lip"), link))
        elif device == link["right"]:
            result.append((link["rp"], link["left"], link["lp"], link.get("rip"), link))
    return sorted(result, key=lambda item: int(item[0].split("/")[1]))
