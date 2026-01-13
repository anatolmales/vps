#!/usr/bin/env python3

## Запускать python3 vless_url_to_06_outbounds.py "vless://..."
import os
import sys
import json
import re
import urllib.parse

# Normalize URL before parsing
def normalize_url(url):
    url = url.strip()
    if url.endswith("#"):
        url = url[:-1]
    return url

# Find next 06_outbounds index
def next_index():
    indexes = []
    for name in os.listdir("."):
        m = re.fullmatch(r"06_outbounds(\d+)\.json", name)
        if m:
            indexes.append(int(m.group(1)))
    return max(indexes, default=0) + 1

# Parse and validate VLESS URL
def parse_vless_url(url, strict=False):
    parsed = urllib.parse.urlparse(url)
    params = urllib.parse.parse_qs(parsed.query)

    # Flatten query parameters
    params = {k: v[0] for k, v in params.items()}

    # Basic validation
    if parsed.scheme != "vless":
        raise ValueError("URL scheme must be vless")

    if not parsed.username or not parsed.hostname or not parsed.port:
        raise ValueError("Missing uuid, host or port")

    # Strict validation rules
    if strict:
        if params.get("security") != "tls":
            raise ValueError("Strict: only security=tls allowed")

        if params.get("type") == "xhttp":
            if "path" not in params:
                raise ValueError("Strict: xhttp requires path")
            if "mode" not in params:
                raise ValueError("Strict: xhttp requires mode")

    return {
        "uuid": parsed.username,
        "address": parsed.hostname,
        "port": parsed.port,
        "params": params
    }

# Build outbound JSON block
def build_outbound(data, index):
    p = data["params"]
    network = p.get("type", "tcp")

    server_name = p.get("sni") or p.get("host")

    outbound = {
        "tag": f"proxy_{index}",
        "protocol": "vless",
        "settings": {
            "vnext": [
                {
                    "address": data["address"],
                    "port": data["port"],
                    "users": [
                        {
                            "id": data["uuid"],
                            "flow": p.get("flow", ""),
                            "encryption": "none",
                            "level": 0
                        }
                    ]
                }
            ]
        },
        "streamSettings": {
            "network": network,
            "security": "tls",
            "tlsSettings": {
                "alpn": p.get("alpn", "h2,http/1.1").split(","),
                "fingerprint": p.get("fp", "chrome"),
                "serverName": server_name,
                "allowInsecure": True,
                "show": False
            }
        }
    }

    # Validate serverName
    if not server_name:
        raise ValueError("serverName (sni or host) is required")

    # Add xhttp settings
    if network == "xhttp":
        outbound["streamSettings"]["xhttpSettings"] = {
            "path": urllib.parse.unquote(p.get("path", "/")),
            "mode": p.get("mode", "auto")
        }

    # Reject unsupported network types
    elif network != "tcp":
        raise ValueError(f"Unsupported network type: {network}")

    return outbound

# Entry point
def main():
    strict = False
    args = sys.argv[1:]

    if "--strict" in args:
        strict = True
        args.remove("--strict")

    if len(args) != 1:
        print("Usage: vless_url_to_06_outbounds.py [--strict] <vless-url>")
        sys.exit(1)

    try:
        url = normalize_url(args[0])
        index = next_index()
        data = parse_vless_url(url, strict=strict)
        outbound = build_outbound(data, index)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

    filename = f"06_outbounds{index}.json"
    with open(filename, "w") as f:
        json.dump({"outbounds": [outbound]}, f, indent=4)

    print(f"Created {filename}")

if __name__ == "__main__":
    main()
