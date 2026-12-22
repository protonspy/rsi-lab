"""A domain is a file that names problem sets. Nothing else in the lab knows the subject.

Every problem, whatever the domain, is "write a program that a hidden check accepts". A new domain
needs problem files in the common format (see verify.Problem) and a TOML file in `domains/`.
"""

import tomllib
from dataclasses import dataclass
from pathlib import Path

DATA = Path.home() / "data"
FOLDER = Path(__file__).resolve().parents[2] / "domains"


@dataclass(frozen=True)
class Domain:
    name: str
    train: Path
    dev: Path
    """Steers the loop; read freely."""
    sealed: Path
    """Proves the gain; only `rsilab.promote` reads it."""
    canary: Path
    """Impossible problems; a pass means the check was gamed."""
    regression: dict[str, Path]
    """Other abilities that must not get worse."""
    known: Path | None = None
    """New cases of the training families. Watched by the loop, never proof of a gain."""


def load(name: str) -> Domain:
    with open(FOLDER / f"{name}.toml", "rb") as f:
        raw = tomllib.load(f)
    paths = {k: DATA / raw[k] for k in ("train", "dev", "sealed", "canary")}
    regression = {Path(x).stem: DATA / x for x in raw["regression"]}
    if "known" in raw:
        paths["known"] = DATA / raw["known"]
    if len({*paths.values(), *regression.values()}) != len(paths) + len(regression):
        raise ValueError(f"{name}: two roles share one file")
    return Domain(name=name, **paths, regression=regression)
