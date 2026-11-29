"""Build a static Infon Explorer site into a fresh directory. See public-explorer.md."""
import argparse
import hashlib
from io import BytesIO
from pathlib import Path
import tarfile
from urllib.request import urlopen
from zipfile import ZIP_DEFLATED, ZipFile

HERE = Path(__file__).resolve().parent
VERSION = "314.0.8"
DOWNLOADS = {
    "pyodide.tgz": (f"https://registry.npmjs.org/pyodide/-/pyodide-{VERSION}.tgz",
                    "9a52704e0ae5b07aaacb8e4fed9f1658e8024694a078695ea45ac79dee4cefcb"),
    "PYODIDE-LICENSE": (f"https://raw.githubusercontent.com/pyodide/pyodide/{VERSION}/LICENSE",
                        "1f256ecad192880510e84ad60474eab7589218784b9a50bc7ceee34c2b91f1d5"),
    "PYTHON-LICENSE": ("https://raw.githubusercontent.com/python/cpython/v3.14.2/LICENSE",
                       "b0e25a78cffb43f4d92de8b61ccfa1f1f98ecbc22330b54b5251e7b6ba010231"),
}
# Publish reviewed project files only. Local databases, caches and environment files
# never enter either the web directory or the downloadable archive.
SOURCE = (
    "infTester.py", "additive_sections.py", "additive_decompose.py", "multiplicative_decompose.py",
    "infon_model.py", "infon_ghosts.py", "prefix_sections.py", "explorer.py", "browser_runner.py",
    "build_public.py", "test_infTester.py", "test_explorer.py", "test_public_explorer.py",
    "additive-decomposition-findings.md",
    "public-explorer.md", "web/index.html", "web/compare.html", "web/app.js", "web/compare.js",
    "web/style.css", "web/browser-client.js", "web/browser-worker.js",
)


def dependency(name, cache):
    url, digest = DOWNLOADS[name]
    if cache and (cache / name).is_file():
        data = (cache / name).read_bytes()
    else:
        with urlopen(url, timeout=60) as response:
            data = response.read()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Unexpected checksum for {name}")
    return data


def hosted_html(name, base=""):
    html = (HERE / "web" / name).read_text(encoding="utf-8")
    html = html.replace('<html lang="en">', '<html lang="en" data-browser-runner>')
    if base:
        html = html.replace("<head>", f'<head>\n  <base href="{base}">')
    return html.replace("Local workspace", "Runs in your browser")


def build(output, cache):
    output.mkdir(parents=True, exist_ok=False)
    assets = output / "assets"
    source = assets / "infonTester"
    (source / "web").mkdir(parents=True)
    with ZipFile(assets / "infonTester.zip", "w", ZIP_DEFLATED) as archive:
        for name in SOURCE:
            data = (HERE / name).read_bytes()
            archive.writestr("infonTester/" + name, data)
            (source / name).write_bytes(data)
    (source / ".htaccess").write_text('Options -Indexes -ExecCGI -MultiViews\n'
                                      '<FilesMatch "\\.py$">\n  SetHandler default-handler\n'
                                      '  ForceType text/plain\n</FilesMatch>\n')
    for template, page in (("index.html", "explorer.html"), ("compare.html", "explorer-compare.html")):
        (source / "web" / template).write_text(hosted_html(template), encoding="utf-8")
        (output / page).write_text(hosted_html(template, "./assets/infonTester/web/"), encoding="utf-8")

    runtime = assets / f"pyodide-{VERSION}"
    runtime.mkdir()
    with tarfile.open(fileobj=BytesIO(dependency("pyodide.tgz", cache)), mode="r:gz") as package:
        for name in ("pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "pyodide-lock.json", "python_stdlib.zip"):
            (runtime / name).write_bytes(package.extractfile("package/" + name).read())
    for name in ("PYODIDE-LICENSE", "PYTHON-LICENSE"):
        (runtime / name).write_bytes(dependency(name, cache))
    (runtime / ".htaccess").write_text("Options -Indexes -ExecCGI\nAddType text/javascript .mjs\n"
                                       "AddType application/wasm .wasm\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--cache", type=Path, help="directory of previously downloaded runtime files")
    args = parser.parse_args()
    build(args.output, args.cache)
