"""Minecraft installation and launch helpers powered by minecraft-launcher-lib."""
from __future__ import annotations
import json
import os
import subprocess
import shutil
import uuid
import hashlib
import logging
from pathlib import Path

import minecraft_launcher_lib

APP_DIR = Path(os.getenv("APPDATA", str(Path.home()))) / "StarLauncher"
ACCOUNT_FILE = APP_DIR / "accounts.json"
CONFIG_FILE = APP_DIR / "config.json"
LOG_DIR = APP_DIR / "logs"
LAUNCH_LOG = LOG_DIR / "latest-launch.log"


def get_game_dir() -> Path:
    """Return the user-configured game directory, falling back to the default."""
    try:
        cfg = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        value = cfg.get("game_dir")
        if value:
            return Path(value).expanduser().resolve()
    except (OSError, json.JSONDecodeError, AttributeError):
        pass
    return APP_DIR / "game"


GAME_DIR = get_game_dir()


def set_game_dir(path: str):
    global GAME_DIR
    target = Path(path).expanduser().resolve()
    target.mkdir(parents=True, exist_ok=True)
    APP_DIR.mkdir(parents=True, exist_ok=True)
    try:
        cfg = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        cfg = {}
    cfg["game_dir"] = str(target)
    CONFIG_FILE.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    GAME_DIR = target
    return target


def ensure_dirs():
    APP_DIR.mkdir(parents=True, exist_ok=True)
    get_game_dir().mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)


def get_versions():
    return minecraft_launcher_lib.utils.get_version_list()


def install_version(version: str, callback: dict):
    ensure_dirs()
    minecraft_launcher_lib.install.install_minecraft_version(version, str(get_game_dir()), callback=callback)


def installed_versions():
    ensure_dirs()
    try:
        return [x["id"] for x in minecraft_launcher_lib.utils.get_installed_versions(str(get_game_dir()))]
    except Exception:
        return []


def offline_uuid(username: str) -> str:
    raw = bytearray(hashlib.md5(("OfflinePlayer:" + username).encode("utf-8")).digest())
    raw[6] = (raw[6] & 0x0F) | 0x30
    raw[8] = (raw[8] & 0x3F) | 0x80
    return str(uuid.UUID(bytes=bytes(raw)))


def delete_version(version: str):
    """Delete only the selected installed version directory, never shared libraries/assets."""
    base = (get_game_dir() / "versions").resolve()
    target = (base / version).resolve()
    if target.parent != base or not target.is_dir():
        raise ValueError("找不到该版本，或版本目录路径不安全。")
    shutil.rmtree(target)
    return target


def detect_java(java_path: str | None = None, minimum_major: int = 8):
    """Find a compatible Java runtime, preferring the highest installed major version."""
    import re
    candidates = []
    if java_path:
        candidates.append(java_path)
    else:
        for name in ("java", "javaw"):
            found = shutil.which(name)
            if found:
                candidates.append(found)
        if os.name == "nt":
            import glob
            patterns = [
                r"C:\Program Files\Java\*\bin\java.exe",
                r"C:\Program Files\Eclipse Adoptium\*\bin\java.exe",
                r"C:\Program Files\Microsoft\*\bin\java.exe",
                r"C:\Program Files\Amazon Corretto\*\bin\java.exe",
            ]
            for pattern in patterns:
                candidates.extend(glob.glob(pattern))
        java_home = os.environ.get("JAVA_HOME")
        if java_home:
            candidates.insert(0, str(Path(java_home) / "bin" / "java.exe" if os.name == "nt" else Path(java_home) / "bin" / "java"))
    seen, detected = set(), []
    for candidate in candidates:
        if not candidate or candidate in seen or not Path(candidate).exists():
            continue
        seen.add(candidate)
        try:
            result = subprocess.run([candidate, "-version"], capture_output=True, text=True, timeout=12)
            output = (result.stderr or "") + (result.stdout or "")
            match = re.search(r'version "(?:1\.)?(\d+)', output)
            if match:
                detected.append((int(match.group(1)), str(Path(candidate).resolve()), output.strip()))
        except (OSError, subprocess.SubprocessError):
            continue
    if not detected:
        raise FileNotFoundError("未找到可运行的 Java。请安装与 Minecraft 版本匹配的 64 位 Java。")
    detected.sort(key=lambda item: item[0], reverse=True)
    compatible = [item for item in detected if item[0] >= minimum_major]
    if not compatible:
        major, path, _ = detected[0]
        raise RuntimeError(f"当前检测到的最高 Java 版本为 {major}，但所选 Minecraft 版本至少需要 Java {minimum_major}。\n当前 Java：{path}\n请安装 Java {minimum_major} 或更新版本后重试。")
    major, path, output = compatible[0]
    return path, major, output



def minimum_java_for_version(version: str) -> int:
    """Return the minimum Java major version for known Minecraft release families."""
    import re
    match = re.match(r"^(\d+)\.(\d+)(?:\.(\d+))?", version)
    if not match:
        return 8
    major, minor, patch = (int(value or 0) for value in match.groups())
    if major >= 26:
        return 25
    if major == 1 and minor >= 20 and (minor > 20 or patch >= 5):
        return 21
    if major == 1 and minor >= 18:
        return 17
    if major == 1 and minor == 17:
        return 16
    return 8

