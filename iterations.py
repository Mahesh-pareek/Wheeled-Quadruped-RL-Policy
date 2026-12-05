"""The old name of initial_iterations/. Saved params/env.yaml files and the code itself name these modules
`iterations.<folder>.<module>` (for example iterations.it9_straight.rewards.heading_hold_long); this file makes every
such import load initial_iterations.<folder>.<module>, the same module object, so recorded settings load unchanged."""
import importlib
import importlib.abc
import importlib.util
import sys

import initial_iterations as _pkg


class _Alias(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    def find_spec(self, name, path=None, target=None):
        if name.startswith("iterations."):
            return importlib.util.spec_from_loader(name, self)
        return None

    def create_module(self, spec):
        return importlib.import_module("initial_iterations" + spec.name[len("iterations"):])

    def exec_module(self, module):
        pass


if not any(isinstance(f, _Alias) for f in sys.meta_path):
    sys.meta_path.insert(0, _Alias())
sys.modules[__name__] = _pkg
