"""
toolbox/compsci/networks.py

Networks and the web (the study roadmap's high-school and university stages). Each group name below is a
roadmap group of the calculator's stage:

High school
    Networks and web:  ip_address_info (IPv4 and IPv6: network, broadcast, hosts, class, private or public,
                       splitting into subnets), transmission_time (transmission, propagation, store-and-forward,
                       bandwidth-delay product), css_specificity (which CSS rule wins), http_status
University
    Networks:          tcp_congestion (slow start, congestion avoidance, Tahoe and Reno reactions to loss),
                       internet_checksum (the 16-bit ones' complement checksum of IP, TCP and UDP, RFC 1071),
                       network_protocol (ports, layers and purpose of common protocols; the OSI and TCP/IP models)
"""

import ipaddress
import math
import re

from ..errors import ToolboxError
from ._base import cs_operation, integer, limited_text, number, pick, positive, text, tidy

# ---------------------------------------------------------------------------- IP addresses


@cs_operation("high", "Networks and web", 'ip_address_info("192.168.1.130/26")')
def ip_address_info(address, subnets=None):
    """
    Everything about an IP address with its prefix (CIDR): the network and broadcast addresses, the subnet mask
    and wildcard, the first and last usable hosts and how many there are, the old class (A-E), whether it is
    private, public, loopback, link-local or multicast, the binary form - and optionally the network split into
    a number of equal subnets.

    Inputs:
        address (str):        For example "10.4.200.17/20", "192.168.1.130 255.255.255.192" or "2001:db8::1/64".
        subnets (int | None): Split the network into at least this many equal subnets (2-4096).

    Returns:
        dict: {"network", "broadcast", "netmask", "wildcard", "prefix", "first host", "last host", "usable hosts",
        "class", "kind", "binary", "subnets"}.
    """
    raw = text(address, "address")
    parts = raw.split()
    if len(parts) == 2:                                   # "address mask"
        raw = f"{parts[0]}/{parts[1]}"
    if "/" not in raw:
        raw += "/32" if ":" not in raw else "/128"
    try:
        interface = ipaddress.ip_interface(raw)
    except ValueError as error:
        raise ToolboxError(f"'{address}' is not an IP address with a prefix: {error}")
    net, ip = interface.network, interface.ip
    v4 = ip.version == 4
    kinds = [name for name, flag in (("loopback", ip.is_loopback), ("private", ip.is_private and not ip.is_loopback),
                                     ("link-local", ip.is_link_local), ("multicast", ip.is_multicast),
                                     ("reserved", ip.is_reserved), ("unspecified", ip.is_unspecified)) if flag]
    result = {"address": str(ip), "version": ip.version, "network": f"{net.network_address}/{net.prefixlen}",
              "prefix": net.prefixlen, "netmask": str(net.netmask), "kind": kinds or ["public"]}
    total = net.num_addresses
    if v4:
        first_octet = int(str(ip).split(".")[0])
        result["class"] = ("A" if first_octet < 128 else "B" if first_octet < 192 else "C" if first_octet < 224
                           else "D (multicast)" if first_octet < 240 else "E (reserved)")
        result["wildcard"] = str(net.hostmask)
        result["broadcast"] = str(net.broadcast_address)
        usable = total - 2 if net.prefixlen <= 30 else total   # /31 point-to-point links and /32 hosts use all
        hosts_first = net.network_address + (1 if net.prefixlen <= 30 else 0)
        hosts_last = net.broadcast_address - (1 if net.prefixlen <= 30 else 0)
        result.update({"first host": str(hosts_first), "last host": str(hosts_last), "usable hosts": usable,
                       "binary": ".".join(format(int(o), "08b") for o in str(ip).split(".")),
                       "mask binary": ".".join(format(int(o), "08b") for o in str(net.netmask).split("."))})
    else:
        result["addresses"] = f"2^{128 - net.prefixlen}" if 128 - net.prefixlen > 40 else total
        result["expanded"] = ip.exploded
    if subnets is not None:
        wanted = integer(subnets, "subnets", 2, 4096)
        extra = math.ceil(math.log2(wanted))
        if net.prefixlen + extra > net.max_prefixlen:
            raise ToolboxError(f"A /{net.prefixlen} cannot be split into {wanted} subnets.")
        pieces = list(net.subnets(prefixlen_diff=extra))
        result["subnets"] = {"new prefix": net.prefixlen + extra, "count": len(pieces),
                             "list": [str(p) for p in pieces[:64]],
                             "usable hosts each": (pieces[0].num_addresses - 2) if v4 and pieces[0].prefixlen <= 30
                             else pieces[0].num_addresses}
    return result


