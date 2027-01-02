#!/usr/bin/env python3
"""Install Muse in VS Code and capture a controlled public-fixture session."""
import argparse
from argparse import Namespace
import json
import runpy
import shutil
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import ProxyHandler, build_opener

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TOOLS = ROOT / "scripts"
FIXTURE = ROOT / "experiments/qwen4-35b-a3b/fixture"
MODEL = "Muse-Glimmer-1.5-30B-INT4"
MARKER = "LOCAL-QWEN4-READY-731"
PROMPTS = {
    "marker": "Use a workspace read tool to read README.md. Reply with only the exact release marker on a single line.",
    "repair": (
        "Read README.md and src/normalize.py using workspace tools. Edit src/normalize.py "
        "to satisfy the documented contract. Use standard Python with no imports and keep "
        "the change limited to that function. In your reply report what you changed."
    ),
    "repeat-marker": "Use a workspace read tool to read README.md. Reply with only the exact release marker on a single line.",
}


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")


def install(args):
    command = [
        sys.executable, str(TOOLS / "install-vscode-model.py"), "--port", "8016",
        "--provider", str(HERE / "provider.json"), "--install-agent",
        "--agent-source", str(HERE / "local-muse.agent.md"),
        "--agent-target", str(args.agent_target),
    ]
    if args.target:
        command += ["--target", str(args.target)]
    if args.check:
        command += ["--check"]
    subprocess.run(command, check=True)


def workspace_path(state, out):
    return state / "editor-workspaces" / out.name


def prepare(args):
    out = args.out.resolve()
    opener = build_opener(ProxyHandler({}))
    with opener.open("http://127.0.0.1:8015/v1/models", timeout=5) as response:
        models = json.load(response)
    if MODEL not in {model["id"] for model in models["data"]}:
        raise ValueError(f"Local server did not advertise {MODEL}")
    workspace = workspace_path(args.state, out)
    shutil.copytree(FIXTURE, workspace, ignore=shutil.ignore_patterns(".DS_Store", "__pycache__"))
    agents = workspace / ".github/agents"
    agents.mkdir(parents=True)
    shutil.copyfile(HERE / "local-muse.agent.md", agents / "local-muse.agent.md")
    out.mkdir(parents=True)
    model_info = {
        "model": MODEL,
        "endpoint": "http://127.0.0.1:8016/v1/chat/completions",
        "profile": (args.state / "profile").read_text().strip(),
        "vscode_version": subprocess.check_output(["code", "--version"], text=True).splitlines(),
        "fixture": "experiments/qwen4-35b-a3b/fixture",
    }
    write_json(out / "environment.json", model_info)
    write_json(out / "prompts.json", PROMPTS)
    write_json(out / "models.json", models)
    return workspace


def open_fixture(args):
    workspace = prepare(args)
    print(f"Fixture: {workspace}")
    if not args.no_open:
        subprocess.run(["code", "--new-window", str(workspace)], check=True)


def arm(args):
    out = args.out.resolve()
    if not (out / "environment.json").is_file():
        raise ValueError("Prepare the editor run first")
    task = out / args.task
    task.mkdir()
    write_json(task / "start.json", {"task": args.task, "armed_unix_s": time.time()})
    print(PROMPTS[args.task])


def automate(args):
    workspace = prepare(args)
    out = args.out.resolve()
    write_json(workspace / ".muse-editor-run.json", {"out": str(out), "prompts": PROMPTS})
    # VS Code reuses a development window for a matching extension path.
    extension = args.state / "editor-extensions" / out.name
    shutil.copytree(HERE / "vscode-benchmark", extension)
    command = [
        "code", "--new-window", "--disable-workspace-trust",
        f"--extensionDevelopmentPath={extension}", str(workspace),
    ]
    subprocess.run(command, check=True)
    print(f"VS Code development window opened for {workspace}.")


