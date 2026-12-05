#!/usr/bin/env python3
import json
import os
import re
import subprocess
import sys
import time
import tomllib

HOME = os.path.expanduser("~")
STYLE_PATH = os.path.join(HOME, ".config/omalauncher/style/style.toml")
LAYOUT_PATH = os.path.join(HOME, ".config/omalauncher/home/layout.toml")
WIDGETS_DIR = os.path.join(HOME, ".config/omalauncher/widgets")
CACHE_DIR = os.path.join(HOME, ".cache/omalauncher")
UPDATE_CACHE = os.path.join(CACHE_DIR, "win11-update-check.json")
USER_CACHE = os.path.join(CACHE_DIR, "win11-user.json")
THEME_DIRS = [
    os.path.join(HOME, ".config/omarchy/themes"),
    os.path.join(HOME, ".local/share/omarchy/themes"),
]
BG_OVERRIDE_DIR = os.path.join(HOME, ".config/omarchy/backgrounds")


def load_toml(path):
    try:
        with open(path, "rb") as f:
            return tomllib.load(f)
    except Exception:
        return {}


def find_theme_dir(theme_id):
    for root in THEME_DIRS:
        p = os.path.join(root, theme_id)
        if os.path.isdir(p):
            return p
    return None


def list_backgrounds(theme_id):
    seen = set()
    out = []
    candidates = [
        os.path.join(BG_OVERRIDE_DIR, theme_id),
    ]
    tdir = find_theme_dir(theme_id)
    if tdir:
        candidates.append(os.path.join(tdir, "backgrounds"))
    for d in candidates:
        if not os.path.isdir(d):
            continue
        for fn in sorted(os.listdir(d)):
            if fn.startswith(".") or fn in seen:
                continue
            low = fn.lower()
            if low.endswith((".png", ".jpg", ".jpeg", ".webp")):
                seen.add(fn)
                out.append({"name": fn, "path": os.path.join(d, fn)})
    return out


def parse_theme_colors(tdir):
    cpath = os.path.join(tdir, "colors.toml")
    data = load_toml(cpath)
    return {
        "bg": data.get("background", "#202020"),
        "surface": data.get("lighter_background", data.get("dark_background", "#2B2B2B")),
        "accent": data.get("accent", "#4CC2FF"),
        "fg": data.get("foreground", "#FFFFFF"),
        "mode": data.get("mode", "dark"),
    }


def list_themes():
    seen = set()
    themes = []
    preferred = ["windows-11", "tokyo-night", "nord", "matte-black", "catppuccin", "gruvbox", "rose-pine", "kanagawa", "everforest", "vantablack", "white"]
    all_ids = []
    for root in THEME_DIRS:
        if not os.path.isdir(root):
            continue
        for name in sorted(os.listdir(root)):
            if name.startswith(".") or name in seen:
                continue
            p = os.path.join(root, name)
            if os.path.isdir(p):
                seen.add(name)
                all_ids.append(name)

    def sort_key(tid):
        return (0, preferred.index(tid)) if tid in preferred else (1, tid)

    for tid in sorted(all_ids, key=sort_key):
        tdir = find_theme_dir(tid)
        if not tdir:
            continue
        cols = parse_theme_colors(tdir)
        bgs = list_backgrounds(tid)
        label = tid.replace("-", " ").title()
        if tid == "windows-11":
            label = "Windows 11"
        themes.append({
            "id": tid,
            "name": label,
            "bg": cols["bg"],
            "surface": cols["surface"],
            "accent": cols["accent"],
            "mode": cols["mode"],
            "bgPath": bgs[0]["path"] if bgs else "",
        })
    return themes


