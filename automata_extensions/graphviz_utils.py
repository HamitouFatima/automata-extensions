"""Small helpers shared by everything that draws with Graphviz."""

import shutil
import subprocess


def dot_escape(text: str) -> str:
    """Escape a text so that it can be put between double quotes in DOT."""
    return text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def run_graphviz(dot_text: str, output_format: str) -> bytes:
    """Run the Graphviz ``dot`` program on ``dot_text`` and return its output.

    Raises RuntimeError if Graphviz is not installed or fails.
    """
    executable = shutil.which("dot")
    if executable is None:
        raise RuntimeError(
            "Graphviz introuvable : installe Graphviz et vérifie que le programme "
            "'dot' est dans le PATH (redémarre le terminal après l'installation)."
        )
    result = subprocess.run(
        [executable, f"-T{output_format}"],
        input=dot_text.encode("utf-8"),
        capture_output=True,
        timeout=60,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.decode("utf-8", errors="replace"))
    return result.stdout
