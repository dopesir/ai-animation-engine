#!/bin/bash
# Double-click this on a Mac. (Windows: "1 Set up.bat")
cd "$(dirname "$0")" || exit 1
for p in python3.13 python3.12 python3.11 /Library/Frameworks/Python.framework/Versions/3.1[123]/bin/python3 /opt/homebrew/bin/python3.1[123] python3; do
  if command -v "$p" >/dev/null 2>&1 && "$p" -c 'import sys; sys.exit(not (3, 11) <= sys.version_info[:2] <= (3, 13))' >/dev/null 2>&1; then
    "$p" setup.py "$@"
    echo; read -r -p "  Press Enter to close this window. "
    exit
  fi
done
echo
echo "  This Mac has no Python 3.11 to 3.13 yet. The engine needs it (free, about 70 MB)."
echo "  I open the page of python.org: take the macOS installer of Python 3.13, install it, then double-click this file again."
open "https://www.python.org/downloads/macos/"
read -r -p "  Press Enter to close this window. "
