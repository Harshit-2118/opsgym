"""The README quickstart is examples/python/quickstart.py, and its output matches."""

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def block(text, name):
    m = re.search(rf"<!-- {name}:start -->\s*```[a-z]*\n(.*?)```\s*<!-- {name}:end -->", text, re.DOTALL)
    assert m, f"README has no {name} block"
    return m.group(1)


def test_readme_quickstart_matches_example_and_output():
    readme = (ROOT / "README.md").read_text()
    example = ROOT / "examples" / "python" / "quickstart.py"
    assert block(readme, "quickstart") == example.read_text()
    out = subprocess.run([sys.executable, str(example)], capture_output=True, text=True, check=True).stdout
    assert out == block(readme, "quickstart-output")
