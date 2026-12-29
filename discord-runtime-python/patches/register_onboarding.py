from pathlib import Path

ROOT = Path("/app")


def replace_once(path: Path, old: str, new: str) -> None:
    source = path.read_text(encoding="utf-8")
    if new in source:
        return
    if old not in source:
        raise RuntimeError(f"Onboarding patch target was not found in {path}")
    path.write_text(source.replace(old, new, 1), encoding="utf-8")


bot_file = ROOT / "aqaar/bot.py"
replace_once(
    bot_file,
    '    "aqaar.cogs.chat",\n',
    '    "aqaar.cogs.chat",\n    "aqaar.cogs.onboarding",\n',
)

help_file = ROOT / "aqaar/cogs/help.py"
replace_once(
    help_file,
    '"التجهيز والترحيب": "/setup, /welcome_config, /welcome_test, /role_panel, /banner_create",',
    '"التجهيز والترحيب": "/setup, /welcome_config, /welcome_test, /role_panel, /banner_create, /onboarding_setup, /onboarding_answers",',
)

print("Registered onboarding extension and help commands.")
