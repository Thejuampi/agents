"""Read the personal Discount Screener guide only in a matching Git checkout."""
from pathlib import Path
import subprocess as sp
import sys

GIT = r"C:\Program Files\Git\cmd\git.exe"
COMMON = Path("G:/dev/repos/discount_screener/.git")
GUIDE = Path(__file__).resolve().parents[1] / "SKILL.md"


def origin_pattern():
    # Git uses POSIX ERE. Match the complete repository path, ignoring case.
    def folded(text):
        return "".join(f"[{c.lower()}{c.upper()}]" if c.isalpha() else c for c in text)
    host = folded(r"github\.com")
    repo = folded("Thejuampi/discount_screener")
    suffix = folded(r"\.git")
    return (rf"^(({folded('https?')}|{folded('git')}|{folded('ssh')})://([^/@]+@)?{host}(:[0-9]+)?/|git@{host}:)"
            rf"{repo}({suffix})?/?$")


def matches():
    def git(*args, output=sp.DEVNULL):
        return sp.run([GIT, "--no-optional-locks", *args], stdin=sp.DEVNULL,
                      stdout=output, stderr=sp.DEVNULL, creationflags=sp.CREATE_NO_WINDOW)
    common = git("rev-parse", "--path-format=absolute", "--git-common-dir", output=sp.PIPE)
    if common.returncode:
        return False
    if Path(common.stdout.decode("utf-8").strip()).resolve() == COMMON.resolve():
        return True
    # Let Git match internally. No remote URL is returned to the caller.
    return git("config", "--local", "--name-only", "--get-regexp",
               r"^remote\.origin\.url$", origin_pattern()).returncode == 0


if __name__ == "__main__" and matches():
    sys.stdout.buffer.write(GUIDE.read_bytes())
