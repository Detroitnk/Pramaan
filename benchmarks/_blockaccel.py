import sys, importlib.abc, importlib.machinery
class _Block(importlib.abc.MetaPathFinder):
    def find_spec(self, name, path, target=None):
        if name == "_rl_accel":
            raise ImportError("blocked for equivalence test")
        return None
sys.meta_path.insert(0, _Block())
