"""Index documents from one chosen folder through Semantic Engine."""

import argparse
from dataclasses import asdict, dataclass, field
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys


# Ported from Mesa v0.1.3, app/src-tauri/src/code_scope.rs. See LICENSE.Mesa.
PACKAGE_DIRS = frozenset({
    "node_modules", "bower_components", "jspm_packages", "site-packages", "dist-packages",
    "__pycache__", "__pypackages__", "Pods", "Carthage", "DerivedData", "dist-newstyle",
    "elm-stuff", "_opam", "_build", "zig-cache", "zig-out", "vcpkg_installed", "CMakeFiles", "_deps",
})
CACHE_MARKERS = ("conda-meta", "pyvenv.cfg", "CACHEDIR.TAG")
BUILD_MARKERS = {
    "target": ("Cargo.toml", "pom.xml"),
    "build": ("build.gradle", "build.gradle.kts", "settings.gradle", "settings.gradle.kts", "pubspec.yaml"),
    "deps": ("mix.exs",),
}
# Document formats supported by LOA's extractor. Automatic discovery skips
# extensionless files; the operator may still ingest a known text file directly.
DOCUMENTS = frozenset("""
    .txt .md .markdown .rst .log .tex .org .yaml .yml .ini .cfg .csv .tsv .json
    .xml .html .htm .rtf .doc .docx .odt .pdf .epub .eml
""".split())
MAX_FILES = 64
MAX_ENTRIES = 4096
MAX_DEPTH = 6
MAX_FILE_BYTES = 8 * 1024 * 1024
MAX_TOTAL_BYTES = 64 * 1024 * 1024


def excluded_directory(directory):
    if directory.name in PACKAGE_DIRS or any((directory / name).exists() for name in CACHE_MARKERS):
        return True
    if any((directory.parent / name).is_file() for name in BUILD_MARKERS.get(directory.name, ())):
        return True
    if directory.name == "vendor":
        return any((directory / marker).is_file() for marker in ("autoload.php", "modules.txt"))
    if directory.name == "bundle" and directory.parent.name == "vendor":
        return (directory.parent.parent / "Gemfile").is_file()
    if directory.name == "library" and directory.parent.name == "renv":
        return (directory.parent.parent / "renv.lock").is_file()
    return directory.name == "mod" and directory.parent.name == "pkg" and (directory / "cache/download").is_dir()


def semantic_command():
    configured = os.environ.get("RIDULIAN_SEMANTIC_ENGINE") or os.environ.get("RIDULIAN_LOA_SEMANTIC")
    if configured:
        candidates = [Path(configured)]
    else:
        data = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
        workspace = Path(__file__).resolve().parent.parent
        candidates = []
        for name in ("semantic-engine", "loa-semantic"):
            candidates.append(workspace / name)
            installed = shutil.which(name)
            if installed:
                candidates.append(Path(installed))
            candidates.append(data / "loa-workspace/current/semantic" / name)
    for candidate in candidates:
        if candidate.is_absolute() and candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    raise ValueError("Install Semantic Engine or set RIDULIAN_SEMANTIC_ENGINE to its absolute executable path.")


def semantic_argv():
    result = [semantic_command()]
    config = os.environ.get("RIDULIAN_SEMANTIC_CONFIG")
    if config:
        result.extend(["--config", config])
    return result


@dataclass
class Scan:
    discovered: int = 0
    indexed: int = 0
    skipped: int = 0
    failed: int = 0
    limited: bool = False
    reasons: list = field(default_factory=list)
    errors: list = field(default_factory=list)

    def limit(self, reason):
        self.limited = True
        if reason not in self.reasons:
            self.reasons.append(reason)

    def error(self, message):
        self.failed += 1
        if len(self.errors) < 10:
            self.errors.append(str(message)[:350])


