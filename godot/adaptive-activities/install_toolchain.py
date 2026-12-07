"""Descarga portable desde Godot oficial y verifica SHA-512 antes de extraer."""
import hashlib
import json
from pathlib import Path
import tempfile
from urllib.request import Request, urlopen
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / "private" / "toolchain" / "godot"


def fetch(url):
    return urlopen(Request(url, headers={"User-Agent": "Aprendo-Toolchain/1.0"}), timeout=90)


def install():
    version = "4.7.2-stable"
    base = "https://api.github.com/repos/godotengine/godot-builds/releases/"
    with fetch(base + "tags/" + version) as response:
        release = json.load(response)
    assets = {asset["name"]: asset for asset in release["assets"]}
    editor = next(name for name in assets if name.endswith("_win64.exe.zip") and "mono" not in name)
    templates = next(name for name in assets if name.endswith("_export_templates.tpz") and "mono" not in name)
    checksums = next(name for name in assets if "SHA512" in name.upper())
    with fetch(assets[checksums]["browser_download_url"]) as response:
        sums = response.read().decode("utf-8")
    expected = {line.split()[-1].lstrip("*"): line.split()[0].lower() for line in sums.splitlines() if len(line.split()) == 2}
    DEST.mkdir(parents=True, exist_ok=True)
    (DEST / "_sc_").touch()
    metadata = {"version": version, "release": release["html_url"], "downloads": {}}
    with tempfile.TemporaryDirectory(prefix="aprendo-godot-download-") as temporary:
        for name in (editor, templates):
            print(json.dumps({"downloading": name, "bytes": assets[name]["size"]}), flush=True)
            path = Path(temporary) / name
            digest = hashlib.sha512()
            with fetch(assets[name]["browser_download_url"]) as response, path.open("wb") as output:
                while chunk := response.read(1024 * 1024):
                    digest.update(chunk)
                    output.write(chunk)
            if digest.hexdigest() != expected[name]:
                raise RuntimeError("La descarga no coincide con SHA-512 oficial.")
            metadata["downloads"][name] = {"sha512": digest.hexdigest(), "url": assets[name]["browser_download_url"]}
            with ZipFile(path) as archive:
                for member in archive.infolist():
                    basename = Path(member.filename).name
                    selected = (name == editor and basename.endswith(".exe")) or (
                        name == templates and basename in {"web_nothreads_release.zip", "web_nothreads_debug.zip", "web_release.zip", "web_debug.zip"}
                    )
                    if selected:
                        target = DEST / basename
                        with archive.open(member) as source, target.open("wb") as output:
                            while chunk := source.read(1024 * 1024):
                                output.write(chunk)
                        print(json.dumps({"installed": basename, "bytes": target.stat().st_size}), flush=True)
    (DEST / "installation.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(json.dumps({"ready": str(DEST), "version": version}), flush=True)


if __name__ == "__main__":
    install()