@cs_operation("high", "Networks and web", 'transmission_time(1.5e6, 100, distance_km=4000)')
def transmission_time(size_bytes, bandwidth_mbps, distance_km=0.0, hops=1, packet_bytes=None,
                      speed_km_per_s=200_000):
    """
    How long data takes to cross a network: the transmission time (pushing the bits onto the link, size ÷
    bandwidth), the propagation time (the signal travelling, distance ÷ speed, about 2/3 of light speed in fibre),
    store-and-forward over several hops with packets, and the bandwidth-delay product (bits "in flight").

    Inputs:
        size_bytes (float):         The amount of data in bytes.
        bandwidth_mbps (float):     Link bandwidth in megabits per second.
        distance_km (float):        Length of the path in km.
        hops (int):                 Links in a row (store-and-forward routers between them).
        packet_bytes (float | None): Packet size; without it the data is sent as one message.
        speed_km_per_s (float):     Propagation speed (default 200,000 km/s, fibre or copper).

    Returns:
        dict: {"transmission (s)", "propagation (s)", "total (s)", "packets", "bandwidth-delay product (bits)"}.
    """
    size = positive(size_bytes, "size_bytes")
    rate = positive(bandwidth_mbps, "bandwidth_mbps") * 1e6
    distance = positive(distance_km, "distance_km", allow_zero=True)
    links = integer(hops, "hops", 1, 1000)
    speed = positive(speed_km_per_s, "speed_km_per_s")
    bits = size * 8
    propagation = distance / speed
    if packet_bytes is not None:
        packet = positive(packet_bytes, "packet_bytes")
        count = math.ceil(size / packet)
        per_packet = packet * 8 / rate
        transmission = (count + links - 1) * per_packet            # the pipeline fills, then one packet per slot
    else:
        count = 1
        transmission = links * bits / rate                          # the whole message is stored at each hop
    total = transmission + propagation
    return tidy({"bits": bits, "transmission (s)": transmission, "propagation (s)": propagation,
                 "total (s)": total, "packets": count, "hops": links,
                 "bandwidth-delay product (bits)": rate * propagation,
                 "round-trip time (s)": 2 * propagation,
                 "throughput (Mbit/s)": bits / total / 1e6 if total else None}, 6)


# ---------------------------------------------------------------------------- CSS

def _split_top(text_, separator=","):
    """
    Split text at a separator that is not inside brackets.

    Inputs:
        text_ (str):     The text.
        separator (str): The character to split at.

    Returns:
        list[str]: The pieces.
    """
    pieces, depth, current = [], 0, ""
    for ch in text_:
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth -= 1
        if ch == separator and depth == 0:
            pieces.append(current)
            current = ""
        else:
            current += ch
    pieces.append(current)
    return [p.strip() for p in pieces if p.strip()]