def discover(root, result):
    """Collect bounded candidates in directory order, without following links."""
    pending = [(root, 0)]
    root_device = root.stat().st_dev
    entries_seen = bytes_found = 0
    while pending:
        directory, depth = pending.pop()
        try:
            if directory.resolve(strict=True) != directory or not directory.is_relative_to(root):
                continue
            if directory != root and excluded_directory(directory):
                continue
            subdirs = []
            with os.scandir(directory) as entries:
                for entry in entries:
                    if entries_seen >= MAX_ENTRIES:
                        result.limit(f"Reached the {MAX_ENTRIES:,}-entry scan limit. Select a smaller folder.")
                        return
                    entries_seen += 1
                    if entry.name.startswith(".") or entry.is_symlink():
                        continue
                    path = Path(entry.path)
                    try:
                        info = entry.stat(follow_symlinks=False)
                    except OSError as exc:
                        result.error(f"{path.name}: {exc.strerror}")
                        continue
                    if info.st_dev != root_device:
                        continue
                    if stat.S_ISDIR(info.st_mode):
                        if depth < MAX_DEPTH:
                            subdirs.append((path, depth + 1))
                        else:
                            result.limit(f"Stopped at {MAX_DEPTH} levels below the selected folder.")
                        continue
                    if not stat.S_ISREG(info.st_mode) or path.suffix.lower() not in DOCUMENTS:
                        continue
                    if info.st_size > MAX_FILE_BYTES:
                        result.limit("Some documents exceed the 8 MiB per-file limit.")
                        continue
                    if result.discovered >= MAX_FILES or bytes_found + info.st_size > MAX_TOTAL_BYTES:
                        result.limit("Reached the 64-document or 64 MiB limit. Select a smaller folder.")
                        return
                    result.discovered += 1
                    bytes_found += info.st_size
                    yield path
            pending.extend(sorted(subdirs, reverse=True))
        except OSError as exc:
            result.error(f"{directory}: {exc.strerror}")


def check_result(args, timeout):
    completed = subprocess.run(args, stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace",
                               capture_output=True, timeout=timeout)
    if completed.returncode:
        raise ValueError(completed.stderr.strip()[:350] or "Semantic Engine returned an error.")
    return completed.stdout


def index_folder(selected):
    result = Scan()
    try:
        root = Path(selected).expanduser().resolve(strict=True)
        root_info = root.stat()
        if not stat.S_ISDIR(root_info.st_mode):
            raise ValueError("Choose a local folder to index.")
        identity = f"{root_info.st_dev}:{root_info.st_ino}"
        cli = semantic_argv()
        help_text = check_result([*cli, "ingest", "--help"], 15)
        if "--folder-identity" not in help_text or "--if-changed" not in help_text:
            raise ValueError("Update Semantic Engine to a release supporting ingest --folder-identity and --if-changed.")
        check_result([*cli, "status"], 15)
        for path in discover(root, result):
            try:
                receipt = json.loads(check_result(
                    [*cli, "ingest", "--folder", str(root), "--folder-identity", identity,
                     "--if-changed", "--", str(path)], 300))
                if not isinstance(receipt, dict) or receipt.get("path") != str(path):
                    raise ValueError("Semantic Engine returned an unexpected document receipt.")
                if receipt.get("unchanged"):
                    result.skipped += 1
                elif receipt.get("skipped"):
                    reason = receipt.get("reason") or "Skipped by Semantic Engine."
                    if reason == "manual_tags":
                        reason = "Changed document has manual tags. Reconcile its tags before replacing the indexed copy."
                    result.error(f"{path.name}: {reason}")
                else:
                    result.indexed += 1
            except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
                result.error(f"{path.name}: {exc}")
    except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as exc:
        result.error(str(exc))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    result = index_folder(parser.parse_args().folder)
    print(json.dumps(asdict(result), ensure_ascii=False))
    return int(bool(result.failed or result.limited))


if __name__ == "__main__":
    sys.exit(main())
