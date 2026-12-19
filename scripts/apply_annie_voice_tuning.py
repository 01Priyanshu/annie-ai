"""Apply Annie's voice tuning to an existing personal.yaml on this computer."""
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

import yaml

ROOT = Path(__file__).resolve().parents[1]
TUNING_KEYS = {
    ("llm",): ("keep_alive", "num_predict"),
    ("wake_word", "sherpa"): ("single_word_threshold", "single_word_boost", "max_active_paths"),
    ("audio",): ("vad_sensitivity", "vad_min_rms", "silence_s", "early_s", "max_silence_s", "chime"),
}


def apply_voice_tuning(root: Path) -> None:
    profile_text = (root / "profiles" / "annie.yaml").read_text(encoding="utf-8")
    profile = yaml.safe_load(profile_text)
    personal_file = root / "personal.yaml"
    if not personal_file.exists():
        personal_file.write_text(profile_text, encoding="utf-8")
        print("Created personal.yaml with Annie's voice tuning.")
        return

    original = personal_file.read_bytes()
    personal = yaml.safe_load(original) or {}
    changed = False
    for sections, keys in TUNING_KEYS.items():
        source, target = profile, personal
        for section in sections:
            source = source[section]
            target = target.setdefault(section, {})
        for key in keys:
            if key not in target or target[key] != source[key]:
                target[key] = source[key]
                changed = True

    if not changed:
        print("Annie's voice tuning is already applied.")
        return

    backup_dir = root / "data" / "config-backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = backup_dir / f"personal-{stamp}.yaml"
    backup.write_bytes(original)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=root, delete=False) as file:
        temp_path = Path(file.name)
        try:
            yaml.safe_dump(personal, file, sort_keys=False, allow_unicode=True)
        except BaseException:
            file.close()
            temp_path.unlink(missing_ok=True)
            raise
    try:
        temp_path.replace(personal_file)
    finally:
        temp_path.unlink(missing_ok=True)
    print(f"Applied Annie's voice tuning. Previous settings saved to {backup.relative_to(root)}.")


if __name__ == "__main__":
    apply_voice_tuning(ROOT)