def _specificity(selector):
    """
    The specificity (a, b, c) of one complex selector, per CSS Selectors Level 4.

    Inputs:
        selector (str): For example "#nav ul > li.active a:hover::after".

    Returns:
        tuple: (ids, classes/attributes/pseudo-classes, types/pseudo-elements).
    """
    a = b = c = 0
    i, s = 0, selector
    while i < len(s):
        ch = s[i]
        if ch == "#":
            a += 1
            i += 1 + len(re.match(r"[\w-]*", s[i + 1:]).group(0))
        elif ch == ".":
            b += 1
            i += 1 + len(re.match(r"[\w-]*", s[i + 1:]).group(0))
        elif ch == "[":
            end = s.find("]", i)
            if end < 0:
                raise ToolboxError(f"An attribute selector in '{selector}' is not closed.")
            b += 1
            i = end + 1
        elif s.startswith("::", i):
            c += 1
            i += 2 + len(re.match(r"[\w-]*", s[i + 2:]).group(0))
            if i < len(s) and s[i] == "(":
                depth, j = 0, i
                while j < len(s):
                    depth += s[j] == "("
                    depth -= s[j] == ")"
                    j += 1
                    if depth == 0:
                        break
                i = j
        elif ch == ":":
            name = re.match(r"[\w-]*", s[i + 1:]).group(0)
            i += 1 + len(name)
            argument = None
            if i < len(s) and s[i] == "(":
                depth, j = 0, i
                while j < len(s):
                    depth += s[j] == "("
                    depth -= s[j] == ")"
                    j += 1
                    if depth == 0:
                        break
                argument = s[i + 1:j - 1]
                i = j
            lowered = name.lower()
            if lowered in ("before", "after", "first-line", "first-letter"):      # old one-colon pseudo-elements
                c += 1
            elif lowered == "where":
                pass                                                              # :where() adds nothing
            elif lowered in ("is", "not", "has", "matches") and argument is not None:
                best = max((_specificity(x) for x in _split_top(argument)), default=(0, 0, 0))
                a, b, c = a + best[0], b + best[1], c + best[2]
            elif lowered in ("nth-child", "nth-last-child") and argument and " of " in argument:
                best = max(_specificity(x) for x in _split_top(argument.split(" of ", 1)[1]))
                a, b, c = a + best[0], b + 1 + best[1], c + best[2]
            else:
                b += 1
        elif ch.isalpha() or ch == "_" or ch == "-":
            name = re.match(r"[\w-]+", s[i:]).group(0)
            c += 1
            i += len(name)
        elif ch == "*" and s[i + 1:i + 2] == "|":
            i += 2
        else:                                                    # combinators, spaces, *, |
            i += 1
    return a, b, c


@cs_operation("high", "Networks and web", 'css_specificity(["#nav .item a:hover", "ul li a", ".menu > a.active"])')
def css_specificity(selectors):
    """
    The specificity of CSS selectors as (ids, classes, types) - counting IDs, then classes, attributes and
    pseudo-classes, then element types and pseudo-elements, with :is(), :not() and :has() taking their most
    specific argument and :where() counting nothing - and which selector wins when they style the same element
    (inline styles and !important beat them all).

    Inputs:
        selectors (str | list[str]): One selector, a comma-separated list or a list of selectors.

    Returns:
        dict: {"selectors": [{"selector", "specificity", "as number"}], "winner"}.
    """
    if isinstance(selectors, str):
        items = _split_top(limited_text(selectors, "selectors", 5000))
    elif isinstance(selectors, (list, tuple)) and selectors:
        items = [limited_text(s, "selector", 2000) for s in selectors]
    else:
        raise ToolboxError("'selectors' must be a selector or a list of selectors.")
    if len(items) > 100:
        raise ToolboxError("Give at most 100 selectors.")
    rows = []
    for index, selector in enumerate(items):
        a, b, c = _specificity(selector)
        rows.append({"selector": selector, "specificity": [a, b, c], "as text": f"({a}, {b}, {c})", "order": index})
    best = max(rows, key=lambda r: (tuple(r["specificity"]), r["order"]))
    ties = [r["selector"] for r in rows if r["specificity"] == best["specificity"]]
    for r in rows:
        r.pop("order")
    return {"selectors": rows, "winner": best["selector"],
            "why": ("highest specificity" if len(ties) == 1 else
                    "equal specificity - the rule written last wins"),
            "note": "inline style=\"...\" beats any selector, and !important beats normal declarations"}


