import pickle, sys
OK = {("numpy", "dtype"), ("numpy.core.multiarray", "_reconstruct"), ("numpy.core.multiarray", "scalar"),
      ("numpy", "ndarray"), ("builtins", "slice"), ("pandas.core.frame", "DataFrame"),
      ("pandas.core.indexes.base", "_new_Index"), ("pandas.core.indexes.base", "Index"),
      ("pandas.core.indexes.range", "RangeIndex"), ("pandas.core.internals.managers", "BlockManager"),
      ("numpy._core.multiarray", "_reconstruct"), ("numpy._core.multiarray", "scalar")}
class R(pickle.Unpickler):
    def find_class(self, m, n):
        if (m, n) not in OK: raise pickle.UnpicklingError(f"blocked {m}.{n}")
        return super().find_class(m, n)
def load(p): return R(open(p, "rb")).load()
