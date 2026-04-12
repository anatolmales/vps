#!/usr/bin/env bash
set -euo pipefail

OUT_FILE="./warp.json"
TMP_JSON="$(mktemp)"

cleanup() {
  rm -f "$TMP_JSON"
}
trap cleanup EXIT

echo "[INFO] Registering WARP..."
bash -c "$(curl -fsSL https://warp-reg.vercel.app)" > "$TMP_JSON"

if [[ ! -s "$TMP_JSON" ]]; then
  echo "[ERROR] warp-reg returned empty response"
  exit 1
fi

python3 - "$TMP_JSON" "$OUT_FILE" <<'PY'
import json
import sys
from pathlib import Path

src = Path(sys.argv[1])
dst = Path(sys.argv[2])

data = json.loads(src.read_text(encoding="utf-8"))

outbound = {
    "outbound": {
        "tag": "warp",
        "protocol": "wireguard",
        "settings": {
            "secretKey": data["private_key"],
            "address": [
                f'{data["v4"]}/32',
                f'{data["v6"]}/128'
            ],
            "peers": [
                {
                    "publicKey": data["public_key"],
                    "endpoint": f'{data["endpoint"]["v4"]}:2408',
                    "keepAlive": 0
                }
            ],
            "reserved": data["reserved_dec"],
            "mtu": 1280
        }
    }
}

text = json.dumps(outbound, ensure_ascii=False, indent=2)
print(text)
dst.write_text(text + "\n", encoding="utf-8")
PY

echo
echo "[OK] Saved to $OUT_FILE"
