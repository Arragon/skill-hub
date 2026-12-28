"""Local CLI discovery and quiet batch execution. Python 3.9+, standard library."""
import argparse
import hashlib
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


def required_text(value):
    return isinstance(value, str) and bool(value.strip()) and "\0" not in value


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(",", ":"))


def distinct_keys(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON key")
    return obj


def criteria(job):
    if not required_text(job.get("baseline")):
        raise ValueError("missing baseline")
    items = job.get("acceptance")
    if not isinstance(items, list) or not items:
        raise ValueError("missing acceptance criteria")
    expected = {}
    for item in items:
        if not isinstance(item, dict) or not all(required_text(item.get(k)) for k in
                                                ("id", "given", "when", "evidence")):
            raise ValueError("each criterion needs id, given, when and evidence")
        key, values = item["id"], item.get("expect")
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,47}", key) or key in expected:
            raise ValueError("invalid or duplicate criterion id")
        if not isinstance(values, dict) or not values or not all(
                required_text(k) and (required_text(v) or isinstance(v, (int, float))) for k, v in values.items()):
            raise ValueError("expect must be a nonempty object of scalar observations")
        expected[key] = values
    return expected


def fingerprint(job):
    return hashlib.sha256(canonical(job).encode("utf-8")).hexdigest()[:20]


def report_prompt(job):
    criteria(job)
    return (
        "\nPerform each required check on the final delivery. Do not change criteria, weaken tests, "
        "omit failures or claim unrun checks. Provide concrete redacted observations and short raw excerpts, "
        "including suite counts and exit code where applicable. Do not sign off on visual UX. "
        "End with exactly one line starting SWARM_REPORT followed by a space and one JSON object. "
        "Required fields: task=" + job["id"] + ", spec=" + fingerprint(job) +
        " (both strings), baseline (check the starting point matches " + canonical(job["baseline"]) +
        "), delivery (final revision or digest and location), scope, environment "
        "(all nonempty strings), issues (array of unresolved problems or limitations), results (one object "
        "per criterion with id, status PASS/FAIL/BLOCKED/NOT_RUN, method, actual as measured key/value "
        "pairs matching the expect keys and types, evidence as a self-contained excerpt, skipped as an integer). "
        "Do not include credentials. Criteria: " + canonical(job["acceptance"])
    )


def review(job, report):
    expected = criteria(job)
    if (not isinstance(report, dict) or report.get("task") != job["id"]
            or report.get("spec") != fingerprint(job)):
        raise ValueError("report does not match the dispatched task")
    if not all(required_text(report.get(k)) for k in ("baseline", "delivery", "scope", "environment")):
        raise ValueError("missing baseline, delivery, scope or environment")
    if report["baseline"] != job["baseline"]:
        raise ValueError("wrong baseline")
    rows = report.get("results")
    if not isinstance(rows, list):
        raise ValueError("missing results")
    seen, problems = set(), []
    if report.get("issues") != []:
        problems.append("unresolved issues or missing issues list")
    for row in rows:
        key = row.get("id") if isinstance(row, dict) else None
        if not required_text(key) or key not in expected or key in seen:
            raise ValueError("unexpected or duplicate result id: " + str(key))
        seen.add(key)
        if row.get("status") != "PASS":
            problems.append(key + ": not passed")
        if type(row.get("skipped")) is not int or row["skipped"] != 0:
            problems.append(key + ": skipped count missing or nonzero")
        if canonical(row.get("actual")) != canonical(expected[key]):
            problems.append(key + ": actual differs from expected")
        if not all(required_text(row.get(k)) for k in ("method", "evidence")):
            problems.append(key + ": method or evidence missing")
    problems.extend(key + ": missing" for key in expected if key not in seen)
    if problems:
        raise ValueError(" | ".join(problems))
    # Mechanical consistency only. The supervisor still reads the report, never project files.
    return {"status": "REPORT_READY", "ui_review_required": job["kind"] == "ui", "report": report}


def check(plan, name, supplied=None):
    # Do not call prepare(), inspect worktrees, run agents or follow report-provided paths.
    data = json.loads(plan.read_text(encoding="utf-8"), object_pairs_hook=distinct_keys)
    out = plan.resolve().parent / "run"
    state = json.loads((out / "state.json").read_text(encoding="utf-8"), object_pairs_hook=distinct_keys)
    job, = [j for j in data["jobs"] if j["id"] == name]
    task, = [t for t in state["jobs"] if t["id"] == name]
    if (task.get("spec") != fingerprint(job) or task.get("status") != "exited"
            or type(task.get("code")) is not int or task["code"] != 0):
        raise ValueError("plan changed or task has not exited successfully")
    if supplied is not None:
        raw = supplied.read_text(encoding="utf-8")
    else:
        # An earlier marker can be echoed output or a draft superseded by a failure.
        prefix = "SWARM_REPORT "
        last, count = "", 0
        with (out / (name + ".log")).open(encoding="utf-8", errors="replace") as stream:
            for line in stream:
                if line.strip():
                    last = line
                    count += line.startswith(prefix)
        if count != 1 or not last.startswith(prefix):
            raise ValueError("expected one final SWARM_REPORT line, supply the original final JSON via --report")
        raw = last[len(prefix):]
    return review(job, json.loads(raw, object_pairs_hook=distinct_keys))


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
                  "If blocked, explain the blocker and exit." + design + report_prompt(job) + "\n\n" + brief)
        batch.append(({"id": name, "agent": agent, "model": model, "cwd": str(cwd), "spec": fingerprint(job)},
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
    batch = prepare(json.loads(plan.read_text(encoding="utf-8"), object_pairs_hook=distinct_keys), out)
    out.mkdir(mode=0o700, exist_ok=False)  # Never replay a batch on reconnect.
    running = {}
    states = [state for state, _ in batch]
    for state in states:
        state["status"] = "pending"
    save(out, states)
    for state, argv in batch:
        name = state["id"]
        # An interrupt during Popen leaves an explicitly uncertain job, never a replay signal.
        state["status"] = "launching"
        save(out, states)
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
    verify = sub.add_parser("check", help="check only the final report against the frozen criteria")
    verify.add_argument("plan", type=Path)
    verify.add_argument("job")
    verify.add_argument("--report", type=Path, help="original final JSON if CLI wraps the reply")
    args = parser.parse_args()
    if args.command == "scan":
        print(json.dumps(scan(), ensure_ascii=False))
        return 0
    try:
        if args.command == "check":
            print(canonical(check(args.plan, args.job, args.report)))
            return 0
        result = run(args.plan)
    except (OSError, KeyError, TypeError, AttributeError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result))
    return int(any(result.values()))


if __name__ == "__main__":
    sys.exit(main())