HTTP_CODES = {
    100: "Continue", 101: "Switching Protocols", 103: "Early Hints",
    200: "OK", 201: "Created", 202: "Accepted", 204: "No Content", 206: "Partial Content",
    301: "Moved Permanently", 302: "Found (temporary redirect)", 303: "See Other", 304: "Not Modified",
    307: "Temporary Redirect", 308: "Permanent Redirect",
    400: "Bad Request", 401: "Unauthorized (log in first)", 403: "Forbidden", 404: "Not Found",
    405: "Method Not Allowed", 406: "Not Acceptable", 408: "Request Timeout", 409: "Conflict", 410: "Gone",
    413: "Content Too Large", 414: "URI Too Long", 415: "Unsupported Media Type", 418: "I'm a teapot (an April "
    "Fools' joke, RFC 2324)", 422: "Unprocessable Content", 425: "Too Early", 429: "Too Many Requests",
    451: "Unavailable For Legal Reasons",
    500: "Internal Server Error", 501: "Not Implemented", 502: "Bad Gateway", 503: "Service Unavailable",
    504: "Gateway Timeout", 505: "HTTP Version Not Supported",
}
HTTP_CLASSES = {1: "informational - the request continues", 2: "success", 3: "redirection - look elsewhere",
                4: "client error - the request is wrong", 5: "server error - the server failed"}


@cs_operation("high", "Networks and web", 'http_status(404)')
def http_status(code=None):
    """
    What an HTTP status code means: its name, its class (1xx informational, 2xx success, 3xx redirection,
    4xx client error, 5xx server error) and whether retrying might help. Without a code, the common ones.

    Inputs:
        code (int | None): For example 200, 301, 404, 429 or 503.

    Returns:
        dict: {"code", "name", "class", "retry"} or {"codes": {...}}.
    """
    if code is None:
        return {"codes": HTTP_CODES, "classes": HTTP_CLASSES}
    value = integer(code, "code", 100, 599)
    group = value // 100
    retry = ("yes, after the time in the Retry-After header" if value in (429, 503) else
             "maybe - it may be a passing problem" if value in (500, 502, 504, 408) else
             "no - change the request first" if group == 4 else "not needed")
    return {"code": value, "name": HTTP_CODES.get(value, "(not a standard code)"), "class": HTTP_CLASSES[group],
            "retry": retry}


# ---------------------------------------------------------------------------- university networks

@cs_operation("university", "Networks", 'tcp_congestion(16, ssthresh=8, losses={"8": "3dup", "13": "timeout"})')
def tcp_congestion(rounds, ssthresh=8, losses=None, variant="reno", initial=1):
    """
    TCP congestion control, round trip by round trip: slow start doubles the congestion window until the
    threshold, congestion avoidance then adds one segment per round (additive increase); on a loss the threshold
    halves - a timeout drops the window to 1, three duplicate ACKs (Reno's fast recovery) drop it to the new
    threshold (Tahoe always goes back to 1).

    Inputs:
        rounds (int):          Round trips to simulate (1-200).
        ssthresh (float):      The starting slow-start threshold, in segments.
        losses (dict | None):  Round number -> "timeout" or "3dup" (a loss detected at the end of that round).
        variant (str):         reno or tahoe.
        initial (float):       Starting window, in segments (default 1).

    Returns:
        dict: {"rounds": [{"round", "cwnd", "ssthresh", "phase", "event"}], "segments sent"}.
    """
    count = integer(rounds, "rounds", 1, 200)
    threshold = positive(ssthresh, "ssthresh")
    window = positive(initial, "initial")
    kind = pick(["reno", "tahoe"], variant, "variant")
    events = {}
    for key, value in (losses or {}).items():
        events[integer(int(key), "loss round", 1, count)] = pick(["timeout", "3dup"], value, "loss")
    def whole(x):
        """
        Show a window size as a whole number when it is one (halving 12 gives 6, not 6.0).

        Inputs:
            x (float): The size.

        Returns:
            int | float: The size.
        """
        return int(x) if float(x).is_integer() else x

    rows, sent = [], 0
    for r in range(1, count + 1):
        phase = "slow start" if window < threshold else "congestion avoidance"
        event = events.get(r)
        rows.append({"round": r, "cwnd": whole(window), "ssthresh": whole(threshold), "phase": phase, "event": event})
        sent += window
        if event:
            threshold = max(window / 2, 2)
            window = 1 if (event == "timeout" or kind == "tahoe") else threshold
        elif phase == "slow start":
            window = min(window * 2, threshold) if window * 2 > threshold else window * 2
        else:
            window += 1
    return tidy({"variant": kind, "rounds": rows, "segments sent": sent})


