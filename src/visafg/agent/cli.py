"""Agent command line: enroll, run, status, heartbeat (T5.1–T5.2)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from visafg.agent.client import AgentClient, AgentClientError
from visafg.agent.identity import (
    default_state_dir,
    load_identity,
    save_identity,
)
from visafg.agent.runner import run_agent
from visafg.common.config import AgentSettings, ConfigError


def _settings(args: argparse.Namespace) -> AgentSettings:
    state_dir = Path(args.state_dir) if args.state_dir else default_state_dir()
    return AgentSettings(state_dir=state_dir)


def _capabilities(raw: str | None) -> dict | None:
    if not raw:
        return None
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ConfigError(f"--capabilities must be valid JSON: {exc.msg}") from None
    if not isinstance(value, dict):
        raise ConfigError("--capabilities must be a JSON object.")
    return value


def _cmd_enroll(args: argparse.Namespace) -> int:
    settings = _settings(args)
    with AgentClient(args.backend_url) as client:
        identity = client.enroll(args.code, args.name, _capabilities(args.capabilities))
    save_identity(settings, identity)
    print(f"Enrolled agent {identity.agent_id} with {identity.backend_url}.")
    return 0


def _cmd_run(args: argparse.Namespace) -> int:
    settings = _settings(args)
    identity = load_identity(settings)
    client = AgentClient(identity.backend_url, identity.token)
    if args.once:
        try:
            client.heartbeat("running")
            client.heartbeat("stopping")
        finally:
            client.close()
        print("Heartbeat sent.")
        return 0
    run_agent(settings, client)
    return 0


def _cmd_status(args: argparse.Namespace) -> int:
    identity = load_identity(_settings(args))
    print(json.dumps({"backend_url": identity.backend_url, "agent_id": identity.agent_id}))
    return 0


def _cmd_uninstall(args: argparse.Namespace) -> int:
    """Remove the local agent identity file, effectively uninstalling the agent."""
    from pathlib import Path

    settings = _settings(args)
    identity_path = settings.state_dir / "identity.bin"
    browser_profile_dir = settings.state_dir / "browser_profile"

    errors = []
    if identity_path.exists():
        identity_path.unlink()
        print(f"Removed identity file: {identity_path}")
    else:
        print("No identity file found (agent not enrolled).")

    # Optionally clean up browser profile
    if args.clean_browser_profile and browser_profile_dir.exists():
        import shutil

        shutil.rmtree(browser_profile_dir)
        print(f"Removed browser profile: {browser_profile_dir}")

    # Clean up state directory if empty
    if settings.state_dir.exists():
        try:
            settings.state_dir.rmdir()
            print(f"Removed state directory: {settings.state_dir}")
        except OSError:
            # Directory not empty or other error
            pass

    print("Agent uninstalled successfully.")
    return 0


def _cmd_heartbeat(args: argparse.Namespace) -> int:
    identity = load_identity(_settings(args))
    with AgentClient(identity.backend_url, identity.token) as client:
        client.heartbeat(args.state)
    print("Heartbeat sent.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="visafg-agent")
    parser.add_argument("--state-dir", help="Override the protected agent state directory.")
    sub = parser.add_subparsers(dest="command", required=True)

    enroll = sub.add_parser("enroll", help="Exchange an enrollment code for an agent token.")
    enroll.add_argument("--backend-url", required=True)
    enroll.add_argument("--code", required=True)
    enroll.add_argument("--name", required=True)
    enroll.add_argument("--capabilities", help="JSON object describing local capabilities.")
    enroll.set_defaults(func=_cmd_enroll)

    run = sub.add_parser("run", help="Start the agent heartbeat loop.")
    run.add_argument("--once", action="store_true", help="Send one heartbeat and exit.")
    run.set_defaults(func=_cmd_run)

    status = sub.add_parser("status", help="Show the enrolled agent id and backend.")
    status.set_defaults(func=_cmd_status)

    heartbeat = sub.add_parser("heartbeat", help="Send one heartbeat.")
    heartbeat.add_argument("--state", default="running", choices=["starting", "running", "stopping"])
    heartbeat.set_defaults(func=_cmd_heartbeat)

    uninstall = sub.add_parser("uninstall", help="Remove the local agent identity file.")
    uninstall.add_argument(
        "--clean-browser-profile", action="store_true", help="Also remove the browser profile directory."
    )
    uninstall.set_defaults(func=_cmd_uninstall)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except ConfigError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2
    except AgentClientError as exc:
        print(f"Backend error: {exc.code} ({exc.status_code})", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
