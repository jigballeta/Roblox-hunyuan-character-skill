"""Step 13 (optional) - upload an FBX to Roblox as a Model through Open Cloud and print its asset id.

  blender -b --factory-startup --python upload_model.py -- --file <model.fbx> --name "My Character"
      [--description "..."] [--env .env.local]

Plain Python 3 works too: python upload_model.py -- --file ...
Settings come from environment variables or the --env file (KEY=value lines; never commit it):
  ROBLOX_API_KEY                        an Open Cloud key with asset read and write access
  ROBLOX_USER_ID or ROBLOX_GROUP_ID     who will own the asset; set exactly one
"""

import json
import os
import sys
import time
import urllib.error
import urllib.request
import uuid

API = "https://apis.roblox.com/assets/v1/"


def options():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if len(argv) % 2 or any(not k.startswith("--") for k in argv[::2]):
        raise SystemExit("[upload] expected --key value pairs after --")
    return {k[2:]: v for k, v in zip(argv[::2], argv[1::2])}


def settings(path):
    env = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    env[k.strip()] = v.strip().strip("\"'")
    env.update({k: v for k, v in os.environ.items() if k.startswith("ROBLOX_") and v})
    return env


def call(url, key, body=None, content_type=None):
    req = urllib.request.Request(url, data=body, headers={"x-api-key": key})
    if content_type:
        req.add_header("Content-Type", content_type)
    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as err:
        raise SystemExit(f"[upload] Roblox answered {err.code}: {err.read().decode(errors='replace')[:300]}")


def main():
    a = options()
    for need in ("file", "name"):
        if need not in a:
            raise SystemExit(f"[upload] --{need} is required")
    env = settings(a.get("env", ".env.local"))
    key, user, group = (env.get(k) for k in ("ROBLOX_API_KEY", "ROBLOX_USER_ID", "ROBLOX_GROUP_ID"))
    if not key:
        raise SystemExit("[upload] ROBLOX_API_KEY is not set")
    if bool(user) == bool(group):
        raise SystemExit("[upload] set exactly one of ROBLOX_USER_ID and ROBLOX_GROUP_ID")
    request = {
        "assetType": "Model",
        "displayName": a["name"],
        "description": a.get("description", ""),
        "creationContext": {"creator": {"groupId": group} if group else {"userId": user}},
    }
    with open(a["file"], "rb") as fh:
        model = fh.read()
    mark = uuid.uuid4().hex
    body = (f'--{mark}\r\nContent-Disposition: form-data; name="request"\r\nContent-Type: application/json\r\n\r\n'
            f'{json.dumps(request)}\r\n--{mark}\r\nContent-Disposition: form-data; name="fileContent"; '
            f'filename="model.fbx"\r\nContent-Type: model/fbx\r\n\r\n').encode() + model + f"\r\n--{mark}--\r\n".encode()
    op = call(API + "assets", key, body, f"multipart/form-data; boundary={mark}")
    if "path" not in op:
        raise SystemExit(f"[upload] rejected: {op}")
    path = op["path"]
    for _ in range(150):
        if op.get("done"):
            asset_id = op.get("response", {}).get("assetId")
            if not asset_id:
                raise SystemExit(f"[upload] failed: {op}")
            print(f"[upload] asset id {asset_id}")
            return
        time.sleep(2)
        op = call(API + path, key)
    raise SystemExit(f"[upload] timed out waiting for {path}")


if __name__ == "__main__":
    main()
