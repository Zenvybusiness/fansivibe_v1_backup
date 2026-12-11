"""Windows-only transport and installed authority discovery for GG3-O2."""

from __future__ import annotations

import argparse
import base64
import ctypes
from ctypes import wintypes as w
import json
from pathlib import Path
import subprocess
import sys

from app.data.ffo import operational_ingest as operation, staging_governance as gg


PIPE = r"\\.\pipe\Fansivibe.KnowledgeIngestion.v1"
BOOTSTRAP = r"SOFTWARE\Fansivibe\KnowledgeIngestion\v1"
CLIENT_BOOTSTRAP = r"SOFTWARE\Fansivibe\KnowledgeIngestion\v1Client"
MAX_REQUEST = 40_000_000
FILE_LIMITS = (25_000_000, 2_000_000, 2_000_000)
ACL_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
$p = [Console]::In.ReadToEnd() | ConvertFrom-Json
$systemOwners = @('S-1-5-18', 'S-1-5-32-544')
$trustedInstaller = 'S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464'
function Require-Acl($where, $allow, $changeMask, $readers, $protected) {
    $acl = Get-Acl -LiteralPath $where
    $owner = $acl.GetOwner([System.Security.Principal.SecurityIdentifier]).Value
    if ($owner -notin $allow -and $owner -ne $trustedInstaller) { throw 'Untrusted path or registry owner' }
    if ($protected -and -not $acl.AreAccessRulesProtected) { throw 'Protected boundary inherits access rules' }
    foreach ($rule in $acl.GetAccessRules($true,$true,[System.Security.Principal.SecurityIdentifier])) {
        if ($rule.AccessControlType -ne 'Allow') { continue }
        $sid = $rule.IdentityReference.Value
        $flags = if ($where.StartsWith('Registry::')) { [int]$rule.RegistryRights } else { [int]$rule.FileSystemRights }
        if (($flags -band $changeMask) -ne 0 -and $sid -notin $allow -and $sid -ne $trustedInstaller) {
            throw 'Unexpected principal has modification rights on protected installation'
        }
        if ($readers -and ($flags -band 1) -ne 0 -and $sid -notin $readers) {
            throw 'Unexpected principal can read writer credentials'
        }
    }
}
$bootstrap = 'Registry::HKEY_LOCAL_MACHINE\SOFTWARE\Fansivibe\KnowledgeIngestion\v1'
if ($p.client) {
    Require-Acl ($bootstrap + 'Client') $systemOwners 0x500D0026 $null $true
    exit 0
}
# Registry write-key, delete, change-permissions, take-ownership and generic write/all.
Require-Acl $bootstrap $systemOwners 0x500D0026 ($systemOwners + $p.writer) $true
if (-not $p.registry) { exit 0 }
foreach ($file in @($p.registry,$p.root,$p.code)) {
    $item = Get-Item -LiteralPath $file -Force
    if ($item.PSDrive.Provider.Name -ne 'FileSystem') { throw 'Non-filesystem installation path' }
    $drive = [IO.DriveInfo]::new($item.PSDrive.Root)
    if ($drive.DriveType -ne 'Fixed' -or $drive.DriveFormat -ne 'NTFS') { throw 'Local fixed NTFS required' }
    $itemPath = $item.FullName
    if ($itemPath -eq $p.registry) { $owners = $systemOwners + $p.steward }
    elseif ($itemPath -eq $p.root) { $owners = $systemOwners + $p.writer }
    else { $owners = $systemOwners }
    # Data/append, attributes, delete, change ACL/owner, generic write/all.
    Require-Acl $itemPath $owners 0x500D0156 $null $true
    $parent = Split-Path -Parent $itemPath
    while ($parent) {
        $parentItem = Get-Item -LiteralPath $parent -Force
        if (($parentItem.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Reparse point in installation path' }
        # Parent DeleteChild, Delete, WriteDac and WriteOwner can replace the boundary.
        Require-Acl $parent $systemOwners 0x500D0040 $null $false
        $next = Split-Path -Parent $parent
        if ($next -eq $parent) { break }
        $parent = $next
    }
    if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Installation boundary is a reparse point' }
}
"""


def _native():
    if sys.platform != "win32":
        raise gg.GovernanceError("operational broker requires Windows")
    return ctypes.WinDLL("kernel32", use_last_error=True), ctypes.WinDLL("advapi32", use_last_error=True)


def _function(library, name, parameters, result=w.BOOL):
    function = getattr(library, name)
    function.argtypes = parameters
    function.restype = result
    return function


def _require(ok):
    if not ok:
        raise ctypes.WinError(ctypes.get_last_error())


def _sid(*, pipe=None, process=None):
    kernel, adv = _native()
    token = w.HANDLE()
    close = _function(kernel, "CloseHandle", [w.HANDLE])
    text = w.LPWSTR()
    if pipe is not None:
        _require(_function(adv, "ImpersonateNamedPipeClient", [w.HANDLE])(pipe))
    try:
        if pipe is not None:
            current = _function(kernel, "GetCurrentThread", [], w.HANDLE)()
            _require(_function(adv, "OpenThreadToken",
                               [w.HANDLE, w.DWORD, w.BOOL, ctypes.POINTER(w.HANDLE)])(
                                   current, 8, True, ctypes.byref(token)))
        else:
            current = process or _function(kernel, "GetCurrentProcess", [], w.HANDLE)()
            _require(_function(adv, "OpenProcessToken",
                               [w.HANDLE, w.DWORD, ctypes.POINTER(w.HANDLE)])(
                                   current, 8, ctypes.byref(token)))
        info = _function(adv, "GetTokenInformation",
                         [w.HANDLE, ctypes.c_int, w.LPVOID, w.DWORD, ctypes.POINTER(w.DWORD)])
        size = w.DWORD()
        info(token, 1, None, 0, ctypes.byref(size))
        _require(size.value)
        buffer = ctypes.create_string_buffer(size.value)
        _require(info(token, 1, buffer, size, ctypes.byref(size)))
        sid_pointer = ctypes.cast(buffer, ctypes.POINTER(w.LPVOID))[0]
        _require(_function(adv, "ConvertSidToStringSidW", [w.LPVOID, ctypes.POINTER(w.LPWSTR)])(
            sid_pointer, ctypes.byref(text)))
        return text.value
    finally:
        if text:
            _function(kernel, "LocalFree", [w.LPVOID], w.LPVOID)(ctypes.cast(text, w.LPVOID))
        if token:
            close(token)
        if pipe is not None:
            # A failed revert makes continued processing under the caller unsafe.
            if not _function(adv, "RevertToSelf", [])():
                raise SystemExit("could not revert Windows caller impersonation")


def _check_acl(values):
    kernel, _ = _native()
    buffer = ctypes.create_unicode_buffer(32768)
    size = _function(kernel, "GetSystemDirectoryW", [w.LPWSTR, w.UINT], w.UINT)(buffer, len(buffer))
    _require(0 < size < len(buffer))
    powershell = Path(buffer.value) / "WindowsPowerShell/v1.0/powershell.exe"
    completed = subprocess.run(
        [str(powershell), "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", ACL_SCRIPT],
        input=json.dumps(values), text=True, capture_output=True, timeout=25,
    )
    if completed.returncode:
        raise gg.GovernanceError("installed Windows ACL or local NTFS verification failed")


def _installation():
    _native()
    import winreg

    writer = _sid()
    _check_acl({"writer": writer})
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, BOOTSTRAP, 0,
                        winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as key:
        payload, kind = winreg.QueryValueEx(key, "Configuration")
        receipt_key, key_kind = winreg.QueryValueEx(key, "ReceiptKey")
    if kind != winreg.REG_SZ or key_kind != winreg.REG_BINARY:
        raise gg.GovernanceError("bootstrap requires literal protected configuration and binary receipt key")
    config = json.loads(payload)
    if (set(config) != {"format","registry","root","registry_id","revision","steward_sid","writer_sid",
                        "operators","rsa_modulus_hex"}
            or config["format"] != "gg3-o2-installed-windows/1" or config["writer_sid"] != writer):
        raise gg.GovernanceError("installed bootstrap or writer token differs from policy")
    trust = operation.Installation(Path(config["registry"]), Path(config["root"]), config["registry_id"],
        config["revision"], config["steward_sid"], writer, tuple(config["operators"]),
        int(config["rsa_modulus_hex"], 16), receipt_key)
    trust.verify_paths()
    _check_acl({"writer": writer, "steward": trust.steward_sid, "registry": str(trust.registry),
                "root": str(trust.root), "code": str(Path(__file__).resolve())})
    return trust


def _accept(operators):
    import _winapi
    from multiprocessing.connection import PipeConnection

    kernel, adv = _native()

    class SecurityAttributes(ctypes.Structure):
        _fields_ = [("length", w.DWORD), ("descriptor", w.LPVOID), ("inherit", w.BOOL)]

    if not operators or any(not operation.SID.fullmatch(sid) for sid in operators):
        raise gg.GovernanceError("named pipe needs explicit operator SIDs")
    # Grant clients read, write-data and write-attributes, without create-instance (append-data).
    sddl = "D:P(A;;GA;;;SY)(A;;GA;;;BA)" + "".join(f"(A;;0x120183;;;{sid})" for sid in operators)
    descriptor = w.LPVOID()
    convert = _function(adv, "ConvertStringSecurityDescriptorToSecurityDescriptorW",
                        [w.LPCWSTR,w.DWORD,ctypes.POINTER(w.LPVOID),ctypes.POINTER(w.ULONG)])
    _require(convert(sddl, 1, ctypes.byref(descriptor), None))
    attributes = SecurityAttributes(ctypes.sizeof(SecurityAttributes), descriptor, False)
    # PIPE_REJECT_REMOTE_CLIENTS. No pickle is ever read from clients.
    create = _function(kernel, "CreateNamedPipeW", [
        w.LPCWSTR, w.DWORD, w.DWORD, w.DWORD, w.DWORD, w.DWORD, w.DWORD, w.LPVOID], w.HANDLE)
    try:
        handle = create(PIPE, 0x40080003, 0xE, 1, 65536, 65536, 0, ctypes.byref(attributes))
        _require(handle not in (None, ctypes.c_void_p(-1).value))
    finally:
        _function(kernel, "LocalFree", [w.LPVOID], w.LPVOID)(descriptor)
    try:
        try:
            pending = _winapi.ConnectNamedPipe(handle, overlapped=True)
            pending.GetOverlappedResult(True)
        except OSError as exc:
            if exc.winerror != 535:  # Client connected before ConnectNamedPipe.
                raise
        return PipeConnection(handle)
    except BaseException:
        _function(kernel, "CloseHandle", [w.HANDLE])(handle)
        raise



def _connect():
    import _winapi
    from multiprocessing.connection import PipeConnection

    _winapi.WaitNamedPipe(PIPE, 3000)
    # SECURITY_SQOS_PRESENT | SECURITY_IDENTIFICATION permits only identity inspection.
    flags = _winapi.FILE_FLAG_OVERLAPPED | 0x00110000
    handle = _winapi.CreateFile(PIPE, 0x120183, 0, _winapi.NULL, _winapi.OPEN_EXISTING,
                                flags, _winapi.NULL)
    try:
        _winapi.SetNamedPipeHandleState(handle, _winapi.PIPE_READMODE_MESSAGE, None, None)
        return PipeConnection(handle)
    except BaseException:
        _winapi.CloseHandle(handle)
        raise


def _verify_server(pipe):
    import winreg

    _check_acl({"client": True})
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, CLIENT_BOOTSTRAP, 0,
                        winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as key:
        expected, kind = winreg.QueryValueEx(key, "WriterSid")
    if kind != winreg.REG_SZ or not operation.SID.fullmatch(expected):
        raise gg.GovernanceError("invalid pinned Windows broker principal")
    kernel, _ = _native()
    get_pid = _function(kernel, "GetNamedPipeServerProcessId", [w.HANDLE, ctypes.POINTER(w.ULONG)])
    pid = w.ULONG()
    _require(get_pid(pipe, ctypes.byref(pid)))
    process = _function(kernel, "OpenProcess", [w.DWORD,w.BOOL,w.DWORD], w.HANDLE)(0x1000, False, pid)
    _require(process)
    try:
        if _sid(process=process) != expected:
            raise gg.GovernanceError("connected Windows broker principal differs from the installation pin")
        current = w.ULONG()
        _require(get_pid(pipe, ctypes.byref(current)))
        if current.value != pid.value:
            raise gg.GovernanceError("connected Windows broker changed during authentication")
    finally:
        _function(kernel, "CloseHandle", [w.HANDLE])(process)


def _serve():
    # Check installation before opening the named pipe.
    trust = _installation()
    while True:
        with _accept(trust.operators) as connection:
            try:
                if not connection.poll(15):
                    continue
                packet = json.loads(connection.recv_bytes(MAX_REQUEST))
                caller = _sid(pipe=connection.fileno())
                trust = _installation()
                if caller not in trust.operators:
                    raise gg.GovernanceError("Windows caller is outside the installed operator allowlist")
                request = packet["request"]
                inputs = [base64.b64decode(packet[name], validate=True) for name in ("workbook","claims","base")]
                if any(len(data) > limit for data, limit in zip(inputs, FILE_LIMITS)):
                    raise gg.GovernanceError("operational input size limit exceeded")
                result = operation._run_verified(trust, caller, request, *inputs)
            except (TypeError, KeyError, ValueError, OSError, EOFError, RuntimeError, subprocess.SubprocessError):
                result = {"staged": None, "governance_errors": ["broker trust or request verification failed"]}
            try:
                connection.send_bytes(gg.encode(result))
            except (BrokenPipeError, EOFError, OSError):
                pass


def main(argv=None):
    parser = argparse.ArgumentParser(description="Use the installed local Windows KE6 update broker.")
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("serve", help="run under the installed broker principal")
    for action in ("dry-run", "commit"):
        command = commands.add_parser(action)
        for name in ("workbook", "claims", "base"):
            command.add_argument("--" + name, type=Path, required=True)
        command.add_argument("--grant", required=True)
        if action == "commit":
            command.add_argument("--plan", required=True)
    args = parser.parse_args(argv)
    try:
        _native()
        if args.action == "serve":
            _serve()
            return 0
        packet = {"request":{"action":args.action,"grant":args.grant,"plan":getattr(args,"plan",None)}}
        for name, limit in zip(("workbook","claims","base"), FILE_LIMITS):
            with getattr(args,name).open("rb") as stream:
                data = stream.read(limit + 1)
            if len(data) > limit:
                raise gg.GovernanceError("operational input size limit exceeded")
            packet[name] = base64.b64encode(data).decode("ascii")
        with _connect() as connection:
            _verify_server(connection.fileno())
            connection.send_bytes(gg.encode(packet))
            result = json.loads(connection.recv_bytes(MAX_REQUEST))
        print(json.dumps(result, ensure_ascii=True, indent=2))
        return 0 if result.get("dry_run") or (result.get("staged") or {}).get("status") in (
            "staged","existing") else 2
    except (ValueError, TypeError, AttributeError, KeyError, OSError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"Operational broker unavailable or refused: {exc}", file=sys.stderr)
        return 1