def _words(data):
    """
    Read data for the internet checksum as 16-bit words: hex text ("4500 0073 ..."), a list of numbers 0-65535,
    or plain text (UTF-8 bytes).

    Inputs:
        data (str | list[int]): The data.

    Returns:
        list[int]: The 16-bit words (an odd final byte is padded with zero).
    """
    if isinstance(data, (list, tuple)):
        return [integer(w, "word", 0, 0xFFFF) for w in data]
    raw = limited_text(data, "data", 200_000)
    compact = re.sub(r"[\s:]", "", raw.lower().removeprefix("0x"))
    if re.fullmatch(r"[0-9a-f]+", compact) and (len(compact) % 2 == 0) and re.search(r"[\s:]|^[0-9a-f]{4,}$", raw):
        payload = bytes.fromhex(compact)
    else:
        payload = raw.encode("utf-8")
    if len(payload) % 2:
        payload += b"\0"
    return [int.from_bytes(payload[i:i + 2], "big") for i in range(0, len(payload), 2)]


@cs_operation("university", "Networks", 'internet_checksum("0001 f203 f4f5 f6f7")')
def internet_checksum(data, checksum=None):
    """
    The Internet checksum used in IPv4, TCP and UDP headers (RFC 1071): add the data as 16-bit words in ones'
    complement arithmetic (carries wrap around) and invert the result. With a checksum, verify that the data
    plus checksum adds up to all ones.

    Inputs:
        data (str | list[int]):   Hex text such as "4500 0073 0000 4000", a list of 16-bit numbers, or text.
        checksum (str | int | None): A received checksum to verify.

    Returns:
        dict: {"words", "sum", "checksum", "valid" (when verifying)}.
    """
    words = _words(data)
    if not words or len(words) > 100_000:
        raise ToolboxError("Give between 1 and 100,000 words of data.")
    total = 0
    for w in words:
        total += w
        total = (total & 0xFFFF) + (total >> 16)
    result = {"words": [f"{w:04x}" for w in words[:64]], "sum": f"{total:04x}", "checksum": f"{(~total) & 0xFFFF:04x}"}
    if checksum is not None:
        value = int(checksum, 16) if isinstance(checksum, str) else integer(checksum, "checksum", 0, 0xFFFF)
        check = total + value
        check = (check & 0xFFFF) + (check >> 16)
        result["valid"] = check == 0xFFFF
    return result


