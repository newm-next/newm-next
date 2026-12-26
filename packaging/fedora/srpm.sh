#!/bin/bash
# srpm.sh OUTDIR: Create a source package from the current commit (what is not committed is left out)
set -euo pipefail
outdir=$(realpath "$1")
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
# The checkout might belong to somebody else
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0='*'

version=$(sed -n "s/^ *version='\(.*\)',/\1/p" setup.py)
dir=newm-next-$version
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

# Icons of the shell, Fedora has no package for this font
icons=https://raw.githubusercontent.com/google/material-design-icons/10ecc14790612ca8fd164e3f4ffe9c16fc50d5b7
curl -sSfL --retry 3 -o "$work/MaterialSymbolsRounded.ttf" "$icons/variablefont/MaterialSymbolsRounded%5BFILL%2CGRAD%2Copsz%2Cwght%5D.ttf"
curl -sSfL --retry 3 -o "$work/LICENSE.icons" "$icons/LICENSE"
echo "7e74e36533ccee12c2b81e75bfcf3ccf123d3bb7e7e46d65d94445f23db0c97c  $work/MaterialSymbolsRounded.ttf" | sha256sum -c --quiet

git archive --prefix="$dir/" -o "$work/$dir.tar.gz" HEAD
sed "s/@VERSION@/$version/" packaging/fedora/newm-next.spec > "$work/newm-next.spec"
rpmbuild -bs --define "_sourcedir $work" --define "_srcrpmdir $outdir" "$work/newm-next.spec"