def launch_game(version: str, account: dict, java_path: str | None = None, memory_mb: int = 4096):
    ensure_dirs()
    game_dir = get_game_dir()
    version_dir = game_dir / "versions" / version
    if not version_dir.is_dir():
        raise FileNotFoundError(f"版本 {version} 尚未安装，请先安装。")
    minimum_java = minimum_java_for_version(version)
    java_exe, java_major, java_info = detect_java(java_path, minimum_java)
    if account.get("type") == "microsoft":
        account = refresh_microsoft_account(account)
    options = {
        "username": account["name"],
        "uuid": account["uuid"],
        "token": account.get("access_token", ""),
        "executablePath": java_exe,
        "jvmArguments": ["-Xms512M", f"-Xmx{memory_mb}M"],
        "launcherName": "StarLauncher",
        "launcherVersion": "1.4.0",
    }
    command = minecraft_launcher_lib.command.get_minecraft_command(version, str(game_dir), options)
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    log_file = open(LAUNCH_LOG, "w", encoding="utf-8", errors="replace")
    log_file.write(f"StarLauncher 1.4.0\nVersion: {version}\nJava: {java_exe}\nJava major: {java_major}\nWorking directory: {game_dir}\nCommand: {subprocess.list2cmdline(command)}\n\n")
    log_file.flush()
    try:
        process = subprocess.Popen(command, cwd=str(game_dir), stdout=log_file, stderr=subprocess.STDOUT,
                                   creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0))
    except Exception:
        log_file.close()
        raise
    process._starlauncher_log_handle = log_file
    process._starlauncher_log_path = str(LAUNCH_LOG)
    return process


def get_config():
    try:
        data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def save_config(data: dict):
    APP_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")




def load_accounts() -> list[dict]:
    """Load locally stored player profiles."""
    ensure_dirs()
    try:
        data = json.loads(ACCOUNT_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (OSError, json.JSONDecodeError):
        return []


def save_accounts(accounts: list[dict]):
    """Persist player profiles without storing Microsoft refresh tokens."""
    APP_DIR.mkdir(parents=True, exist_ok=True)
    ACCOUNT_FILE.write_text(
        json.dumps(accounts, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def add_offline_account(username: str) -> dict:
    """Create an offline profile for local play and offline-mode servers."""
    name = username.strip()
    if not name or len(name) > 16 or not name.replace("_", "").isalnum():
        raise ValueError("玩家名称须为 1–16 位字母、数字或下划线。")
    account = {
        "type": "offline",
        "name": name,
        "uuid": offline_uuid(name),
        "access_token": "",
    }
    accounts = load_accounts()
    if any(a.get("name", "").casefold() == name.casefold() for a in accounts):
        raise ValueError("这个玩家名称已经存在，请换一个名称。")
    accounts.append(account)
    save_accounts(accounts)
    return account


def microsoft_login(client_id: str, redirect_uri: str, callback_url: str):
    """Complete Microsoft OAuth + Xbox + Minecraft ownership verification using PKCE."""
    if not client_id.strip() or not redirect_uri.strip():
        raise ValueError("请先填写 Microsoft 应用 Client ID 和 Redirect URI。")
    ms = minecraft_launcher_lib.microsoft_account
    login_url, state, verifier = ms.get_secure_login_data(client_id.strip(), redirect_uri.strip())
    auth_code = ms.parse_auth_code_url(callback_url.strip(), state)
    data = ms.complete_login(client_id.strip(), None, redirect_uri.strip(), auth_code, verifier)
    # Keep refresh credentials in the OS credential vault, not in accounts.json.
    try:
        import keyring
        keyring.set_password("StarLauncher", data["id"], data["refresh_token"])
    except Exception as exc:
        raise RuntimeError("无法安全保存 Microsoft 登录凭据。请确认 Windows 凭据管理器可用后重试。") from exc
    account = {"type": "microsoft", "name": data["name"], "uuid": data["id"]}
    accounts = load_accounts()
    accounts = [a for a in accounts if not (a.get("type") == "microsoft" and a.get("uuid") == data["id"])]
    accounts.append(account)
    save_accounts(accounts)
    return account


def refresh_microsoft_account(account: dict):
    try:
        import keyring
        refresh_token = keyring.get_password("StarLauncher", account["uuid"])
    except Exception as exc:
        raise RuntimeError("无法读取 Windows 凭据管理器中的正版账号凭据，请重新登录。") from exc
    if not refresh_token:
        raise RuntimeError("正版账号登录凭据已失效或不存在，请重新登录。")
    cfg = get_config()
    client_id = cfg.get("microsoft_client_id", "")
    if not client_id:
        raise RuntimeError("尚未配置 Microsoft 应用 Client ID，请在账户管理中重新配置。")
    data = minecraft_launcher_lib.microsoft_account.complete_refresh(client_id, None, None, refresh_token)
    keyring.set_password("StarLauncher", data["id"], data["refresh_token"])
    stored = {"type": "microsoft", "name": data["name"], "uuid": data["id"]}
    accounts = load_accounts()
    save_accounts([stored if a.get("type") == "microsoft" and a.get("uuid") == data["id"] else a for a in accounts])
    return {**stored, "access_token": data["access_token"]}


def remove_account(account: dict):
    accounts = load_accounts()
    accounts = [a for a in accounts if not (a.get("type") == account.get("type") and a.get("uuid") == account.get("uuid"))]
    save_accounts(accounts)
    if account.get("type") == "microsoft":
        try:
            import keyring
            keyring.delete_password("StarLauncher", account["uuid"])
        except Exception:
            pass
