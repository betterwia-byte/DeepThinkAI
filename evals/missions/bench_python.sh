#!/bin/sh
# The bench's Python 3.12 (SlopCodeBench's version), outside the person's configuration: no system install, no PATH or
# profile change. Removing the folder removes it. Refuses an archive whose SHA-256 or GitHub build attestation fails.
#   evals/missions/bench_python.sh            -> prints the folder (default: $TMPDIR/deepthinkai-bench-python)
set -e
TAG=20261201
ASSET="cpython-3.12.16+${TAG}-aarch64-apple-darwin-install_only.tar.gz"
SHA=0e261d16dc690890b864c7e4895dd353b2b90d53177822ad3c16c5949e1417c2
PYTEST=8.4.2
tmp=$(python3 -c "import os,tempfile;print(os.path.realpath(tempfile.gettempdir()))")
dir=${DT_BENCH_PYTHON_DIR:-$tmp/deepthinkai-bench-python}
mkdir -p "$dir/dl"
if [ ! -x "$dir/py312/python/bin/python3.12" ]; then
  [ -f "$dir/dl/$ASSET" ] || gh release download "$TAG" -R astral-sh/python-build-standalone -p "$ASSET" -D "$dir/dl"
  got=$(shasum -a 256 "$dir/dl/$ASSET" | awk '{print $1}')
  [ "$got" = "$SHA" ] || { echo "empreinte SHA-256 inattendue : $got" >&2; exit 1; }
  gh attestation verify "$dir/dl/$ASSET" -R astral-sh/python-build-standalone >/dev/null \
    || { echo "attestation GitHub non vérifiée" >&2; exit 1; }
  mkdir -p "$dir/py312" && tar -xzf "$dir/dl/$ASSET" -C "$dir/py312"
fi
if [ ! -d "$dir/pylib312/pytest" ]; then
  "$dir/py312/python/bin/python3.12" -m pip install -q --target "$dir/pylib312" --only-binary :all: --no-compile "pytest==$PYTEST"
fi
echo "$dir"
