"""Petit utilitaire partagé par les exemples (affichage et dossier de sortie)."""

from pathlib import Path

#: Les fichiers produits par les exemples sont écrits ici (dossier ignoré par git).
OUTPUT = Path(__file__).resolve().parent / "output"
OUTPUT.mkdir(exist_ok=True)


def show(title, value):
    """Affiche ``titre : valeur`` ; les ensembles sont triés pour un résultat reproductible."""
    print(f"{title:<40} {fmt(value)}")


def fmt(value):
    if isinstance(value, (set, frozenset)):
        return "{" + ", ".join(sorted(fmt(v) for v in value)) + "}"
    if isinstance(value, tuple):
        return "(" + ", ".join(fmt(v) for v in value) + ")"
    return str(value)
