"""Write the arXiv source archive, or check its files against the working tree."""
import argparse
import gzip
import io
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ARCHIVE = ROOT / "arxiv-source.tar.gz"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    files = [ROOT / "main.tex", *sorted((ROOT / "figures").glob("*.pdf"))]
    sources = {p.relative_to(ROOT).as_posix():p.read_bytes() for p in files}
    if args.check:
        with tarfile.open(ARCHIVE) as archive:
            assert archive.getnames() == list(sources)
            for name, data in sources.items():
                assert archive.extractfile(name).read() == data, name
        print("Source archive matches manuscript and all figures.")
        return
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w", format=tarfile.USTAR_FORMAT) as archive:
        for name, data in sources.items():
            entry = tarfile.TarInfo(name)
            entry.size = len(data)
            archive.addfile(entry, io.BytesIO(data))
    ARCHIVE.write_bytes(gzip.compress(buffer.getvalue(), mtime=0))


if __name__ == "__main__":
    main()
