"""Backend command line: key generation, owner creation, migrations, serve."""
from __future__ import annotations

import argparse
import getpass
import sys

from visafg.common import crypto
from visafg.common.config import REPO_ROOT, ConfigError, Settings


def _cmd_gen_key(_args: argparse.Namespace) -> int:
    print(crypto.generate_data_key())
    return 0


def _cmd_create_owner(args: argparse.Namespace) -> int:
    from visafg.backend.auth import create_owner
    from visafg.backend.db import make_engine, make_session_factory
    from visafg.common.errors import ApiError

    settings = Settings.from_env()
    password = args.password
    if not password:
        password = getpass.getpass("Owner password: ")
        confirmation = getpass.getpass("Repeat password: ")
        if password != confirmation:
            print("Passwords do not match.", file=sys.stderr)
            return 2
    engine = make_engine(settings.database_url)
    factory = make_session_factory(engine)
    try:
        with factory() as session:
            operator = create_owner(session, args.username, password, args.display_name)
            session.commit()
            print(f"Created owner '{operator.username}' ({operator.id}).")
    except ApiError as exc:
        print(f"{exc.code}: {exc.message}", file=sys.stderr)
        return 1
    return 0


def _cmd_migrate(args: argparse.Namespace) -> int:
    from alembic.config import Config

    from alembic import command

    config = Config(str(REPO_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(REPO_ROOT / "alembic"))
    if args.database_url:
        config.set_main_option("sqlalchemy.url", args.database_url)
    command.upgrade(config, "head")
    return 0


def _cmd_serve(args: argparse.Namespace) -> int:
    import uvicorn

    from visafg.backend.api.app import create_app

    settings = Settings.from_env()
    app = create_app(settings)
    uvicorn.run(app, host=args.host, port=args.port)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="visafg-backend")
    sub = parser.add_subparsers(dest="command", required=True)

    gen_key = sub.add_parser("gen-key", help="Print a new base64 data-encryption key.")
    gen_key.set_defaults(func=_cmd_gen_key)

    owner = sub.add_parser("create-owner", help="Create the owner account.")
    owner.add_argument("--username", required=True)
    owner.add_argument("--display-name")
    owner.add_argument("--password", help="Prefer the interactive prompt; this is for automation.")
    owner.set_defaults(func=_cmd_create_owner)

    migrate = sub.add_parser("migrate", help="Apply database migrations.")
    migrate.add_argument("--database-url")
    migrate.set_defaults(func=_cmd_migrate)

    serve = sub.add_parser("serve", help="Run the backend with Uvicorn.")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    serve.set_defaults(func=_cmd_serve)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except ConfigError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
