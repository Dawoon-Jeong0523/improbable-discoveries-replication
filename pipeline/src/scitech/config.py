"""Where the inputs and outputs of the pipeline are.

The scripts of ``src/training`` and ``src/scoring`` resolve every input and output with :func:`external`, which reads
``paths.local.yaml`` in the pipeline folder (or the file named by the environment variable ``SCITECH_PATHS``).
``paths.example.yaml`` lists every key and the expected layout.
"""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]                # the pipeline folder


def paths_file() -> Path:
    """The YAML file that maps the keys to local paths."""
    return Path(os.environ.get("SCITECH_PATHS", ROOT / "paths.local.yaml"))


@lru_cache(maxsize=1)
def _paths() -> dict:
    f = paths_file()
    if not f.is_file():
        return {}
    import yaml

    return yaml.safe_load(f.read_text()) or {}


def external(key: str, must_exist: bool = True) -> Path:
    """Path of an input or output, e.g. ``external("models.checkpoints_root")``.

    Keys are dotted paths into ``paths.local.yaml``. Raises ``KeyError`` when the key is not set and
    ``FileNotFoundError`` when ``must_exist`` and the path is missing.
    """
    node = _paths()
    for part in key.split("."):
        if not isinstance(node, dict) or part not in node or node[part] in (None, ""):
            raise KeyError(
                f"'{key}' is not configured in {paths_file()} "
                f"(copy paths.example.yaml to paths.local.yaml and fill it in)"
            )
        node = node[part]
    path = Path(os.path.expandvars(str(node))).expanduser()
    if must_exist and not path.exists():
        raise FileNotFoundError(f"'{key}' -> {path} does not exist")
    return path
