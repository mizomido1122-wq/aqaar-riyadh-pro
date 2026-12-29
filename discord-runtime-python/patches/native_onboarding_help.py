from pathlib import Path

help_file = Path("/app/aqaar/cogs/help.py")
source = help_file.read_text(encoding="utf-8")
old = '"التجهيز والترحيب": "/setup, /welcome_config, /welcome_test, /role_panel, /banner_create, /onboarding_setup, /onboarding_answers",'
new = '"إعدادات الانضمام الأصلية في Discord": "/onboarding_setup, /onboarding_status",'
if new not in source:
    if old not in source:
        raise RuntimeError("Could not locate the previous onboarding help entry")
    help_file.write_text(source.replace(old, new, 1), encoding="utf-8")
print("Updated help entry to native Discord onboarding commands.")
