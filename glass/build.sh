#!/bin/bash
# Builds app/glass.node for Intel and Apple silicon. Needs a Mac with Xcode 26 and Node.
set -euo pipefail; cd "$(dirname "$0")"
xcrun clang++ -std=c++17 -O2 -fobjc-arc -bundle -undefined dynamic_lookup -arch x86_64 -arch arm64 -mmacosx-version-min=12.0 \
  -I "$(dirname "$(dirname "$(node -p process.execPath)")")/include/node" -framework AppKit -o ../app/glass.node glass.mm
strip -x ../app/glass.node; codesign --force -s - ../app/glass.node; file ../app/glass.node
