"""Run Blender with project-local preferences and a pinned MPFB extension."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile


root = Path(__file__).resolve().parents[2]
work_root = root / "tmp" / "blender-proof"
work_root.mkdir(parents=True, exist_ok=True)
session = Path(tempfile.mkdtemp(prefix="session-", dir=work_root))
extension = session / "extension-repo" / "mpfb"
extension.mkdir(parents=True)
with zipfile.ZipFile(root / "art/red/resources/add-on-mpfb-v2.0.18.zip") as archive:
    archive.extractall(extension)

env = os.environ.copy()
for name, path in {
    "BLENDER_USER_RESOURCES": session / "user",
    "BLENDER_USER_CONFIG": session / "user/config",
    "BLENDER_USER_SCRIPTS": session / "user/scripts",
    "BLENDER_USER_EXTENSIONS": session / "user/extensions",
    "BLENDER_USER_DATAFILES": session / "user/datafiles",
    "XDG_CACHE_HOME": work_root / "cache",
    "MESA_SHADER_CACHE_DIR": work_root / "cache/mesa",
    "TMPDIR": session / "tmp",
}.items():
    path.mkdir(parents=True, exist_ok=True)
    env[name] = str(path)
env["RED_PROOF_EXTENSION_REPO"] = str(extension.parent)
env["RED_PROOF_OUTPUT"] = str(root / "art/red/output")

command = [
    "blender", "--background", "--factory-startup", "--offline-mode",
    "--gpu-backend", "opengl", "--threads", "4", "--python-exit-code", "1",
    "--python", str(root / "art/red/build_proof.py"), "--", *sys.argv[1:],
]
print(f"Isolated Blender session: {session}", flush=True)
with (session / "blender.log").open("w") as log:
    process = subprocess.Popen(
        command, cwd=root, env=env, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, text=True,
    )
    try:
        for line in process.stdout:
            print(line, end="", flush=True)
            log.write(line)
        result = process.wait()
    except KeyboardInterrupt:
        process.terminate()
        process.wait()
        raise
if result:
    raise SystemExit(f"Blender failed with status {result}. Log: {session / 'blender.log'}")

# Reopen with another fresh profile so MPFB registration cannot mask missing dependencies.
reopen_env = env.copy()
for name, suffix in {
    "BLENDER_USER_RESOURCES": "",
    "BLENDER_USER_CONFIG": "config",
    "BLENDER_USER_SCRIPTS": "scripts",
    "BLENDER_USER_EXTENSIONS": "extensions",
    "BLENDER_USER_DATAFILES": "datafiles",
}.items():
    path = session / "reopen-user" / suffix
    path.mkdir(parents=True, exist_ok=True)
    reopen_env[name] = str(path)
subprocess.run([
    "blender", "--background", "--factory-startup", "--offline-mode", "--threads", "4",
    "--python-exit-code", "1", str(root / "art/red/output/red-proof.blend"),
    "--python", str(root / "art/red/verify_saved.py"),
], cwd=root, env=reopen_env, check=True)
