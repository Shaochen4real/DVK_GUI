# Clean build artifacts (safe, repo-only)
$ErrorActionPreference = "SilentlyContinue"
$root = Join-Path $PSScriptRoot ".."

# Remove standard build directories
Remove-Item -Recurse -Force (Join-Path $root "dist") 2>$null
Remove-Item -Recurse -Force (Join-Path $root "build") 2>$null

# Remove Nuitka cache directories using wildcard patterns
Get-ChildItem -Path $root -Directory -Filter "*.build" | Remove-Item -Recurse -Force 2>$null
Get-ChildItem -Path $root -Directory -Filter "*.onefile-build" | Remove-Item -Recurse -Force 2>$null
Get-ChildItem -Path $root -Directory -Filter "*.dist" | Remove-Item -Recurse -Force 2>$null

Write-Host "Clean complete."
