"""Build the German BOS learning notes without leaving LaTeX cache files in the repo."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--figures", action="store_true", help="Recreate figures from local raw data and fields.")
    args = parser.parse_args()
    source_dir = Path(__file__).resolve().parent
    stem = "BOS_Software_Erklaerung_DE"
    if args.figures:
        subprocess.run([sys.executable, str(source_dir / "make_figures.py")], check=True)
    if shutil.which("pdflatex") is None:
        parser.error("pdflatex is required (TeX Live with German babel, tcolorbox and TikZ).")
    with TemporaryDirectory(prefix="bos-software-pdf-", dir="/tmp") as folder:
        build_dir = Path(folder)
        for _ in range(3):
            result = subprocess.run(
                ["pdflatex", "-interaction=nonstopmode", "-halt-on-error",
                 f"-output-directory={build_dir}", f"{stem}.tex"],
                cwd=source_dir, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            )
            if result.returncode:
                print(result.stdout[-8000:], file=sys.stderr)
                raise SystemExit(result.returncode)
        log = (build_dir / f"{stem}.log").read_text()
        problems = [line for line in log.splitlines()
                    if "Overfull" in line or "undefined references" in line
                    or "Rerun to get" in line]
        if problems:
            print("PDF layout/reference checks failed:\n" + "\n".join(problems), file=sys.stderr)
            raise SystemExit(1)
        output = source_dir.parent / f"{stem}.pdf"
        shutil.copy2(build_dir / f"{stem}.pdf", output)
    print(f"Saved {output} ({output.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
