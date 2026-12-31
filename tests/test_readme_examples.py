"""Plain-English attack case: copying a README example must not send anything to a server the reader does not run."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_readme_remote_examples_use_a_placeholder_host():
    # Copy the README's remote config as written. It must not name a real hosted server.
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    hosted = re.findall(r"https://[a-z0-9.-]+\.(?:onrender\.com|run\.app|fly\.dev|railway\.app)\S*", text)
    assert hosted == [], f"README points at a fixed hosted server: {hosted}"
    assert "YOUR-SERVICE-HOST" in text
