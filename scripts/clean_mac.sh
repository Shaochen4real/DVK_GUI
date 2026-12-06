#!/bin/bash
# Clean build artifacts for macOS (safe, repo-only)
ROOT="$(dirname "$0")/.."

# Remove standard build directories
rm -rf "$ROOT/dist" "$ROOT/build"

# Remove Nuitka cache directories
find "$ROOT" -maxdepth 1 -type d -name "*.build" -exec rm -rf {} + 2>/dev/null
find "$ROOT" -maxdepth 1 -type d -name "*.onefile-build" -exec rm -rf {} + 2>/dev/null
find "$ROOT" -maxdepth 1 -type d -name "*.dist" -exec rm -rf {} + 2>/dev/null

# Remove generated ICNS icon
rm -f "$ROOT/icon/PPMLlogo.icns"

echo "Clean complete."
