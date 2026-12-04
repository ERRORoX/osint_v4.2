"""Conservative Nmap adapter for explicitly authorized single-host checks."""
from __future__ import annotations
import ipaddress, os, re, shutil, socket, subprocess, time
import xml.etree.ElementTree as ET
from typing import Any
from tools.base import ToolBase

_HOST_RE = re.compile(r"^(?=.{1,253}$)(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)(?:\.(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?))*\.?$")

def _resolve_single_target(raw: str) -> tuple[str, str]:
    value = raw.strip()
    if not value or len(value) > 253 or any(ch in value for ch in "/\\\\@?#: "):
        raise ValueError("Укажите один IP-адрес или доменное имя без URL, порта и CIDR.")

    # Parse literal IPs separately so validation errors cannot fall through
    # and be misinterpreted as DNS hostnames.
    try:
        address = ipaddress.ip_address(value)
    except ValueError:
        address = None

    if address is not None:
        if address.is_loopback:
            # Explicit loopback IPs are useful for a local self-test.
            return address.compressed, address.compressed
        if address.is_link_local or address.is_multicast or address.is_unspecified or address.is_reserved:
            raise ValueError("Link-local, multicast и зарезервированные адреса не принимаются.")
        return address.compressed, address.compressed

    try:
        hostname = value.rstrip(".").encode("idna").decode("ascii").lower()
    except UnicodeError:
        raise ValueError("Некорректное доменное имя.")
    if not _HOST_RE.fullmatch(hostname):
        raise ValueError("Некорректное доменное имя.")
    try:
        records = socket.getaddrinfo(hostname, None, type=socket.SOCK_STREAM)
    except socket.gaierror:
        raise ValueError("Не удалось разрешить доменное имя в IP-адрес.")
    addresses = sorted({item[4][0] for item in records})
    if len(addresses) != 1:
        raise ValueError("Домен должен разрешаться ровно в один IP. Укажите конкретный IP-адрес.")
    address = ipaddress.ip_address(addresses[0])
    if address.is_loopback or address.is_link_local or address.is_multicast or address.is_unspecified or address.is_reserved:
        raise ValueError("Loopback, link-local, multicast и зарезервированные адреса через доменное имя не принимаются.")
    return hostname, address.compressed

def _parse_xml(raw: str) -> dict[str, Any]:
    try: root = ET.fromstring(raw)
    except ET.ParseError: raise RuntimeError("Nmap вернул некорректный XML-отчёт.")
    host = root.find("host")
    if host is None: return {"host_status":"not_detected","ports":[],"summary":{"open":0,"closed":0,"filtered":0}}
    status_node=host.find("status")
    ports=[]; counts={"open":0,"closed":0,"filtered":0}
    for item in host.findall("./ports/port"):
        st=item.find("state"); svc=item.find("service")
        state=st.get("state","unknown") if st is not None else "unknown"
        counts[state]=counts.get(state,0)+1
        ports.append({"protocol":item.get("protocol",""),"port":int(item.get("portid","0")),"state":state,
          "reason":st.get("reason","") if st is not None else "",
          "service":svc.get("name","") if svc is not None else "",
          "product":svc.get("product","") if svc is not None else "",
          "version":svc.get("version","") if svc is not None else ""})
    return {"host_status":status_node.get("state","unknown") if status_node is not None else "unknown",
      "addresses":[{"type":x.get("addrtype",""),"address":x.get("addr","")} for x in host.findall("address")],
      "hostnames":[x.get("name","") for x in host.findall("./hostnames/hostname") if x.get("name")],
      "ports":sorted(ports,key=lambda x:(x["protocol"],x["port"])),"summary":counts}

class ToolNmap(ToolBase):
    @property
    def tool_id(self)->str:return "nmap"
    @property
    def name(self)->str:return "Nmap / Network Intelligence"
    @property
    def description(self)->str:return "Проверка TCP-портов и определение служб одного собственного или разрешённого узла."
    def run(self,params:dict[str,Any])->dict[str,Any]:
        if params.get("authorized") is not True:
            return {"success":False,"error":"Подтвердите, что владеете целью или имеете разрешение на проверку."}
        try: display_target,resolved_ip=_resolve_single_target(str(params.get("target") or ""))
        except (ValueError,UnicodeError) as exc:return {"success":False,"error":str(exc)}
        executable=shutil.which("nmap")
        if not executable:return {"success":False,"error":"Nmap не установлен. Установите его через управление зависимостями ОС."}
        top_ports="1000" if str(params.get("profile"))=="top1000" else "100"
        command=[executable,"-sT","-sV","--version-light","-T3","-n","--top-ports",top_ports,"--reason","-oX","-",resolved_ip]
        started=time.monotonic()
        safe_env={"PATH":os.environ.get("PATH",""),"HOME":os.environ.get("HOME","/tmp"),"LANG":"C"}
        try:
            proc=subprocess.run(command,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=300,check=False,env=safe_env)
        except subprocess.TimeoutExpired:return {"success":False,"error":"Проверка остановлена: превышено ограничение времени 5 минут."}
        except OSError as exc:return {"success":False,"error":f"Не удалось запустить Nmap: {str(exc)[:180]}"}
        elapsed_ms=int((time.monotonic()-started)*1000); xml_output=proc.stdout or ""
        if proc.returncode not in (0,1) or not xml_output.strip():
            detail=(proc.stderr or xml_output or "Нет вывода Nmap.").strip()[-1200:]
            return {"success":False,"error":f"Nmap завершился с кодом {proc.returncode}: {detail}"}
        try: parsed=_parse_xml(xml_output)
        except RuntimeError as exc:return {"success":False,"error":str(exc)}
        lines=[f"Цель: {display_target}",f"IP: {resolved_ip}",f"Состояние узла: {parsed['host_status']}",
          f"Открытых портов: {parsed['summary'].get('open',0)}",f"Закрытых портов: {parsed['summary'].get('closed',0)}",
          f"Фильтруемых портов: {parsed['summary'].get('filtered',0)}",f"Профиль: top-{top_ports}",f"Время: {elapsed_ms/1000:.1f} сек.",""]
        for port in parsed["ports"]:
            service=" ".join(x for x in (port["service"],port["product"],port["version"]) if x)
            lines.append(f"{port['protocol']}/{port['port']}  {port['state']}  {service or 'служба не определена'}")
        return {"success":True,"target":display_target,"resolved_ip":resolved_ip,"profile":"top-"+top_ports,
          "duration_ms":elapsed_ms,**parsed,"output":"\n".join(lines),
          "safety":"Один узел; TCP connect scan и лёгкое определение версий. NSE, UDP, OS detection и stealth-режимы не запускались."}
