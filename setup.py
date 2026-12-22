"""Build the package and include the canonical managed guidance in wheels."""

import runpy
import shutil
from pathlib import Path

from setuptools import setup
from setuptools.command.build_py import build_py


class ManagedBuild(build_py):
    """Copy canonical resources into the wheel without duplicating source files."""

    def run(self):
        super().run()
        root = Path(__file__).resolve().parent
        inventory = runpy.run_path(
            str(root / "organiseMyProjects" / "managedSources.py")
        )["MANAGED_SOURCES"]
        for source, _target in inventory:
            destination = (
                Path(self.build_lib) / "organiseMyProjects" / "_managed" / source
            )
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(root / source, destination)


setup(cmdclass={"build_py": ManagedBuild})
