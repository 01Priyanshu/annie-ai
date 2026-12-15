"""Check branding changes without inventing authorship or touching private files."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("branding_migration", ROOT / "scripts/prepare_annie_branding.py")
migration = importlib.util.module_from_spec(spec)
spec.loader.exec_module(migration)


def test_runtime_names_and_imports_change_together():
    original = 'from sanae.config import ROOT\nTITLE = "Sanae"\nENV = "SANAE_LAB"\n'
    assert migration.rewrite_text("sanae/app.py", original) == 'from annie_core.config import ROOT\nTITLE = "Annie"\nENV = "ANNIE_LAB"\n'
    assert migration.operational_name("sanae/avatar/Sanae.ts") == "annie_core/avatar/Annie.ts"


def test_ownership_and_negative_branding_checks_are_preserved():
    source = '# Copyright 2026 Manas Khare. Sanae engine.\nassert "Sanae" not in title\nTITLE = "Sanae"\n'
    result = migration.rewrite_text("module.py", source)
    assert result.startswith('# Copyright 2026 Manas Khare. Sanae engine.\n')
    assert 'assert "Sanae" not in title' in result
    assert 'TITLE = "Annie"' in result


def test_database_and_acted_voice_paths_remain_compatible():
    source = 'db: data/sanae.db\nvoice_dir: models/voice/sanae\nfile: logs/sanae.log\n'
    result = migration.rewrite_text("config.yaml", source)
    assert "data/sanae.db" in result
    assert "models/voice/sanae" in result
    assert "logs/annie.log" in result


def test_vault_crypto_identifiers_are_not_renamed_with_the_window():
    source = 'HELLO_NAME = "Sanae vault"\nCHALLENGE = b"sanae-vault-unlock-v1"\nkek = derive(b"sanae-vault-kek")\nroot.title("Sanae vault")\n'
    result = migration.rewrite_text("sanae/vault.py", source)
    assert 'HELLO_NAME = "Sanae vault"' in result
    assert 'b"sanae-vault-unlock-v1"' in result
    assert 'b"sanae-vault-kek"' in result
    assert 'root.title("Annie vault")' in result


def test_saved_credential_prefix_and_targets_stay_compatible():
    source = 'PREFIX = "Sanae/"\nexpected = "Sanae/gmail.password"\nTITLE = "Sanae settings"\n'
    result = migration.rewrite_text("sanae/credstore.py", source)
    assert 'PREFIX = "Sanae/"' in result
    assert 'expected = "Sanae/gmail.password"' in result
    assert 'TITLE = "Annie settings"' in result


def test_personal_defaults_change_without_replacing_author_notices():
    source = 'user_name: Manas\n# Copyright 2026 Manas Khare\n'
    result = migration.rewrite_text("config.yaml", source)
    assert "user_name: Priyanshu" in result
    assert "Copyright 2026 Manas Khare" in result


def test_readme_gives_accurate_maintainer_credit():
    result = migration.rewrite_text("README.md", "# Hey Annie\n\nLocal companion.\n")
    assert "Maintained by **Priyanshu Patra**" in result
    assert "from scratch" not in result
    assert "without help" not in result


def fixture_repo(tmp_path, monkeypatch, origin="https://github.com/01Priyanshu/hey-annie-full.git"):
    files = {
        "LICENSE": b"Copyright 2026 Manas Khare. All rights reserved.\n",
        "CREDITS.md": b"Original author: Manas Khare\nThe underlying implementation package retains its original technical namespace.\n",
        "sanae/__init__.py": b'TITLE = "Sanae"\n',
        "annie/__main__.py": b"from sanae.main import main\n",
    }
    for name, data in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    def fake_git(root, *args):
        if args == ("rev-parse", "--show-toplevel"):
            return str(tmp_path).encode()
        if args == ("remote", "get-url", "origin"):
            return origin.encode()
        if args == ("ls-files", "-z"):
            return b"\0".join(name.encode() for name in files) + b"\0"
        raise AssertionError(args)
    monkeypatch.setattr(migration, "git", fake_git)
    return files


def test_dry_run_changes_no_files(tmp_path, monkeypatch):
    files = fixture_repo(tmp_path, monkeypatch)
    report = migration.prepare(tmp_path, apply=False)
    assert report["files_renamed"] == 1
    assert not (tmp_path / "annie_core").exists()
    assert all((tmp_path / name).read_bytes() == data for name, data in files.items())


def test_apply_updates_tracked_code_and_keeps_private_data_and_notices(tmp_path, monkeypatch):
    files = fixture_repo(tmp_path, monkeypatch)
    private = tmp_path / "personal.yaml"
    private.write_bytes(b"private voice and settings\n")
    migration.prepare(tmp_path, apply=True)
    assert not (tmp_path / "sanae/__init__.py").exists()
    assert (tmp_path / "annie_core/__init__.py").read_text() == 'TITLE = "Annie"\n'
    assert (tmp_path / "annie/__main__.py").read_text() == "from annie_core.main import main\n"
    assert (tmp_path / "LICENSE").read_bytes() == files["LICENSE"]
    assert "Manas Khare" in (tmp_path / "CREDITS.md").read_text()
    assert private.read_bytes() == b"private voice and settings\n"


def test_original_authors_repository_is_out_of_scope(tmp_path, monkeypatch):
    files = fixture_repo(tmp_path, monkeypatch, "https://github.com/ManasKhare3005/hey-sanae.git")
    with pytest.raises(ValueError, match="restricted to 01Priyanshu"):
        migration.prepare(tmp_path, apply=True)
    assert all((tmp_path / name).read_bytes() == data for name, data in files.items())


def test_existing_rename_destination_is_not_overwritten(tmp_path, monkeypatch):
    files = fixture_repo(tmp_path, monkeypatch)
    target = tmp_path / "annie_core/__init__.py"
    target.parent.mkdir()
    target.write_bytes(b"unrelated existing file")
    with pytest.raises(ValueError, match="destination already exists"):
        migration.prepare(tmp_path, apply=True)
    assert target.read_bytes() == b"unrelated existing file"
    assert (tmp_path / "sanae/__init__.py").read_bytes() == files["sanae/__init__.py"]


def test_spoken_names_headers_and_python_namespaces_remain_distinct():
    source = 'from sanae import listen\npattern = r"(?:sanae|max)"\nheader = "x-sanae-device"\nmodule = "sanae.main"\nfile = "hey_sanae.onnx"\nword = {"sanae": 1}\n'
    result = migration.rewrite_text("sanae/app.py", source)
    assert 'from annie_core import listen' in result
    assert 'r"(?:annie|max)"' in result
    assert '"x-annie-device"' in result
    assert '"annie_core.main"' in result
    assert '"hey_annie.onnx"' in result
    assert '{"annie": 1}' in result


def test_split_database_paths_and_old_backup_names_remain_usable():
    source = 'db = root / "data" / "sanae.db"\narchive = "sanae-2026-10-27.zip"\n'
    assert migration.rewrite_text("module.py", source) == source


def test_unrelated_negative_assertion_does_not_freeze_brand_name():
    source = 'assert {"Sanae"} <= set(names) and "notes" not in names\n'
    assert '"Annie"' in migration.rewrite_text("tests/test_projects.py", source)

def test_existing_public_launchers_do_not_collide_or_recurse():
    assert migration.operational_name("sanae.bat") == "annie_core.bat"
    assert migration.operational_name("start_sanae.bat") == "start_annie_core.bat"
    assert migration.runtime_text("call sanae.bat") == "call annie_core.bat"
    assert migration.operational_name("annie.bat") == "annie.bat"

def test_python_paths_and_development_branches_use_distinct_names():
    assert migration.runtime_text('"sanae/app/starting.html"') == '"annie_core/app/starting.html"'
    assert migration.runtime_text('"com/sanae/Main.kt"') == '"com/annie/Main.kt"'
    assert migration.runtime_text('"C:/My Projects/sanae/sandbox.py"') == '"C:/My Projects/annie_core/sandbox.py"'
    assert migration.runtime_text('branch.startswith("sanae/")') == 'branch.startswith("annie/")'


def test_archive_globs_and_prefixes_remain_compatible():
    source = 'files = root.glob("sanae-????-??-??.zip")\nday = name.removeprefix("sanae-")\n'
    assert migration.rewrite_text("sanae/backup.py", source) == source
    source = '        return Path(od) / "Sanae Backups"\n'
    result = migration.rewrite_text("sanae/backup.py", source)
    assert 'legacy.exists()' in result and '"Sanae Backups"' in result and '"Annie Backups"' in result

def test_frontend_variable_declarations_and_members_keep_the_same_name():
    source = 'const sanae = useSanae();\nconst stage = sanae.stage;\n'
    assert migration.rewrite_text("dashboard/src/App.tsx", source) == 'const annie = useAnnie();\nconst stage = annie.stage;\n'
