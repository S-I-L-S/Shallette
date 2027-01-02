"""Exercise the real Rust ABI against a simple independent reference."""
import ctypes as c
from pathlib import Path
import random

word = c.c_uint32
select = c.CDLL(str(Path(__file__).resolve().parents[1] / "build/libselect.so")).shallette_select_tabs
select.argtypes = [c.POINTER(word), word, c.POINTER(word)]
select.restype = word


def result(words):
    src = (word * len(words))(*words)
    output = (word * len(words))()
    count = select(src, len(src), output)
    assert count <= len(src)
    return output[:count]


def reference(words):
    groups = {}
    for i, word in enumerate(words):
        groups.setdefault(word // 4, []).append(i)
    return [max(indices, key=lambda i: (bool(words[i] & 2), bool(words[i] & 1),
                                        i if words[i] & 1 else -i))
            for indices in groups.values()]


if __name__ == "__main__":
    rng = random.Random(91)
    for _ in range(1200):
        count = 0
        words = []
        for i in range(rng.randrange(300)):
            slot = rng.randrange(count + 1)
            count = max(count, slot + 1)
            words.append(slot * 4 + rng.randrange(4))
        assert result(words) == reference(words)
    assert result([0, 0xffffffff]) == []
    assert result([2, 3] * 50000) == [99999]
    assert select(None, 2, None) == 0
    assert select(None, 2**30, None) == 0
    print("PASS 1,200 generated sessions, invalid input and 100,000 snapshots")
