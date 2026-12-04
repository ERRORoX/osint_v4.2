"""Full-featured Nmap adapter for authorized network inventory and diagnostics."""
from __future__ import annotations

import ipaddress
import os
import re
import shutil
import shlex
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from tools.base import ToolBase

_HOST_RE = re.compile(r"^(?=.{1,253}$)(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)(?:\.(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?))*\.?$")
_PORTS_RE = re.compile(r"^(?:[TtUu]:)?(?:\d{1,5}(?:-\d{1,5})?)(?:,(?:[TtUu]:)?\d{1,5}(?:-\d{1,5})?)*$")
_TARGET_RE = re.compile(r"^[A-Za-z0-9_./:%,-]+$")

def _validate_target(raw: str) -> str:
    value = str(raw or "").strip()
    if not value or len(value) > 1024 or not _TARGET_RE.fullmatch(value):
        raise ValueError("Укажите IP, IPv6, домен, CIDR, диапазон или список целей в синтаксисе Nmap.")
    # Validate a single hostname/IP; retain Nmap-native CIDR/range/list syntax.
    if any(ch in value for ch in ",/") or "-" in value:
        return value
    try:
        ipaddress.ip_address(value)
        return value
    except ValueError:
        host = value.rstrip(".")
        if not _HOST_RE.fullmatch(host):
            raise ValueError("Некорректный IP-адрес или доменное имя.")
        return host

def _validate_ports(raw: str) -> str:
    value = str(raw or "").strip()
    if value.lower() in ("fast", "top100", "top1000", "all", ""):
        return value.lower() or "top1000"
    if not _PORTS_RE.fullmatch(value):
        raise ValueError("Порты задаются числами, диапазонами и префиксами T:/U:, например 22,80,443,8000-8100.")
    for part in value.split(","):
        numbers = part.split(":")[-1].split("-")
        if any(int(n) > 65535 for n in numbers) or (len(numbers) == 2 and int(numbers[0]) > int(numbers[1])):
            raise ValueError("Диапазон портов должен находиться в пределах 1–65535.")
        if any(int(n) < 1 for n in numbers):
            raise ValueError("Номер порта должен быть от 1 до 65535.")
    return value

def _parse_xml(path: str) -> dict[str, Any]:
    try:
        root = ET.parse(path).getroot()
    except (ET.ParseError, OSError):
        raise RuntimeError("Nmap не создал корректный XML-отчёт.")
    hosts = []
    for host in root.findall("host"):
        status = host.find("status")
        ports = []
        counts = {"open": 0, "closed": 0, "filtered": 0, "open|filtered": 0, "unfiltered": 0}
        for item in host.findall("./ports/port"):
            st, svc = item.find("state"), item.find("service")
            state = st.get("state", "unknown") if st is not None else "unknown"
            counts[state] = counts.get(state, 0) + 1
            ports.append({
                "protocol": item.get("protocol", ""),
                "port": int(item.get("portid", "0")),
                "state": state,
                "reason": st.get("reason", "") if st is not None else "",
                "service": svc.get("name", "") if svc is not None else "",
                "product": svc.get("product", "") if svc is not None else "",
                "version": svc.get("version", "") if svc is not None else "",
                "extra": svc.get("extrainfo", "") if svc is not None else "",
                "tunnel": svc.get("tunnel", "") if svc is not None else "",
                "method": svc.get("method", "") if svc is not None else "",
                "confidence": svc.get("conf", "") if svc is not None else "",
            })
        osmatch = []
        for match in host.findall("./os/osmatch"):
            osmatch.append({"name": match.get("name", ""), "accuracy": match.get("accuracy", ""),
                            "line": match.get("line", "")})
        addresses = [{"type": x.get("addrtype", ""), "address": x.get("addr", "")}
                     for x in host.findall("address")]
        hosts.append({
            "status": status.get("state", "unknown") if status is not None else "unknown",
            "addresses": addresses,
            "hostnames": [x.get("name", "") for x in host.findall("./hostnames/hostname") if x.get("name")],
            "ports": sorted(ports, key=lambda x: (x["protocol"], x["port"])),
            "summary": counts,
            "os_matches": osmatch,
            "uptime": (host.find("uptime").get("seconds") if host.find("uptime") is not None else None),
            "distance": (host.find("distance").get("value") if host.find("distance") is not None else None),
        })
    totals = {"open": 0, "closed": 0, "filtered": 0, "open|filtered": 0, "unfiltered": 0}
    for host in hosts:
        for key, value in host["summary"].items():
            totals[key] = totals.get(key, 0) + value
    return {"hosts": hosts, "host_count": len(hosts), "summary": totals,
            "run_stats": root.find("runstats") is not None}