PROTOCOLS = {
    "http": ([80], "TCP", 7, "application", "the web: requesting pages and APIs (plain text)"),
    "https": ([443], "TCP (or QUIC over UDP for HTTP/3)", 7, "application", "HTTP encrypted with TLS"),
    "http/3": ([443], "QUIC over UDP", 7, "application", "the newest HTTP, faster to connect and to recover from loss"),
    "ftp": ([20, 21], "TCP", 7, "application", "file transfer (unencrypted; prefer SFTP)"),
    "sftp": ([22], "TCP", 7, "application", "file transfer over SSH"),
    "ssh": ([22], "TCP", 7, "application", "secure remote login and commands"),
    "telnet": ([23], "TCP", 7, "application", "remote login, unencrypted - obsolete"),
    "smtp": ([25, 587], "TCP", 7, "application", "sending email (587 with authentication)"),
    "pop3": ([110, 995], "TCP", 7, "application", "downloading email (995 with TLS)"),
    "imap": ([143, 993], "TCP", 7, "application", "reading email kept on the server (993 with TLS)"),
    "dns": ([53], "UDP (TCP for large replies)", 7, "application", "turning names such as example.org into IP addresses"),
    "dhcp": ([67, 68], "UDP", 7, "application", "giving devices an IP address automatically"),
    "ntp": ([123], "UDP", 7, "application", "synchronising clocks"),
    "snmp": ([161, 162], "UDP", 7, "application", "monitoring network devices"),
    "rdp": ([3389], "TCP", 7, "application", "remote desktop (Windows)"),
    "websocket": ([80, 443], "TCP", 7, "application", "a two-way connection between a web page and a server"),
    "tls": ([], "TCP", 6, "between application and transport", "encryption and authentication (the S in HTTPS)"),
    "tcp": ([], "-", 4, "transport", "reliable, ordered byte streams with flow and congestion control"),
    "udp": ([], "-", 4, "transport", "fast, connectionless datagrams with no delivery guarantee"),
    "quic": ([443], "UDP", 4, "transport", "encrypted, multiplexed transport built on UDP (used by HTTP/3)"),
    "ip": ([], "-", 3, "internet", "addressing and routing packets between networks"),
    "icmp": ([], "IP", 3, "internet", "error and diagnostic messages (ping, traceroute)"),
    "bgp": ([179], "TCP", 7, "application (routing between networks)", "the routing protocol between internet providers"),
    "ospf": ([], "IP", 3, "internet", "routing inside one organisation's network (link-state)"),
    "arp": ([], "-", 2, "link", "finding the MAC address for an IPv4 address on the local network"),
    "ethernet": ([], "-", 2, "link", "wired local networks (frames, MAC addresses)"),
    "wi-fi": ([], "-", 2, "link", "wireless local networks (IEEE 802.11)"),
}
OSI = {7: "application", 6: "presentation", 5: "session", 4: "transport", 3: "network", 2: "data link", 1: "physical"}


@cs_operation("university", "Networks", 'network_protocol("dns")')
def network_protocol(name=None):
    """
    A common network protocol's well-known port(s), the transport it runs on, its OSI layer and TCP/IP layer and
    what it is for - or which protocol uses a port number. Without a name, the OSI seven-layer model and the
    TCP/IP four-layer model.

    Inputs:
        name (str | int | None): A protocol such as "https", "dns", "ssh", or a port number such as 443.

    Returns:
        dict: {"protocol", "ports", "transport", "OSI layer", "TCP/IP layer", "purpose"} or the layer models.
    """
    if name is None:
        return {"OSI": {str(k): v for k, v in OSI.items()},
                "TCP/IP": {"4": "application (OSI 5-7)", "3": "transport (OSI 4)", "2": "internet (OSI 3)",
                           "1": "link (OSI 1-2)"}, "protocols": sorted(PROTOCOLS)}
    if isinstance(name, int) and not isinstance(name, bool):
        port = integer(name, "port", 0, 65535)
        users = [p for p, row in PROTOCOLS.items() if port in row[0]]
        if not users:
            kind = "well-known (0-1023)" if port < 1024 else "registered (1024-49151)" if port < 49152 else \
                "dynamic or private (49152-65535)"
            return {"port": port, "protocols": [], "range": kind}
        return {"port": port, "protocols": users}
    key = text(name, "name").lower().replace(" ", "")
    key = {"wifi": "wi-fi", "http3": "http/3", "ssl": "tls", "ipv4": "ip", "ipv6": "ip", "ws": "websocket",
           "wss": "websocket", "pop": "pop3"}.get(key, key)
    if key not in PROTOCOLS:
        raise ToolboxError(f"I don't know '{name}'. Try one of: {', '.join(sorted(PROTOCOLS))}, or a port number.")
    ports, transport, layer, tcpip, purpose = PROTOCOLS[key]
    return {"protocol": key, "ports": ports, "transport": transport, "OSI layer": f"{layer} ({OSI[layer]})",
            "TCP/IP layer": tcpip, "purpose": purpose}
