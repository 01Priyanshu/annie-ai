"""Windows source-import regressions: explicit codecs and normalized line endings."""
import ast
import runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_migration_file_io_never_depends_on_the_windows_ansi_codec():
    for name in ('build_annie_orb_runtime.py', 'annie_orb_customization.py', 'package_annie_orb_source.py'):
        tree = ast.parse((ROOT / 'scripts' / name).read_text(encoding='utf-8'))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in {'read_text', 'write_text'}:
                assert any(kw.arg == 'encoding' for kw in node.keywords), (name, node.lineno)


def test_crlf_source_becomes_single_lines_and_keeps_copyright_notices():
    brand = runpy.run_path(str(ROOT / 'scripts/build_annie_orb_runtime.py'))['brand']
    assert brand('from ultron import Ultron\r\n\r\nCopyright 2026 Ultron Authors\r\n') == 'from annie import Annie\n\nCopyright 2026 Ultron Authors\n'