def list_panels():
    panels = []
    if not os.path.isdir(WIDGETS_DIR):
        return panels
    for fn in sorted(os.listdir(WIDGETS_DIR)):
        if fn.startswith(".") or not fn.endswith(".owl"):
            continue
        p = os.path.join(WIDGETS_DIR, fn)
        try:
            with open(p, "r", encoding="utf-8", errors="ignore") as f:
                first_line = f.readline().strip()
            m = re.match(r'^panel\s+"([^"]+)"', first_line)
            if m:
                panels.append({"file": fn, "name": m.group(1)})
        except Exception:
            pass
    return panels


def run_json(cmd, default):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=2)
        if r.returncode == 0 and r.stdout.strip():
            return json.loads(r.stdout)
    except Exception:
        pass
    return default


def get_status():
    st = load_toml(STYLE_PATH)
    ly = load_toml(LAYOUT_PATH)
    home = st.get("home", {})
    widgets = st.get("widgets", {})
    corners = st.get("corners", {})
    sbar = st.get("status-bar", {})
    nbar = st.get("navigation-bar", {})
    icons = st.get("icons", {})
    term = st.get("terminal", {})
    gest = st.get("gestures", {})

    theme_id = st.get("theme", "windows-11")
    bgs = list_backgrounds(theme_id)
    bg_name = st.get("background", bgs[0]["name"] if bgs else "")
    bg_path = ""
    for b in bgs:
        if b["name"] == bg_name:
            bg_path = b["path"]
            break
    if not bg_path and bgs:
        bg_path = bgs[0]["path"]

    pages = ly.get("page", [])
    pkg_count = 0
    try:
        pkg_count = len(os.listdir("/var/lib/pacman/local")) - 1
        if pkg_count < 0:
            pkg_count = 0
    except Exception:
        pass

    upd = {"checked": 0, "pending": 0, "summary": "Обновления не проверялись", "items": []}
    try:
        with open(UPDATE_CACHE, "r", encoding="utf-8") as f:
            upd = json.load(f)
    except Exception:
        pass

    user_name = "Пользователь"
    try:
        with open(USER_CACHE, "r", encoding="utf-8") as f:
            u = json.load(f)
            if u.get("name"):
                user_name = u["name"]
    except Exception:
        pass

    devices = run_json(["omalauncher", "devices"], [])
    folders = run_json(["omalauncher", "folders"], [])

    return {
        "style": {
            "theme": theme_id,
            "background": bg_name,
            "font": st.get("font", "Open Sans"),
            "columns": home.get("columns", 5),
            "appTiles": home.get("app-tiles", False),
            "recentApps": home.get("recent-apps", True),
            "frost": widgets.get("frost", True),
            "opacity": widgets.get("opacity", 0.88),
            "gapsIn": widgets.get("gaps-in", 6),
            "gapsOut": widgets.get("gaps-out", 4),
            "borderWidth": widgets.get("border-width", 1),
            "corners": corners.get("scale", 1),
            "statusBar": sbar.get("shown", True),
            "navBarFramed": nbar.get("framed", True),
            "monochrome": icons.get("monochrome", False),
            "termBuiltIn": term.get("built-in", True),
            "termFont": term.get("font", "JetBrains Mono"),
            "termText": term.get("text", 12),
            "swipeUp": gest.get("swipe-up", "start11.owl"),
            "swipeDown": gest.get("swipe-down", "win11-panel.owl"),
        },
        "bgPath": bg_path,
        "themes": list_themes(),
        "backgrounds": bgs,
        "panels": list_panels(),
        "pagesCount": len(pages),
        "pkgCount": pkg_count,
        "devices": devices if isinstance(devices, list) else [],
        "folders": folders if isinstance(folders, list) else [],
        "update": upd,
        "userName": user_name,
    }


def format_toml_value(raw):
    low = raw.lower()
    if low in ("true", "false"):
        return low
    if re.match(r"^-?\d+(\.\d+)?$", raw):
        return raw
    esc = raw.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{esc}"'


