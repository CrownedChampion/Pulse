"""Offline command-line sandbox for signed Pulse applications."""

import ctypes
import errno
import fcntl
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import stat
import subprocess
import tempfile


DENY = (
    "bpf", "perf_event_open", "ptrace", "process_vm_readv", "process_vm_writev",
    "userfaultfd", "io_uring_setup", "io_uring_enter", "io_uring_register",
    "keyctl", "add_key", "request_key", "kexec_load", "kexec_file_load",
    "init_module", "finit_module", "delete_module", "mount", "umount2",
    "fsopen", "fsconfig", "fsmount", "fspick", "move_mount", "open_tree",
    "mount_setattr", "open_by_handle_at", "reboot", "swapon", "swapoff",
)


def seccomp_filter(output):
    lib = ctypes.CDLL("libseccomp.so.2")
    lib.seccomp_init.argtypes = [ctypes.c_uint32]
    lib.seccomp_init.restype = ctypes.c_void_p
    lib.seccomp_release.argtypes = [ctypes.c_void_p]
    lib.seccomp_syscall_resolve_name.argtypes = [ctypes.c_char_p]
    lib.seccomp_rule_add.argtypes = [
        ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int, ctypes.c_uint,
    ]
    lib.seccomp_export_bpf.argtypes = [ctypes.c_void_p, ctypes.c_int]
    context = lib.seccomp_init(0x7FFF0000)
    if not context:
        raise RuntimeError("Could not initialize seccomp")
    try:
        for name in DENY:
            number = lib.seccomp_syscall_resolve_name(name.encode("ascii"))
            if number == -1:
                raise RuntimeError(f"libseccomp lacks required syscall {name}")
            if lib.seccomp_rule_add(context, 0x00050000 | errno.EPERM, number, 0):
                raise RuntimeError(f"Could not install seccomp rule for {name}")
        if lib.seccomp_export_bpf(context, output.fileno()):
            raise RuntimeError("Could not export seccomp rules")
        output.seek(0)
    finally:
        lib.seccomp_release(context)


def open_regular_file(path, *, follow_symlinks=True):
    flags = os.O_PATH if follow_symlinks else os.O_PATH | os.O_NOFOLLOW
    pinned = os.open(path, flags)
    try:
        if not stat.S_ISREG(os.fstat(pinned).st_mode):
            raise ValueError(f"Expected a regular file: {path}")
        # Reopen the checked inode without resolving the caller's path again.
        readable = os.open(f"/proc/self/fd/{pinned}", os.O_RDONLY | os.O_NONBLOCK)
        return os.fdopen(readable, "rb")
    finally:
        os.close(pinned)


def bounded_file(path, limit):
    with open_regular_file(path) as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f"File exceeds size limit: {path}")
    return data


def unique_fields(pairs):
    fields = {}
    for key, value in pairs:
        if key in fields:
            raise ValueError(f"Duplicate manifest field: {key}")
        fields[key] = value
    return fields


def verify_manifest(manifest, signature, trust_key):
    raw = bounded_file(manifest, 16 * 1024)
    sig = bounded_file(signature, 4096)
    key = bounded_file(trust_key, 16 * 1024)
    with tempfile.TemporaryDirectory(prefix="pulse-manifest-") as temp:
        local = Path(temp)
        for name, data in (("manifest", raw), ("signature", sig), ("key", key)):
            (local / name).write_bytes(data)
        env = {"PATH": "/usr/bin", "LANG": "C"}
        key_format = subprocess.run(
            ["/usr/bin/openssl", "pkey", "-pubin", "-in", str(local / "key"), "-outform", "DER"],
            capture_output=True, timeout=10, check=False, env=env,
        )
        ed25519_public_key_prefix = bytes.fromhex("302a300506032b6570032100")
        if (key_format.returncode or len(key_format.stdout) != 44
                or not key_format.stdout.startswith(ed25519_public_key_prefix)):
            raise ValueError("Expected an Ed25519 public key")
        result = subprocess.run(
            ["/usr/bin/openssl", "pkeyutl", "-verify", "-pubin", "-rawin",
             "-inkey", str(local / "key"), "-in", str(local / "manifest"),
             "-sigfile", str(local / "signature")],
            capture_output=True, timeout=10, check=False, env=env,
        )
        if result.returncode != 0:
            raise ValueError("Application manifest signature verification failed")
    manifest = json.loads(raw, object_pairs_hook=unique_fields)
    if not isinstance(manifest, dict) or set(manifest) != {"schema", "app_id", "sha256"}:
        raise ValueError("Expected manifest fields schema, app_id, and sha256")
    if type(manifest["schema"]) is not int or manifest["schema"] != 1:
        raise ValueError("Unsupported manifest schema")
    for field, pattern in (("app_id", r"[A-Za-z][A-Za-z0-9_.-]{0,95}"),
                           ("sha256", r"[0-9a-f]{64}")):
        if not isinstance(manifest[field], str) or not re.fullmatch(pattern, manifest[field]):
            raise ValueError(f"Invalid manifest field: {field}")
    return manifest


def launch(program, manifest_path, signature, trust_key, arguments):
    if platform.machine() != "x86_64" or os.geteuid() == 0:
        raise ValueError("Pulse Guard requires an unprivileged amd64 user")
    manifest = verify_manifest(manifest_path, signature, trust_key)
    max_bytes = 128 * 1024 * 1024
    with open_regular_file(program, follow_symlinks=False) as source:
        memory_fd = os.memfd_create("pulse-app", os.MFD_ALLOW_SEALING | os.MFD_CLOEXEC)
        with os.fdopen(memory_fd, "w+b") as program_data, tempfile.TemporaryFile() as rule_data:
            digest = hashlib.sha256()
            size = 0
            for chunk in iter(lambda: source.read(1024 * 1024), b""):
                size += len(chunk)
                if size > max_bytes:
                    raise ValueError("Application program exceeds size limit")
                digest.update(chunk)
                program_data.write(chunk)
            if digest.hexdigest() != manifest["sha256"]:
                raise ValueError("Application program digest does not match signed manifest")
            program_data.flush()
            fcntl.fcntl(
                memory_fd, fcntl.F_ADD_SEALS,
                fcntl.F_SEAL_SEAL | fcntl.F_SEAL_WRITE | fcntl.F_SEAL_GROW | fcntl.F_SEAL_SHRINK,
            )
            program_data.seek(0)
            seccomp_filter(rule_data)
            command = [
                "/usr/bin/bwrap", "--unshare-all", "--unshare-user", "--disable-userns",
                "--assert-userns-disabled",
                "--new-session", "--die-with-parent", "--cap-drop", "ALL",
                "--clearenv", "--setenv", "PATH", "/usr/bin", "--setenv", "HOME", "/tmp",
                "--ro-bind", "/usr", "/usr", "--symlink", "usr/lib", "/lib",
                "--symlink", "usr/lib64", "/lib64", "--symlink", "usr/bin", "/bin",
                "--proc", "/proc", "--dev", "/dev", "--size", "67108864",
                "--tmpfs", "/tmp", "--dir", "/app", "--chdir", "/tmp",
                "--perms", "0555", "--ro-bind-data", str(memory_fd), "/app/program",
                "--seccomp", str(rule_data.fileno()), "--", "/app/program", *arguments,
            ]
            return subprocess.run(
                command, stdin=subprocess.DEVNULL,
                pass_fds=(memory_fd, rule_data.fileno()), check=False,
                env={"PATH": "/usr/bin", "LANG": "C"},
            ).returncode
