"""Build and exercise the 32-bit SAPI helper on Windows."""

import argparse
import ctypes
import os
import shutil
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from ctypes import wintypes
from pathlib import Path

import _winapi
import msvcrt


ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build" / "win64"
HELPER = BUILD / "dvsapi32.exe"
SYNCHRONIZE = 0x00100000
WAIT_TIMEOUT = 258


@contextmanager
def running(*args, **kwargs):
    process = subprocess.Popen(args, **kwargs)
    try:
        yield process
    finally:
        if process.poll() is None:
            process.kill()
            process.wait(timeout=5)


def check_owner_exit(owner_already_exited):
    # Keep the pipe open in the controller so closing the owner cannot unblock
    # the helper via EOF. The inherited process handle must wake the watchdog.
    with running(sys.executable, "-c", "import time; time.sleep(60)",
                 creationflags=subprocess.CREATE_NO_WINDOW) as owner:
        owner_handle = _winapi.OpenProcess(SYNCHRONIZE, True, owner.pid)
        reader, writer = os.pipe()
        try:
            pipe_handle = msvcrt.get_osfhandle(reader)
            os.set_handle_inheritable(pipe_handle, True)
            if owner_already_exited:
                owner.kill()
                owner.wait(timeout=5)
            startup = subprocess.STARTUPINFO(
                lpAttributeList={"handle_list": [pipe_handle, owner_handle]}
            )
            with running(str(HELPER), "--sapi-pipe-v2", str(pipe_handle), str(owner_handle),
                         startupinfo=startup, close_fds=True,
                         creationflags=subprocess.CREATE_NO_WINDOW) as helper:
                if not owner_already_exited:
                    time.sleep(0.3)
                    assert helper.poll() is None, "helper stopped before the owner"
                    owner.kill()
                    owner.wait(timeout=5)
                assert helper.wait(timeout=5) == 0, "helper did not exit cleanly"
        finally:
            os.close(reader)
            os.close(writer)
            _winapi.CloseHandle(owner_handle)
    scenario = "owner exited before launch" if owner_already_exited else "forced owner exit"
    print(f"{scenario}: helper exited with the pipe still open")


def check_speech(models, voice):
    with tempfile.TemporaryDirectory(prefix="edivox-sapi-") as output:
        subprocess.run([
            "fpc", "-Px86_64", "-Twin64", "-dRELEASE", "-Mdelphi",
            "-Fudvtradutor/src/lianetts", "-Fudvtradutor/src/tradutor",
            f"-FU{output}", f"-FE{output}", "testes/sapi_smoke.dpr",
        ], cwd=ROOT, check=True)
        work = Path(output)
        shutil.copy2(HELPER, work)
        for model in ["invalid", *map(str, models)]:
            log = work / f"sapi-{model}.log"
            expected = voice if model in {"5", "54"} else ""
            result = subprocess.run([str(work / "sapi_smoke.exe"), str(log), model, expected],
                                    timeout=30, creationflags=subprocess.CREATE_NO_WINDOW)
            print(f"SAPI {model}:\n{log.read_text(encoding='mbcs')}", end="")
            result.check_returncode()


@contextmanager
def dosvox_fixture(winvox, voice):
    config = Path(os.environ["APPDATA"]) / "Dosvox" / "Dosvox.ini"
    created_dir = not config.parent.exists()
    config.parent.mkdir(exist_ok=True)
    content = (
        f"[DOSVOX]\nPGMDOSVOX={winvox}\n"
        f"[TRADUTOR]\nDIRLETRAS={winvox / 'Som' / 'Letras'}\n"
        f"DIRDIFONES={winvox / 'Som' / 'Difones'}\nSAPI=N\n"
        f"[SERVFALA]\nTIPOSAPI=5\nVOZ={voice}\nVELOCIDADE=0\nTOM=0\n"
        f"[EDIVOX]\nDIREDIVOX={winvox / 'Som' / 'Edivox'}\n"
        f"SAPIATIVADO=S\nTIPOSAPI=5\nNUMEROSAPI={voice}\n"
        "VELOCIDADESAPI=0\nTONALIDADESAPI=0\nPERGUNTAAOSAIR=N\n"
    )
    with config.open("x", encoding="mbcs") as fixture:
        fixture.write(content)
    try:
        yield
    finally:
        actual = config.read_text(encoding="mbcs")
        defaults_written_by_edivox = {"SOLETRANDO=SIM", "FALANDOPALAVRA=NAO", "EXTENSAOPADRAO=txt"}
        if not actual.startswith(content) or not set(actual[len(content):].splitlines()).issubset(
            defaults_written_by_edivox
        ):
            raise RuntimeError(f"The test configuration changed unexpectedly and was kept at {config}")
        config.unlink()
        if created_dir and not any(config.parent.iterdir()):
            config.parent.rmdir()


