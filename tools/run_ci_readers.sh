#!/usr/bin/env bash
# Run from the checkout being measured. Standard output is reader JSONL.
set -euo pipefail

reader_python="$1"
rpm_python="${2:-/usr/bin/python3}"
maven_bin="$(readlink -f "$(command -v mvn)")"
composer_phar="$(command -v composer)"

{
  go version
  rustc --version
  ruby -rbundler -e 'puts Bundler::VERSION'
  php --version
  composer --no-plugins --no-scripts --version
  dpkg-query --version
  "$rpm_python" -I -c 'import rpm; print("librpm", rpm.__version__)'
  java -version
  mvn -B --version
  node --version
  npm --version
  "$(dirname "$reader_python")/uv" --version
  npm ci --prefix tools/pnpm-reader --ignore-scripts --no-audit --no-fund
  npm ci --prefix tools/yarn-reader --ignore-scripts --no-audit --no-fund
  cargo build --locked --manifest-path tools/cargo-reader/Cargo.toml
  (
    cd tools/nuget-reader
    dotnet --version
    dotnet build
  )
} >&2

exec "$reader_python" tools/verify_native.py --details --rattler --debian --pnpm --yarn-berry --yarn-classic \
  --rpm-python "$rpm_python" \
  --cargo-reader tools/cargo-reader/target/debug/read-corpus-locks \
  --nuget-reader tools/nuget-reader/bin/Debug/net10.0/NuGetReader.dll \
  --composer-phar "$composer_phar" \
  --maven-home "${maven_bin%/bin/mvn}"
