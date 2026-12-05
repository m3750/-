"""Steam library discovery shared with the first inventory tool."""
import os
import re
from pathlib import Path

APP_ID = "1286220"


def steam_locations():
    roots = []
    if os.name == 'nt':
        import winreg
        for hive, key, attr in [(winreg.HKEY_CURRENT_USER, r'Software\Valve\Steam', 'SteamPath'),
                                (winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\WOW6432Node\Valve\Steam', 'InstallPath')]:
            try:
                with winreg.OpenKey(hive, key) as registry:
                    roots.append(Path(winreg.QueryValueEx(registry, attr)[0]))
            except OSError:
                continue
        for var in ('ProgramFiles(x86)', 'ProgramFiles'):
            if os.environ.get(var):
                roots.append(Path(os.environ[var])/'Steam')
    else:
        roots.extend([Path.home()/'.local/share/Steam', Path.home()/'.steam/steam'])
    libraries = list(roots)
    for root in roots:
        config = root/'steamapps/libraryfolders.vdf'
        if config.is_file():
            for value in re.findall(r'"path"\s*"([^"]+)"', config.read_text(encoding='utf-8-sig', errors='replace')):
                libraries.append(Path(value.replace('\\\\', '\\')))
    return libraries


def locate(paths):
    locations = []
    for path in paths:
        path = Path(str(path).strip().strip('"')).expanduser()
        options = [path/'steamapps/workshop/content'/APP_ID, path/'workshop/content'/APP_ID,
                   path/'content'/APP_ID, path/APP_ID]
        if path.name == APP_ID:
            options.insert(0, path)
        existing = next((p.resolve() for p in options if p.is_dir()), None)
        if existing and existing not in locations:
            locations.append(existing)
    return locations
