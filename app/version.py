import sys
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=1)
def get_version() -> str:
    """Return the single source of truth application version.
    
    1. Fast path: Returns the generated __version__ from compiled builds.
    2. Fallback: Reads dynamically from pyproject.toml in dev environments.
    """
    try:
        from app._version import __version__
        return __version__
    except ImportError:
        pass

    import tomllib
    
    # In uncompiled environments, the root is two directories up: folderhash-desktop
    pyproject_path = Path(__file__).resolve().parent.parent / "pyproject.toml"
    with open(pyproject_path, "rb") as f:
        return tomllib.load(f)["project"]["version"]