class ToolNmap(ToolBase):
    @property
    def tool_id(self) -> str:
        return "nmap"

    @property
    def name(self) -> str:
        return "Nmap / Network Intelligence"

    @property
    def description(self) -> str:
        return "Оригинальный Nmap: обнаружение узлов, TCP/UDP, порты, версии служб, ОС, NSE safe/discovery, traceroute и отчёты."

    def run(self, params: dict[str, Any]) -> dict[str, Any]:
        if params.get("authorized") is not True:
            return {"success": False, "error": "Подтвердите наличие разрешения на проверку указанных систем."}
        try:
            target = _validate_target(params.get("target"))
            ports = _validate_ports(params.get("ports", params.get("profile", "top1000")))
        except (ValueError, TypeError) as exc:
            return {"success": False, "error": str(exc)}

        executable = shutil.which("nmap")
        if not executable:
            return {"success": False, "error": "Nmap не установлен. Установите его через Настройки → Инструменты и зависимости."}

        scan_type = str(params.get("scan_type", "connect")).lower()
        scan_flags = {"connect": ["-sT"], "syn": ["-sS"], "udp": ["-sU"], "tcp_udp": ["-sS", "-sU"]}
        if scan_type not in scan_flags:
            return {"success": False, "error": "Неизвестный тип сканирования."}

        discovery = str(params.get("discovery", "ports")).lower()
        if discovery not in ("ports", "no_ping", "ping_only", "icmp_echo", "tcp_syn", "udp_probe", "arp"):
            return {"success": False, "error": "Неизвестный режим обнаружения узлов."}

        timing = str(params.get("timing", "T3")).upper()
        if timing not in ("T2", "T3", "T4"):
            return {"success": False, "error": "Доступны профили скорости T2, T3 и T4."}

        scripts = str(params.get("scripts", "none")).lower()
        if scripts not in ("none", "safe", "discovery"):
            return {"success": False, "error": "Для NSE выберите none, safe или discovery."}

        # -sn is a host-discovery-only mode; do not combine it with a
        # port-scan type such as -sT/-sS/-sU.
        args = [executable, *([] if discovery == "ping_only" else scan_flags[scan_type]), "-T" + timing[-1], "--reason"]
        discovery_flags = {"icmp_echo": ["-PE"], "tcp_syn": ["-PS"], "udp_probe": ["-PU"], "arp": ["-PR"]}
        args.extend(discovery_flags.get(discovery, []))
        if ":" in target:
            args.append("-6")
        if discovery == "no_ping":
            args.append("-Pn")
        elif discovery == "ping_only":
            args.append("-sn")
        if discovery != "ping_only":
            if ports == "all":
                args.extend(["-p", "1-65535"])
            elif ports == "fast":
                args.append("-F")
            elif ports in ("top100", "top1000"):
                args.extend(["--top-ports", "100" if ports == "top100" else "1000"])
            else:
                args.extend(["-p", ports])
        if params.get("service_detection", True) and discovery != "ping_only":
            intensity = params.get("version_intensity", 7)
            try:
                intensity = max(0, min(9, int(intensity)))
            except (TypeError, ValueError):
                return {"success": False, "error": "Интенсивность определения версий должна быть от 0 до 9."}
            args.extend(["-sV", "--version-intensity", str(intensity)])
        if params.get("os_detection") and discovery != "ping_only":
            args.append("-O")
        if params.get("traceroute"):
            args.append("--traceroute")
        dns = str(params.get("dns", "normal")).lower()
        if dns == "no":
            args.append("-n")
        elif dns == "all":
            args.append("-R")
        if scripts != "none" and discovery != "ping_only":
            args.extend(["--script", scripts])
        if params.get("open_only"):
            args.append("--open")
        if params.get("sequential_ports"):
            args.append("-r")
        try:
            retries = max(0, min(10, int(params.get("max_retries", 3))))
            debug_level = max(0, min(2, int(params.get("debug_level", 0))))
        except (TypeError, ValueError):
            return {"success": False, "error": "Проверьте число повторов (0–10) и уровень отладки (0–2)."}
        args.extend(["--max-retries", str(retries)])
        if debug_level:
            args.append("-d" + str(debug_level))
        if params.get("verbose"):
            args.append("-v")
        output_formats = params.get("output_formats", ["xml", "normal"])
        if not isinstance(output_formats, list):
            output_formats = ["xml", "normal"]
        output_formats = [x for x in output_formats if x in ("xml", "normal", "grepable")]
        if "xml" not in output_formats:
            output_formats.insert(0, "xml")
        args.extend(["-oX", "-"])

        timeout_seconds = max(60, min(int(params.get("timeout", 600)), 1800))
        started = time.monotonic()
        safe_env = {"PATH": os.environ.get("PATH", ""), "HOME": os.environ.get("HOME", "/tmp"),
                    "LANG": "C", "LC_ALL": "C"}
        normal_output = ""
        grepable_output = ""
        # Build report options once; keep each attempt's files isolated so Nmap
        # never collides with output from the automatic host-discovery retry.
        report_args: list[str] = []
        try:
            with tempfile.TemporaryDirectory(prefix="osint-nmap-") as temp_root:
                attempt_dirs = [Path(temp_root) / "first", Path(temp_root) / "retry"]
                for directory in attempt_dirs:
                    directory.mkdir()
                if "normal" in output_formats:
                    report_args.extend(["-oN", str(attempt_dirs[0] / "report.nmap")])
                if "grepable" in output_formats:
                    report_args.extend(["-oG", str(attempt_dirs[0] / "report.gnmap")])
                base_args = [*args, *report_args]
                run_args = [*base_args, "--", target]
                proc = subprocess.run(run_args, capture_output=True, text=True, encoding="utf-8",
                                      errors="replace", timeout=timeout_seconds, check=False, env=safe_env)
                xml_output = proc.stdout or ""
                discovery_fallback = False

                # A frequent false-negative is a host that blocks Nmap's default
                # ping probes. For a single explicitly supplied host, retry once
                # with -Pn; never expand or retry network ranges/lists.
                single_host = ("," not in target and "/" not in target and not re.search(r"(?:\\d{1,3}\\.){3}\\d{1,3}-\\d", target) and not re.search(r"[0-9A-Fa-f:]+-[0-9A-Fa-f:]+", target))
                if discovery == "ports" and single_host and proc.returncode in (0, 1) and xml_output.strip():
                    try:
                        first_root = ET.fromstring(xml_output)
                        first_hosts = first_root.findall("host")
                        first_up = any((h.find("status") is not None and h.find("status").get("state") == "up")
                                       for h in first_hosts)
                    except ET.ParseError:
                        first_up = True
                    if not first_up:
                        retry_args = [executable, "-Pn", *base_args[1:], "--", target]
                        if "normal" in output_formats:
                            retry_args[retry_args.index("-oN") + 1] = str(attempt_dirs[1] / "report.nmap")
                        if "grepable" in output_formats:
                            retry_args[retry_args.index("-oG") + 1] = str(attempt_dirs[1] / "report.gnmap")
                        proc = subprocess.run(retry_args, capture_output=True, text=True, encoding="utf-8",
                                              errors="replace", timeout=timeout_seconds, check=False, env=safe_env)
                        run_args = retry_args
                        xml_output = proc.stdout or ""
                        discovery_fallback = True

                normal_path = (attempt_dirs[1] if discovery_fallback else attempt_dirs[0]) / "report.nmap"
                grepable_path = (attempt_dirs[1] if discovery_fallback else attempt_dirs[0]) / "report.gnmap"
                if normal_path.exists():
                    normal_output = normal_path.read_text(encoding="utf-8", errors="replace")
                if grepable_path.exists():
                    grepable_output = grepable_path.read_text(encoding="utf-8", errors="replace")
                args = run_args
        except subprocess.TimeoutExpired:
            return {"success": False, "error": f"Превышено ограничение времени ({timeout_seconds} сек.)."}
        except OSError as exc:
            return {"success": False, "error": f"Не удалось запустить Nmap: {str(exc)[:300]}"}

        elapsed_ms = int((time.monotonic() - started) * 1000)
        if proc.returncode not in (0, 1) or not xml_output.strip():
            detail = (proc.stderr or xml_output or "Nmap не вернул XML-отчёт.").strip()[-3000:]
            return {"success": False, "error": f"Nmap завершился с кодом {proc.returncode}: {detail}",
                    "command": args[1:-2]}
        try:
            root = ET.fromstring(xml_output)
            # Nmap can exit with code 0/1 while skipping every target (for example,
            # when the OS routing table has no route). Such a run is not a scan.
            run_hosts = root.find("./runstats/hosts")
            reported_total = int(run_hosts.get("total", "0")) if run_hosts is not None else None
            if not root.findall("host") and reported_total == 0:
                stderr_text = (proc.stderr or "").strip()
                route_match = re.search(r"failed to determine route to .*?\(([^)]+)\)", stderr_text, re.I)
                route_detail = ""
                if route_match:
                    destination = route_match.group(1).strip()
                    ip_bin = shutil.which("ip")
                    if ip_bin:
                        try:
                            route_check = subprocess.run(
                                [ip_bin, "route", "get", destination],
                                capture_output=True, text=True, encoding="utf-8",
                                errors="replace", timeout=4, check=False, env=safe_env,
                            )
                            route_detail = (route_check.stdout or route_check.stderr or "").strip()
                        except (OSError, subprocess.TimeoutExpired):
                            route_detail = ""
                    message = (
                        f"Nmap не смог определить сетевой маршрут до {destination}. "
                        "Цель разрешилась в IP, но Kali не знает, через какой интерфейс/шлюз отправлять пакеты. "
                        "Проверьте подключение сети, VPN/туннель и таблицу маршрутизации (ip route)."
                    )
                    if route_detail:
                        message += f" Диагностика маршрута: {route_detail[:700]}"
                    if stderr_text:
                        message += f" Сообщение Nmap: {stderr_text[-1200:]}"
                else:
                    message = (
                        "Nmap не просканировал ни одного узла (в XML total=0). "
                        "Это не означает, что все порты закрыты. Проверьте формат цели, DNS, "
                        "сетевой маршрут и доступность интерфейса."
                    )
                    if stderr_text:
                        message += f" Сообщение Nmap: {stderr_text[-1200:]}"
                return {
                    "success": False, "error": message, "target": target,
                    "scan_type": scan_type, "discovery": discovery,
                    "duration_ms": elapsed_ms, "return_code": proc.returncode,
                    "stderr": stderr_text, "xml": xml_output,
                    "command": args[1:], "command_line": shlex.join(args),
                    "discovery_fallback": discovery_fallback,
                }
            # Parse from Nmap's XML in memory, retaining the complete raw report.
            hosts = []
            for host in root.findall("host"):
                status = host.find("status")
                ports_found = []
                counts = {"open": 0, "closed": 0, "filtered": 0, "open|filtered": 0, "unfiltered": 0}
                for item in host.findall("./ports/port"):
                    st, svc = item.find("state"), item.find("service")
                    state = st.get("state", "unknown") if st is not None else "unknown"
                    counts[state] = counts.get(state, 0) + 1
                    ports_found.append({"protocol": item.get("protocol", ""), "port": int(item.get("portid", "0")),
                        "state": state, "reason": st.get("reason", "") if st is not None else "",
                        "service": svc.get("name", "") if svc is not None else "",
                        "product": svc.get("product", "") if svc is not None else "",
                        "version": svc.get("version", "") if svc is not None else "",
                        "extra": svc.get("extrainfo", "") if svc is not None else ""})
                hosts.append({"status": status.get("state", "unknown") if status is not None else "unknown",
                    "addresses": [{"type": x.get("addrtype", ""), "address": x.get("addr", "")} for x in host.findall("address")],
                    "hostnames": [x.get("name", "") for x in host.findall("./hostnames/hostname") if x.get("name")],
                    "ports": sorted(ports_found, key=lambda x: (x["protocol"], x["port"])), "summary": counts,
                    "os_matches": [{"name": x.get("name", ""), "accuracy": x.get("accuracy", "")}
                                   for x in host.findall("./os/osmatch")]})
            totals = {"open": 0, "closed": 0, "filtered": 0, "open|filtered": 0, "unfiltered": 0}
            for host in hosts:
                for key, value in host["summary"].items():
                    totals[key] = totals.get(key, 0) + value
            parsed = {"hosts": hosts, "host_count": len(hosts), "summary": totals}
        except ET.ParseError:
            return {"success": False, "error": "Nmap вернул некорректный XML. Полный вывод: " + (proc.stderr or proc.stdout or "")[-1500:]}

        return {"success": True, "target": target, "scan_type": scan_type, "ports": ports,
                "discovery": discovery, "timing": timing, "scripts": scripts, "duration_ms": elapsed_ms,
                **parsed, "output": proc.stderr or "", "xml": xml_output,
                "command": args[1:], "command_line": shlex.join(args), "stderr": proc.stderr or "",
                "normal_output": normal_output, "grepable_output": grepable_output,
                "output_formats": output_formats, "return_code": proc.returncode,
                "discovery_fallback": discovery_fallback,
                "diagnostic": ("Первичная проверка не обнаружила узел; повторно выполнена проверка с -Pn, чтобы исключить блокировку ping-проб." if discovery_fallback else
                    ("Узел не обнаружен. Проверьте адрес, маршрутизацию, VPN/Firewall и доступность цели." if not hosts else
                     ("Узел доступен, но открытые порты не обнаружены; они могут быть закрыты или фильтроваться." if totals["open"] == 0 else "")))}
