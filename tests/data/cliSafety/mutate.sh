#!/bin/bash
# Write one marker line when --confirm or -y is set.
# Without either flag the target file is left unchanged. --yes is rejected.
set -euo pipefail

if [[ $# -lt 1 ]]; then
    echo "Usage: mutate.sh <file> [--confirm|-y]" >&2
    exit 2
fi

target="$1"
shift
confirm=0
for arg in "$@"; do
    if [[ "$arg" == "--yes" ]]; then
        echo "--yes is obsolete. Use --confirm or -y to apply changes. The default is a preview." >&2
        exit 2
    fi
    if [[ "$arg" == "--confirm" || "$arg" == "-y" ]]; then
        confirm=1
        continue
    fi
    echo "Unknown argument: $arg" >&2
    exit 2
done

if [[ "$confirm" -eq 0 ]]; then
    echo "preview: would write $target" >&2
    exit 0
fi

printf 'applied\n' >"$target"