def set_style_key(dotted_key, raw_value):
    os.makedirs(os.path.dirname(STYLE_PATH), exist_ok=True)
    if os.path.exists(STYLE_PATH):
        with open(STYLE_PATH, "r", encoding="utf-8") as f:
            lines = f.read().splitlines()
    else:
        lines = ["version = 1"]

    if "." in dotted_key:
        section, key = dotted_key.split(".", 1)
    else:
        section, key = "", dotted_key

    # Special handling: if switching theme, pick its first background automatically
    extra_updates = []
    if dotted_key == "theme":
        bgs = list_backgrounds(raw_value)
        if bgs:
            extra_updates.append(("background", bgs[0]["name"]))
        else:
            extra_updates.append(("background", None))

    updates = [(section, key, raw_value)]
    for ek, ev in extra_updates:
        updates.append(("", ek, ev))

    for sec, k, val in updates:
        lines = _apply_toml_edit(lines, sec, k, val)

    with open(STYLE_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def _apply_toml_edit(lines, target_sec, key, val):
    cur_sec = ""
    sec_start = -1
    sec_end = len(lines)
    key_idx = -1

    for i, line in enumerate(lines):
        s = line.strip()
        m_sec = re.match(r"^\[([A-Za-z0-9_.-]+)\]\s*(#.*)?$", s)
        if m_sec:
            if cur_sec == target_sec and sec_start != -1 and sec_end == len(lines):
                sec_end = i
            cur_sec = m_sec.group(1)
            if cur_sec == target_sec:
                sec_start = i
            continue
        if cur_sec == target_sec:
            if re.match(rf"^{re.escape(key)}\s*=", s):
                key_idx = i
                break

    if val is None:
        if key_idx != -1:
            lines.pop(key_idx)
        return lines

    new_line = f"{key} = {format_toml_value(str(val))}"
    if key_idx != -1:
        lines[key_idx] = new_line
    elif target_sec == "":
        # Insert before first section header
        ins = 0
        for i, line in enumerate(lines):
            if line.strip().startswith("["):
                ins = i
                break
            ins = i + 1
        lines.insert(ins, new_line)
    elif sec_start != -1:
        # Insert right before next section (skip trailing blank lines)
        ins = sec_end
        while ins > sec_start + 1 and lines[ins - 1].strip() == "":
            ins -= 1
        lines.insert(ins, new_line)
    else:
        if lines and lines[-1].strip() != "":
            lines.append("")
        lines.append(f"[{target_sec}]")
        lines.append(new_line)
    return lines


def check_updates():
    os.makedirs(CACHE_DIR, exist_ok=True)
    items = []
    try:
        r = subprocess.run(["pacman", "-Qu"], capture_output=True, text=True, timeout=15)
        if r.returncode == 0 and r.stdout.strip():
            for line in r.stdout.strip().splitlines()[:20]:
                items.append(line.strip())
    except Exception:
        pass
    now = int(time.time())
    if items:
        summary = f"Найдено обновлений пакетов: {len(items)}"
    else:
        summary = "Все пакеты Linux актуальны"
    data = {"checked": now, "pending": len(items), "summary": summary, "items": items}
    with open(UPDATE_CACHE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    print(json.dumps(data, ensure_ascii=False))


def set_user(name):
    os.makedirs(CACHE_DIR, exist_ok=True)
    clean = name.strip()[:32] or "Пользователь"
    with open(USER_CACHE, "w", encoding="utf-8") as f:
        json.dump({"name": clean}, f, ensure_ascii=False)


def main():
    if len(sys.argv) < 2 or sys.argv[1] == "status":
        print(json.dumps(get_status(), ensure_ascii=False))
    elif sys.argv[1] == "set" and len(sys.argv) >= 4:
        set_style_key(sys.argv[2], sys.argv[3])
        print("ok")
    elif sys.argv[1] == "check-updates":
        check_updates()
    elif sys.argv[1] == "set-user" and len(sys.argv) >= 3:
        set_user(" ".join(sys.argv[2:]))
        print("ok")
    else:
        sys.exit(2)


if __name__ == "__main__":
    main()
