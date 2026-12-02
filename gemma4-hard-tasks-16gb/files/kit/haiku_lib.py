"""The one place that calls the Claude Code CLI for Haiku. The prompt goes in on STDIN (UTF-8), never on the command line (Windows
limits a command line to about 32,767 characters, and a tower-defence step can be longer). Prints nothing, returns the parsed json."""
import glob, json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

MODEL = "claude-haiku-5-5"


def find_claude(explicit=None):
    """explicit path, else the newest VS Code extension native binary (as trial/llm_ladder/run_haiku.py), else claude on PATH. Never printed."""
    if explicit: return explicit
    found = glob.glob(os.path.expanduser(r"~\.vscode\extensions\anthropic.claude-code-*\resources\native-binary\claude.exe"))
    ver = lambda p: tuple(int(x) for x in re.findall(r"claude-code-(\d+)\.(\d+)\.(\d+)", p)[0]) if re.findall(r"claude-code-(\d+)\.(\d+)\.(\d+)", p) else (0, 0, 0)
    if found: return sorted(found, key=ver)[-1]
    return shutil.which("claude")


def neutral_dir():
    """an empty folder with a neutral name on E:, falling back to the temp folder; the model never sees this path"""
    for base in (os.environ.get("KIT_NEUTRAL_BASE") or "<path>", tempfile.gettempdir()):
        d = Path(base) / "work_empty"
        try:
            d.mkdir(exist_ok=True)
            if not any(d.iterdir()): return d
            for x in d.iterdir():   # leftovers would be project text: clear them
                shutil.rmtree(x, ignore_errors=True) if x.is_dir() else x.unlink()
            return d
        except Exception:
            continue
    return Path(tempfile.mkdtemp())


def call(prompt, system, exe, cwd, reply_cap, budget_usd):
    exe_cmd = [sys.executable, exe] if str(exe).endswith(".py") else [exe]     # .py = the offline test stub
    env = dict(os.environ, CLAUDE_CODE_DISABLE_THINKING="1", MAX_THINKING_TOKENS="0", CLAUDE_CODE_MAX_OUTPUT_TOKENS=str(reply_cap),
               CLAUDE_CODE_DISABLE_CLAUDE_MDS="1", CLAUDE_CODE_DISABLE_AUTO_MEMORY="1")
    cmd = exe_cmd + ["-p", "--model", MODEL, "--tools", "", "--system-prompt", system, "--setting-sources", "", "--disable-slash-commands",
                     "--strict-mcp-config", "--no-session-persistence", "--output-format", "json", "--max-budget-usd", "%.2f" % budget_usd]
    r = subprocess.run(cmd, input=prompt.encode("utf-8"), capture_output=True, cwd=str(cwd), env=env, timeout=3600)
    out = r.stdout.decode("utf-8", errors="replace")
    try: j = json.loads(out)
    except Exception: j = None
    return j, r.returncode
