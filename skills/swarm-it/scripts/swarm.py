"""Local CLI discovery and quiet batch execution. Python 3.9+, standard library."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

INTERVAL = 300
# These are candidate entry points. Discovery never runs an executable.
NAMES = (
    "cursor-agent agent devin grok qoderclicn qodercli opencode opencode-cli "
    "workbuddy-cli codebuddy cbc agy zcode dsh codex claude gemini kiro-cli pi "
    "copilot aider goose droid amp kimi crush vibe iflow trae hermes mmc"
).split()
APPS = ("Cursor", "Devin", "Qoder CN", "Qoder", "WorkBuddy", "CodeBuddy CN",
        "OpenCode", "Kiro", "Claude", "Antigravity", "ZCode", "DeepSeek Harness",
        "MiniMax Code", "Hermes", "Windsurf", "Codex")
MAC_CLI = (
    "OpenCode.app/Contents/Resources/opencode-cli",
    "DeepSeek Harness.app/Contents/Resources/runtime/cli/bin/dsh",
    "ChatGPT.app/Contents/Resources/codex-cli/bin/codex",
    "WorkBuddy.app/Contents/Resources/app.asar.unpacked/cli/bin/codebuddy",
)
# Non-interactive modes only. Confirm the installed version and permissions first.
COMMANDS = {
    "cursor": ("--print",), "devin": ("--permission-mode", "accept-edits", "-p"),
    "grok": ("--permission-mode", "default", "-p"),
    "qoder": ("--permission-mode", "default", "-p"),
    "codebuddy": ("--permission-mode", "default", "-p"),
    "workbuddy": ("--permission-mode", "default", "-p"),
    "opencode": ("run",), "agy": ("--print",), "claude": ("-p",),
    "codex": ("exec", "--sandbox", "workspace-write"), "gemini": ("-p",),
    "kiro": ("chat", "--no-interactive"), "pi": ("-p",),
    "zcode": ("--mode", "guarded", "--prompt"), "dsh": ("headless",),
}
ALIASES = {
    "cursor": {"cursor-agent", "agent"}, "grok": {"grok", "agent"},
    "qoder": {"qoderclicn", "qodercli"}, "kiro": {"kiro-cli"},
    "workbuddy": {"workbuddy-cli", "codebuddy", "cbc"},
    "codebuddy": {"codebuddy", "cbc"}, "opencode": {"opencode", "opencode-cli"},
}
DEFAULT_ONLY = {"zcode", "dsh"}


def scan():
    home = Path.home()
    dirs = [home / d for d in (".local/bin", ".local/opt/node/bin", ".opencode/bin",
                               ".kiro/bin", ".qoder/bin", ".claude/bin", ".grok/bin",
                               ".local/share/dispatcher-codebuddy-cli/node_modules/.bin")]
    apps = []
    paths = set()
    for name in NAMES:
        for search in [None, *map(str, dirs)]:
            found = shutil.which(name, path=search)
            if found and Path(found).is_absolute():
                paths.add(Path(found))
    if sys.platform == "darwin":
        for root in (Path("/Applications"), home / "Applications"):
            apps.extend(str(root / (n + ".app")) for n in APPS if (root / (n + ".app")).is_dir())
            paths.update(root / item for item in MAC_CLI if (root / item).is_file()
                         and os.access(root / item, os.X_OK))
    return {"candidates": [{"path": str(p), "target": str(p.resolve())} for p in sorted(paths)],
            "applications": apps}


def prepare(data, out):
    pool, jobs = data["approved"], data["jobs"]
    if (data.get("confirmed") is not True or not isinstance(pool, dict) or not pool
            or not isinstance(jobs, list) or not jobs):
        raise ValueError("require a confirmed, nonempty approved pool and jobs")
    ids, roots, batch = set(), [], []
    for job in jobs:
        name, agent, model = (job[k] for k in ("id", "agent", "model"))
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,47}", name) or name.lower() in ids:
            raise ValueError("unsafe or duplicate job id")
        ids.add(name.lower())
        if agent not in COMMANDS or agent not in pool:
            raise ValueError("unsupported or unapproved agent: " + agent)
        exe = Path(pool[agent])
        if not exe.is_absolute() or not exe.is_file() or not os.access(exe, os.X_OK):
            raise ValueError("expected an absolute executable path for " + agent)
        if exe.name.lower().removesuffix(".exe") not in ALIASES.get(agent, {agent}):
            raise ValueError("agent/command mismatch: " + agent)
        if exe.name.lower().removesuffix(".exe") == "agent":
            parts = [p.lower().lstrip(".") for p in exe.resolve().parts]
            markers = {brand for brand in ("cursor", "grok")
                       if any(p == brand or p.startswith(brand + "-") for p in parts)}
            if markers != {agent}:
                raise ValueError("ambiguous agent alias, use a verified product command")
        if os.name == "nt" and exe.suffix.lower() != ".exe":
            raise ValueError("use a verified native executable on Windows")
        cwd = Path(job["cwd"])
        if not cwd.is_absolute() or not cwd.is_dir():
            raise ValueError("missing absolute workspace for " + name)
        cwd = cwd.resolve()
        for root in [out.parent, *roots]:
            if root.is_relative_to(cwd) or cwd.is_relative_to(root):
                raise ValueError("overlapping work or control directories")
        roots.append(cwd)
        if (not model.strip() or model.startswith("-") or "\0" in model
                or any(c.isspace() for c in model)):
            raise ValueError("invalid model id")
        if agent in DEFAULT_ONLY and model != "@default":
            raise ValueError("this adapter cannot pin a model")
        kind = job["kind"]
        if kind not in ("ui", "functional"):
            raise ValueError("expected kind ui or functional")
        design = ""
        if kind == "ui":
            sample = Path(job.get("sample", ""))
            if (not sample.is_absolute() or not sample.is_file() or not os.access(sample, os.R_OK)
                    or not sample.stat().st_size):
                raise ValueError("missing readable, nonempty UI sample for " + name)
            design = ("\nUse this approved design sample as the visual and interaction reference: "
                      + str(sample) + ". Read it first. Do not edit it. If inaccessible, report and exit.")
        args = list(COMMANDS[agent])
        if model != "@default":
            pos = 1 if agent in {"opencode", "codex", "kiro"} else 0
            args[pos:pos] = ["--model", model]
        brief = job["brief"].strip()
        if not brief or "\0" in brief:
            raise ValueError("invalid brief")
        prompt = ("You are the assigned implementation worker. Follow the brief. "
                  "Do not delegate, change permissions, publish or request input. "
                  "If blocked, explain the blocker and exit." + design + "\n\n" + brief)
        batch.append(({"id": name, "agent": agent, "model": model, "cwd": str(cwd)},
                      [str(exe), *args, prompt]))
    return batch


def save(out, states):
    tmp = out / ".state.tmp"
    tmp.write_text(json.dumps({"checked": time.time(), "jobs": states},
                              ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(out / "state.json")


def run(plan):
    plan = plan.resolve(strict=True)
    out = plan.parent / "run"
    batch = prepare(json.loads(plan.read_text(encoding="utf-8")), out)
    out.mkdir(mode=0o700, exist_ok=False)  # Never replay a batch on reconnect.
    running, states = {}, []
    for state, argv in batch:
        name = state["id"]
        states.append(state)
        try:
            with (out / (name + ".log")).open("xb") as log:
                proc = subprocess.Popen(argv, cwd=state["cwd"], stdin=subprocess.DEVNULL,
                                        stdout=log, stderr=subprocess.STDOUT, shell=False)
            running[name] = proc
            state.update(status="running", pid=proc.pid, started=time.time())
        except OSError as exc:
            state.update(status="launch_failed", error=exc.strerror)
    save(out, states)
    while running:
        time.sleep(INTERVAL)
        for state in states:
            name = state["id"]
            if name not in running:
                continue
            code = running[name].poll()
            if code is not None:
                state.update(status="exited", code=code, ended=time.time())
                del running[name]
        save(out, states)
    return {s["id"]: s.get("code", "launch_failed") for s in states}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("scan", help="list candidate paths without launching agents")
    sub.add_parser("run", help="launch a confirmed local batch and wait").add_argument("plan", type=Path)
    args = parser.parse_args()
    if args.command == "scan":
        print(json.dumps(scan(), ensure_ascii=False))
        return 0
    try:
        result = run(args.plan)
    except (OSError, KeyError, TypeError, AttributeError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result))
    return int(any(result.values()))


if __name__ == "__main__":
    sys.exit(main())
