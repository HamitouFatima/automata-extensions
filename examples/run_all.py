"""Lance tous les exemples l'un après l'autre (arrêt à la première erreur).

Lancer :  python examples/run_all.py
"""

import subprocess
import sys
from pathlib import Path

DOSSIER = Path(__file__).resolve().parent

for script in sorted(DOSSIER.glob("0*.py")) + [DOSSIER / "demo_automate.py"]:
    print(f"\n######## {script.name}")
    subprocess.run([sys.executable, str(script)], check=True)
print("\nTous les exemples se sont exécutés sans erreur.")
