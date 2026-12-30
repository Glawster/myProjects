"""Build the package and include the canonical managed guidance in wheels."""

import runpy
import shutil
from pathlib import Path

from setuptools import setup
from setuptools.command.build_py import build_py

ROOT = Path(__file__).resolve().parent


def cleanStaleBuild(root: Path = ROOT) -> None:
    """Remove a leftover build tree before discovery can package it."""
    stale = root / "build"
    if stale.is_dir():
        shutil.rmtree(stale)


class ManagedBuild(build_py):
    """Copy canonical resources into the wheel without duplicating source files."""

    def run(self):
        # The module-level clean runs before discovery. This second clean
        # drops anything an earlier command wrote into build/ during this run.
        cleanStaleBuild()
        super().run()
        root = ROOT
        module = runpy.run_path(str(root / "myProjects" / "managedSources.py"))
        inventory = list(module["MANAGED_SOURCES"]) + list(module["FORMAT_SOURCES"])
        for source, _target in inventory:
            destination = Path(self.build_lib) / "myProjects" / "_managed" / source
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(root / source, destination)


cleanStaleBuild()
setup(cmdclass={"build_py": ManagedBuild})
