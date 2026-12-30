"""Compatibility alias: organiseMyProjects was renamed to myProjects in 0.11.

Old imports resolve to the same module objects as the new ones, so logging state
and monkeypatches are shared rather than duplicated. ``logUtils.sh`` beside this
file serves scripts that locate the package directory without importing it.
It is a real copy, not a symlink, because some checkouts disable symlinks; a
test keeps it identical to the canonical file.
Remove this package once no consumer uses the former name.

The distribution name stays ``myProjects``. A dependency that still requires
the former name has to be changed to ``myProjects``; this alias does not
satisfy that dependency.
"""

import importlib
import importlib.util
import sys
from importlib.abc import Loader, MetaPathFinder
from importlib.machinery import ModuleSpec
from pathlib import Path
from types import CodeType, ModuleType
from typing import Sequence

FORMER = "organiseMyProjects"
CURRENT = "myProjects"


class _AliasLoader(Loader):
    """Hand back the renamed module instead of executing a second copy."""

    def __init__(self, target: ModuleSpec) -> None:
        self.target = target

    def create_module(self, spec: ModuleSpec) -> ModuleType:
        return importlib.import_module(self.target.name)

    def exec_module(self, module: ModuleType) -> None:
        # The import system has just stamped the alias spec on the shared module.
        module.__spec__ = self.target
        module.__loader__ = self.target.loader
        module.__name__ = self.target.name

    def get_code(self, fullname: str) -> CodeType | None:
        """Support ``python -m organiseMyProjects.<command>``."""
        loader = self.target.loader
        if loader is None or not hasattr(loader, "get_code"):
            return None
        return loader.get_code(self.target.name)


class _AliasFinder(MetaPathFinder):
    """Resolve every former submodule name to its renamed counterpart."""

    def find_spec(
        self,
        fullname: str,
        path: Sequence[str] | None = None,
        target: ModuleType | None = None,
    ) -> ModuleSpec | None:
        if not fullname.startswith(FORMER + "."):
            return None
        renamed = importlib.util.find_spec(CURRENT + fullname[len(FORMER) :])
        if renamed is None:
            return None
        spec = ModuleSpec(fullname, _AliasLoader(renamed), origin=renamed.origin)
        spec.submodule_search_locations = renamed.submodule_search_locations
        return spec


if importlib.util.find_spec(CURRENT) is None:
    # Editable installs made before the rename only map the former name; the
    # renamed package sits beside this one in the same checkout.
    sys.path.append(str(Path(__file__).resolve().parent.parent))

if not any(type(finder).__name__ == "_AliasFinder" for finder in sys.meta_path):
    sys.meta_path.insert(0, _AliasFinder())
sys.modules[__name__] = importlib.import_module(CURRENT)