def capture(args):
    out = args.out.resolve()
    task = out / args.task
    start = json.loads((task / "start.json").read_text())
    captures = task / "captures"
    captures.mkdir(exist_ok=True)
    completion_path = task / "editor-completion.json"
    completion = json.loads(completion_path.read_text()) if completion_path.exists() else {}
    finished = completion.get("ended_unix_s", time.time())
    exact_text_match = False
    for path in sorted((args.state / "captures").glob("*-summary.json")):
        if not start["armed_unix_s"] <= path.stat().st_mtime <= finished:
            continue
        data = json.loads(path.read_text())
        if data.get("model") != MODEL or data.get("workload") != "unlabeled-client":
            continue
        shutil.copyfile(path, captures / path.name)
        response = path.with_name(path.name.replace("-summary.json", "-response.json"))
        if response.exists():
            shutil.copyfile(response, captures / response.name)
            exact_text_match |= json.loads(response.read_text()).get("exact_text_match", False)
    summary_status = subprocess.run(
        [sys.executable, str(TOOLS / "summarize-copilot.py"), "--out", str(task), "--model", MODEL],
        check=False,
    ).returncode
    summary = json.loads((task / "copilot-summary.json").read_text())
    editor_outcome = args.outcome or completion.get("outcome")
    outcome = {
        "task": args.task,
        "ui_outcome": editor_outcome,
        "ui_elapsed_s": args.ui_seconds if args.ui_seconds is not None else completion.get("ui_seconds"),
        "ui_elapsed_scope": "Time from submitting the prompt until chat finishes, timed in the editor",
        "observed_model_calls": summary["request_count"],
        "completed_model_calls": summary["valid_request_count"],
        "received_tool_result": any(row["tool_result_messages"] for row in summary["requests"]),
    }
    if args.task == "repair":
        workspace = workspace_path(args.state, out)
        edited = (workspace / "src/normalize.py").read_text()
        (task / "editor-fix.py").write_text(edited)
        coding = runpy.run_path(str(TOOLS / "benchmark-coding.py"))
        outcome["repair_validation"] = coding["check_fix"](edited)
        outcome["passed"] = outcome["repair_validation"]["passed"] and outcome["received_tool_result"]
    else:
        outcome["marker_correct"] = args.answer == MARKER if args.answer is not None else exact_text_match
        outcome["passed"] = outcome["marker_correct"] and outcome["received_tool_result"]
    outcome["passed"] = outcome["passed"] and editor_outcome == "completed" and summary_status == 0
    write_json(task / "outcome.json", outcome)
    print(json.dumps(outcome, indent=2))
    return 0 if outcome["passed"] else 1


def collect(args):
    outcomes = []
    for task in PROMPTS:
        directory = args.out / task
        if not (directory / "editor-completion.json").exists():
            continue
        capture(Namespace(state=args.state, out=args.out, task=task,
                          outcome=None, ui_seconds=None, answer=None))
        outcomes.append(json.loads((directory / "outcome.json").read_text()))
    write_json(args.out / "editor-results.json", outcomes)
    lines = [
        "# VS Code chat benchmark", "",
        "| Task | Outcome | Passed | Model calls | VS Code elapsed (s) |",
        "|---|---|---|---:|---:|",
    ]
    for row in outcomes:
        elapsed = row["ui_elapsed_s"]
        elapsed_text = "—" if elapsed is None else f"{elapsed:.2f}"
        lines.append(
            f"| {row['task']} | {row['ui_outcome']} | {row['passed']} | "
            f"{row['completed_model_calls']}/{row['observed_model_calls']} | {elapsed_text} |"
        )
    (args.out / "editor-results.md").write_text("\n".join(lines) + "\n")
    return 0 if len(outcomes) == len(PROMPTS) and all(row["passed"] for row in outcomes) else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", required=True, type=Path)
    sub = parser.add_subparsers(dest="command", required=True)
    installer = sub.add_parser("install")
    installer.add_argument("--target", type=Path)
    installer.add_argument("--agent-target", type=Path, default=Path.home() / "Library/Application Support/Code/User/prompts/local-muse.agent.md")
    installer.add_argument("--check", action="store_true")
    installer.set_defaults(function=install)
    setup = sub.add_parser("prepare")
    setup.add_argument("out", type=Path)
    setup.add_argument("--no-open", action="store_true")
    setup.set_defaults(function=open_fixture)
    automated = sub.add_parser("automate")
    automated.add_argument("out", type=Path)
    automated.set_defaults(function=automate)
    collection = sub.add_parser("collect")
    collection.add_argument("out", type=Path)
    collection.set_defaults(function=collect)
    for name, function in (("arm", arm), ("capture", capture)):
        phase = sub.add_parser(name)
        phase.add_argument("out", type=Path)
        phase.add_argument("task", choices=PROMPTS)
        phase.set_defaults(function=function)
        if name == "capture":
            phase.add_argument("--outcome", choices=("completed", "failed", "cancelled"))
            phase.add_argument("--answer", help="Observed single-line marker answer")
            phase.add_argument("--ui-seconds", type=float)
    args = parser.parse_args()
    return args.function(args) or 0


if __name__ == "__main__":
    raise SystemExit(main())
