import shlex
from pathlib import Path

from typer.main import get_command
from typer.testing import CliRunner

from brow.cli import app

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "website/src/content/docs"
HOME = SITE / "index.mdx"


def examples(path):
    lines = iter(enumerate(path.read_text(encoding="utf-8").splitlines(), 1))
    shell = False
    fence = None
    for number, line in lines:
        text = line.strip()
        if fence:
            if text == fence:
                fence = None
            elif shell and text.split(maxsplit=1)[:1] == ["brow"]:
                while text.endswith("\\"):
                    _, continuation = next(lines)
                    text = text[:-1] + continuation.strip()
                try:
                    args = shlex.split(text, comments=True)
                except ValueError as error:
                    raise ValueError(f"{path}:{number}: {error}") from error
                if "|" in args:
                    args = args[: args.index("|")]
                yield number, args[1:]
        elif text.startswith(("```", "~~~")):
            fence = text[:3]
            shell = text[3:].strip() in {"bash", "sh", "shell"}
    assert not fence, f"{path}: unclosed code block"


def parse(command, args):
    # Walk the groups, then parse the leaf. Never dispatch to the browser or daemon.
    name = "brow"
    while hasattr(command, "commands"):
        name, *args = args
        command = command.commands[name]
    with command.make_context(name, args) as ctx:
        assert not ctx.args


def test_documented_commands():
    cli = get_command(app)
    files = [ROOT / "DEVELOPERS.md", ROOT / "skills/brow/SKILL.md"]
    files.extend(sorted(p for p in SITE.rglob("*") if p.suffix in {".md", ".mdx"}))
    failures = []
    setup = False
    for path in files:
        for line, args in examples(path):
            if args == ["--help"]:
                assert CliRunner().invoke(app, ["--help"]).exit_code == 0
                continue
            if path == HOME and args == ["setup"]:
                setup = True
            try:
                parse(cli, args)
            except Exception as error:
                failures.append(f"{path.relative_to(ROOT)}:{line}: {error}")
    assert not failures, "\n".join(failures)
    assert setup, "Show brow setup in the website install instructions"
