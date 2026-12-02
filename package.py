"""Build the Ridulian Debian package for Nemo."""

from pathlib import Path
import shutil
import subprocess
import tempfile


SOURCE = Path(__file__).resolve().parent
VERSION = "0.3.0"
CONTROL = f"""Package: ridulian
Version: {VERSION}
Architecture: all
Section: utils
Priority: optional
Maintainer: Ridulian maintainers <root@localhost>
Depends: ridulian-index (>= 0.3.0), nemo, nemo-python | python-nemo, gir1.2-nemo-3.0, python3 (>= 3.11), python3-gi, gir1.2-gtk-3.0
Description: Search local documents by meaning from the Nemo file manager
 Open a folder-scoped search dialog in Nemo and index a bounded set of
 documents with Semantic Engine and InferenceD.
"""


def build():
    dist = SOURCE / "dist"
    dist.mkdir(exist_ok=True)
    name = f"ridulian_{VERSION}_all.deb"
    with tempfile.TemporaryDirectory(dir=dist) as staging:
        work = Path(staging)
        root = work / "package"
        files = {
            "usr/lib/python3/dist-packages/ridulian": ("__init__.py", "search_window.py", "index_folder.py"),
            "usr/share/applications": ("ridulian.desktop",),
            "usr/share/nemo/actions": ("search-by-meaning-here.nemo_action", "search-by-meaning-folder.nemo_action"),
            "usr/share/nemo-python/extensions": ("ridulian_nemo.py",),
            "usr/share/doc/ridulian": ("README.md", "UPSTREAM.md", "LICENSE.Mesa", "LICENSE"),
        }
        for folder, names in files.items():
            parent = root / folder
            parent.mkdir(parents=True)
            for source in names:
                target = parent / source
                shutil.copyfile(SOURCE / source, target)
                target.chmod(0o755 if source == "search_window.py" else 0o644)
        launcher = root / "usr/bin/ridulian"
        launcher.parent.mkdir()
        launcher.symlink_to("../lib/python3/dist-packages/ridulian/search_window.py")
        control = root / "DEBIAN/control"
        control.parent.mkdir()
        control.write_text(CONTROL, encoding="utf-8")
        control.chmod(0o644)
        for directory in [root, *root.rglob("*")]:
            if directory.is_dir():
                directory.chmod(0o755)
        subprocess.run(["dpkg-deb", "--root-owner-group", "--build", root, work / name], check=True)
        (work / name).replace(dist / name)
    return dist / name


if __name__ == "__main__":
    print(build())
