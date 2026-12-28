"""Build a Linux package and deliver it using the signed-in Azure CLI."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def package(stage, wheels):
    if not wheels.is_dir():
        subprocess.run([sys.executable, "-m", "pip", "install",
            "-r", str(ROOT/"requirements.txt"), "--only-binary=:all:",
            "--platform", "manylinux2014_x86_64", "--platform", "manylinux_2_28_x86_64",
            "--implementation","cp","--python-version","3.12",
            "--ignore-installed","--no-compile","--target",str(wheels)],check=True)
    archive = stage/"vellum.zip"
    with zipfile.ZipFile(archive,"w",zipfile.ZIP_DEFLATED,compresslevel=4) as z:
        for rel in ("function_app.py","labels.py","web.py","editor.py",
                    "cloud.py","collection.py","collection.sql","host.json","requirements.txt"):
            z.write(ROOT/rel,rel)
        for name in ("static","templates","examples"):
            for f in sorted((ROOT/name).glob("*")):
                if f.is_file():
                    z.write(f,f.relative_to(ROOT).as_posix())
        for f in wheels.rglob("*"):
            if f.is_file() and "__pycache__" not in f.parts:
                z.write(f,".python_packages/lib/site-packages/"+f.relative_to(wheels).as_posix())
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        assert any(f.endswith("azure/cosmos/__init__.py") for f in z.namelist())
        assert any(f.endswith("_duckdb.abi3.so") for f in z.namelist())
    print("Linux package verified",archive.stat().st_size,flush=True)
    return archive


def deploy(archive):
    az = shutil.which("az")
    target = os.environ["TARGET_SUBSCRIPTION"]
    current = subprocess.check_output([az,"account","show","--query","id","-o","tsv"],text=True)
    if current.strip().lower()!=target.lower():
        raise RuntimeError("Select the intended subscription before applying.")
    cmd = [az,"functionapp","deployment","source","config-zip",
           "--subscription",target,"-g",os.environ["TARGET_GROUP"],
           "-n",os.environ["TARGET_APP"],"--src",str(archive),
           "--build-remote","false","--timeout","420","--only-show-errors","-o","none"]
    for delay in (35,50,90):
        time.sleep(delay)
        if subprocess.run(cmd).returncode == 0:
            print("Published",os.environ["TARGET_REVISION"])
            return
    raise RuntimeError("Deployment did not complete. Inspect the deployment log.")


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(os.environ.get("VELLUM_BUILD",tmp))
        deploy(package(Path(tmp),base/"linux"))
