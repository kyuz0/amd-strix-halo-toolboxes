#!/opt/loom/bin/python
"""Launch a native Loom model card with explicit serving overrides."""
import argparse
import json
import os
from pathlib import Path
import subprocess


def deployment(package, name, context, speculation, draft_tokens=None):
    if type(context) is not int or context < 1:
        raise ValueError("Context must be a positive integer.")
    if speculation not in {"disabled", "dspark"}:
        raise ValueError("Select Disabled or DSpark speculative decoding.")
    if draft_tokens is not None and (type(draft_tokens) is not int or draft_tokens < 1):
        raise ValueError("Draft tokens must be a positive integer or omitted for Auto.")
    definition = {"kind": "text", "context_capacity": context, "rows": 1}
    if speculation == "disabled":
        definition["draft_depth"] = 0
    elif draft_tokens is not None:
        definition["draft_depth"] = draft_tokens
    return {"name": name, "model": {"path": str(package)}, "definition": definition}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="store_true")
    parser.add_argument("--package", type=Path)
    parser.add_argument("--model-name", default="Inkling-2-Mini")
    parser.add_argument("--context", type=int, default=1048576)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--speculation", choices=["disabled", "dspark"], default="dspark")
    parser.add_argument("--draft-tokens", type=int)
    parser.add_argument("--pool-backing", choices=["elastic", "fixed"], default="elastic")
    args = parser.parse_args()
    if args.version:
        return subprocess.call(["/opt/loom/bin/loom-serve", "--version"])
    if args.package is None or not args.package.is_file():
        parser.error("--package must name a local Loom model.json file")
    if not 1 <= args.port <= 65535:
        parser.error("port must be between 1 and 65535")
    try:
        data = deployment(args.package.resolve(), args.model_name, args.context,
                          args.speculation, args.draft_tokens)
    except ValueError as error:
        parser.error(str(error))
    path = Path("/tmp") / ("loom-deployment-" + str(os.getpid()) + ".json")
    path.write_text(json.dumps(data) + "\n")
    # Preserve the host's existing workload-watcher recognition without changing
    # the engine: this symlink points to the official loom-serve executable.
    binary = "/opt/loom/bin/llama-server-loom"
    os.execv(binary, [binary, "--model=" + str(path), "--device=amdgpu://",
                     "--pool_backing=" + args.pool_backing,
                     "--parameter_mode=file", "--listen=0.0.0.0:" + str(args.port)])


if __name__ == "__main__":
    raise SystemExit(main())