def check_editor_close(winvox, voice):
    user = ctypes.WinDLL("user32", use_last_error=True)
    user.GetWindowThreadProcessId.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.DWORD))
    user.IsWindowVisible.argtypes = (wintypes.HWND,)
    user.PostMessageW.argtypes = (wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
    callback = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user.EnumWindows.argtypes = (callback, wintypes.LPARAM)

    def visible_windows(pid):
        windows = []

        @callback
        def visit(window, _):
            actual = wintypes.DWORD()
            user.GetWindowThreadProcessId(window, ctypes.byref(actual))
            if actual.value == pid and user.IsWindowVisible(window):
                windows.append(window)
            return True

        assert user.EnumWindows(visit, 0)
        return windows

    with dosvox_fixture(winvox, voice):
        for scenario in ("Escape", "WM_CLOSE", "forced exit"):
            with running(str(BUILD / "edivox.exe"), cwd=ROOT) as editor:
                query = (
                    f"(Get-WmiObject -Class Win32_Process -Filter "
                    f"\"ParentProcessId={editor.pid} AND Name='dvsapi32.exe'\").ProcessId"
                )
                deadline = time.monotonic() + 10
                helper_pid = ""
                while time.monotonic() < deadline and not helper_pid:
                    assert editor.poll() is None, "Edivox exited during startup"
                    helper_pid = subprocess.check_output(
                        ["powershell", "-NoProfile", "-Command", query],
                        text=True, creationflags=subprocess.CREATE_NO_WINDOW, timeout=10,
                    ).strip()
                assert helper_pid, "Edivox did not start its SAPI helper"
                helper_pid = int(helper_pid)
                handle = _winapi.OpenProcess(SYNCHRONIZE, False, helper_pid)
                try:
                    time.sleep(0.3)
                    assert _winapi.WaitForSingleObject(handle, 0) == WAIT_TIMEOUT
                    assert not visible_windows(helper_pid), "helper has a visible window"
                    windows = visible_windows(editor.pid)
                    assert windows, "Edivox window not found"
                    if scenario == "Escape":
                        assert user.PostMessageW(windows[0], 0x0102, 27, 1)
                    elif scenario == "WM_CLOSE":
                        assert user.PostMessageW(windows[0], 0x0010, 0, 0)
                    else:
                        editor.kill()
                    editor.wait(timeout=10)
                    assert scenario == "forced exit" or editor.returncode == 0
                    assert _winapi.WaitForSingleObject(handle, 5000) == 0, "helper outlived Edivox"
                finally:
                    _winapi.CloseHandle(handle)
                print(f"{scenario}: Edivox and its invisible helper exited")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", nargs="+", choices=[4, 5, 54], type=int, default=[5, 54])
    parser.add_argument("--voice", default="", help="expected voice name or substring for SAPI 5 and 54")
    parser.add_argument("--winvox", type=Path, help="run the GUI tests using this Dosvox installation")
    parser.add_argument("--editor-voice", default=1, type=int, help="SAPI 5 index for the GUI tests")
    args = parser.parse_args()

    subprocess.run(["cmd.exe", "/d", "/c", "build-win64.bat"], cwd=ROOT, check=True)
    result = subprocess.run([str(HELPER)], timeout=5, creationflags=subprocess.CREATE_NO_WINDOW)
    result.check_returncode()
    check_owner_exit(owner_already_exited=False)
    check_owner_exit(owner_already_exited=True)
    check_speech(args.models, args.voice)
    if args.winvox is not None:
        check_editor_close(args.winvox.resolve(strict=True), args.editor_voice)


if __name__ == "__main__":
    main()
