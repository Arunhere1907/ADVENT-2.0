import os
import sys
import winreg

APP_NAME    = "ADVENT"
SCRIPT_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), '..', 'main.py')
)

def _get_run_key(write=False):
    access = winreg.KEY_SET_VALUE if write else winreg.KEY_READ
    return winreg.OpenKey(
        winreg.HKEY_CURRENT_USER,
        r"Software\Microsoft\Windows\CurrentVersion\Run",
        0, access
    )

def register():
    """Add ADVENT to Windows startup."""
    try:
        python = sys.executable
        cmd    = f'"{python}" "{SCRIPT_PATH}"'
        key    = _get_run_key(write=True)
        winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, cmd)
        winreg.CloseKey(key)
        return "ADVENT will now start automatically when you boot Windows."
    except Exception as e:
        return f"Couldn't register startup: {e}"

def unregister():
    """Remove ADVENT from Windows startup."""
    try:
        key = _get_run_key(write=True)
        winreg.DeleteValue(key, APP_NAME)
        winreg.CloseKey(key)
        return "ADVENT removed from startup."
    except FileNotFoundError:
        return "ADVENT wasn't in startup anyway."
    except Exception as e:
        return f"Couldn't remove startup: {e}"

def is_registered() -> bool:
    try:
        key = _get_run_key()
        winreg.QueryValueEx(key, APP_NAME)
        winreg.CloseKey(key)
        return True
    except Exception:
        return False