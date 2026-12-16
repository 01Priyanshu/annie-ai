"""Detached Annie windows must not force her model onto the CPU."""
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

from annie_core import gpuguard


class ProcessError(Exception):
    pass


class Process:
    def __init__(self, pid, *, module=None, cwd=None, children=(), parent=None):
        self.pid = pid
        self.info = {"name": "pythonw.exe", "cmdline": ["pythonw.exe", "-m", module] if module else []}
        self._cwd, self._children, self._parent = cwd, children, parent

    def cwd(self):
        if isinstance(self._cwd, Exception):
            raise self._cwd
        return str(self._cwd)

    def children(self, recursive=False):
        return [SimpleNamespace(pid=pid) for pid in self._children]

    def parent(self):
        return self._parent

    def name(self):
        return self.info["name"]


@pytest.mark.parametrize("module", ["annie.app", "annie.avatar", "annie_core.app", "annie_core.avatar"])
def test_detached_renderer_excluded_but_other_webviews_still_count(module, tmp_path, monkeypatch):
    root = Path(gpuguard.__file__).resolve().parent.parent
    launcher = Process(2)
    backend = Process(1, children=(3,), parent=launcher)
    app = Process(10, module=module, cwd=root, children=(20,))
    other_checkout = Process(40, module=module, cwd=tmp_path, children=(41,))
    training = Process(50, module="training", cwd=root, children=(51,))
    inaccessible = Process(60, module=module, cwd=ProcessError("access denied"))
    unrelated_webview = SimpleNamespace(pid=80, info={"name": "msedgewebview2.exe", "cmdline": []})
    fake = SimpleNamespace(Process=lambda: backend, Error=ProcessError,
                           process_iter=lambda attrs: iter([inaccessible, app, other_checkout, training, unrelated_webview]))
    monkeypatch.setitem(sys.modules, "psutil", fake)

    own = gpuguard.own_pids()
    assert own == {1, 2, 3, 10, 20}
    mb = 2**20
    names = {20: "msedgewebview2.exe", 80: "msedgewebview2.exe"}
    usage = gpuguard.summarise({20: 223 * mb}, {20: 55}, names, own)
    guard = gpuguard.GpuGuard()
    guard.check(usage)
    guard.check(usage)
    assert not guard.busy

    usage = gpuguard.summarise({20: 223 * mb, 80: 1800 * mb}, {20: 55, 80: 10}, names, own)
    assert usage.mb == 1800
    assert usage.util == 10
    guard.check(usage)
    guard.check(usage)
    assert guard.busy
