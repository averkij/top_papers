"""Build the GitHub Pages payload without changing the generation checkout."""

import argparse
import io
import os
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath

from PIL import Image, ImageOps

EXCLUDED = {
    ("assets", "json"), ("assets", "img_data"), ("logs",), ("log.txt",),
    (".github",), ("scripts", "build_pages.py"), ("scripts", "check_schedule.py"), ("tests",),
}
COVER_DIRS = {("img",), ("assets", "pdf", "title_img")}
MAX_COVER_EDGE = 640
MAX_SITE_BYTES = 1_000_000_000


def excluded(parts):
    return any(parts[:len(prefix)] == prefix for prefix in EXCLUDED)


def resize_cover(source, target):
    try:
        with Image.open(source) as image:
            if image.format != "JPEG" or max(image.size) <= MAX_COVER_EDGE:
                return False
            cover = ImageOps.exif_transpose(image)
            cover.thumbnail((MAX_COVER_EDGE, MAX_COVER_EDGE), Image.Resampling.LANCZOS)
            encoded = io.BytesIO()
            metadata = {k: cover.info[k] for k in ("icc_profile",) if cover.info.get(k)}
            cover.save(encoded, "JPEG", quality=75, optimize=True, progressive=True, **metadata)
    except (OSError, Image.DecompressionBombError) as error:
        print(f"::warning::Keeping cover {source.name}: {error}")
        return False

    if encoded.tell() >= source.stat().st_size:
        return False
    target.write_bytes(encoded.getvalue())
    return True


def build_pages(repo, output):
    repo, output = repo.resolve(), output.resolve()
    if output == repo or repo in output.parents:
        raise ValueError("The output must be outside the source checkout")

    tracked = subprocess.check_output(["git", "ls-files", "-z", "--cached"], cwd=repo)
    paths = [PurePosixPath(os.fsdecode(p)) for p in tracked.split(b"\0") if p]
    output.mkdir(parents=True, exist_ok=False)
    paths = [path for path in paths if not excluded(path.parts)]

    def stage(relative):
        source, target = repo / relative, output / relative
        if source.is_symlink() or repo not in source.resolve().parents or not source.is_file():
            raise ValueError(f"Expected a regular tracked file: {relative}")
        target.parent.mkdir(parents=True, exist_ok=True)
        is_cover = any(relative.parts[:len(prefix)] == prefix for prefix in COVER_DIRS)
        resized = (is_cover and relative.suffix.lower() in {".jpg", ".jpeg"}
                   and resize_cover(source, target))
        if not resized:
            shutil.copyfile(source, target)
        return resized, target.stat().st_size

    # Pillow releases the GIL during JPEG work. Bound concurrent decodes to
    # keep memory use predictable on the Pages runner.
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(stage, paths))
    files = len(results)
    resized = sum(result[0] for result in results)
    total = sum(result[1] for result in results)

    if not (output / "index.html").is_file():
        raise ValueError("The Pages payload has no index.html")
    print(f"Pages payload: {total:,} bytes in {files:,} files; {resized:,} covers resized.")
    if total > MAX_SITE_BYTES:
        print("::warning::The uncompressed site exceeds GitHub Pages' 1 GB site limit.")
    return files, resized, total


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path("."))
    parser.add_argument("--output", type=Path, required=True, help="A new directory outside the checkout")
    args = parser.parse_args()
    build_pages(args.repo, args.output)
