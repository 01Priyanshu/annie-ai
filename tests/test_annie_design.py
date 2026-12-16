"""Annie's built model and visible branding have their own identity."""
from pathlib import Path

import pytest

from annie.avatar import ensure_sample, personalize_metadata

ROOT = Path(__file__).resolve().parent.parent


def test_avatar_identity_keeps_model_license_and_creator():
    meta = {"title": "Sample", "author": "Original model creator", "licenseName": "Other", "otherLicenseUrl": "https://example.test/terms"}
    gltf = {"extensions": {"VRM": {"meta": meta}}, "asset": {"version": "2.0"}}
    personalize_metadata(gltf)
    assert meta["title"] == "Annie"
    assert meta["author"] == "Original model creator"
    assert meta["otherLicenseUrl"] == "https://example.test/terms"
    assert gltf["asset"]["extras"]["annie_design"]["hair"] == "chestnut"


def test_bad_download_cannot_be_saved_as_a_character(tmp_path, monkeypatch):
    class Response:
        content = b"<html>download failed</html>"

        def raise_for_status(self):
            pass

    monkeypatch.setattr("annie.avatar.requests.get", lambda *a, **kw: Response())
    target = tmp_path / "character.vrm"
    with pytest.raises(ValueError, match="not a VRM"):
        ensure_sample(target, "https://example.test/model.vrm")
    assert not target.exists()


def test_startup_and_public_instructions_use_annie():
    for name in ["README.md", "ANNIE.md", "annie_core/app/starting.html"]:
        text = (ROOT / name).read_text(encoding="utf-8")
        assert "Annie" in text
        assert "Sanae" not in text
    assert "avatar/annie.vrm" in (ROOT / "profiles/annie.yaml").read_text(encoding="utf-8")
    assert "-m annie.app" in (ROOT / "start_annie.bat").read_text(encoding="utf-8")
