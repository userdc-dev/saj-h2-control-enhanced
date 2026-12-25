#!/usr/bin/env bash
# One-repo, zero-YAML installer for SAJ H2 Control Enhanced + bundled Safe Monitor.
# Usage: bash scripts/install.sh /path/to/homeassistant/config [--control-only|--retire-legacy-dashboard]
set -euo pipefail
if [[ $# -lt 1 || $# -gt 2 || ! -d "$1" ]]; then
  echo "Usage: bash scripts/install.sh /path/to/homeassistant/config [--control-only|--retire-legacy-dashboard]" >&2
  exit 2
fi
HA_CONFIG="$(cd "$1" && pwd -P)"
if [[ $# -eq 2 && "$2" != "--control-only" && "$2" != "--retire-legacy-dashboard" ]]; then
  echo "Unsupported option: $2" >&2
  exit 2
fi
for tool in curl tar mktemp cp cmp; do
  command -v "$tool" >/dev/null || { echo "Missing required tool: $tool" >&2; exit 1; }
done
repo="saj-h2-control-enhanced"
archive=refs/heads/main
folder="$repo-main"
if [[ -n "${SAJ_COMMIT:-}" ]]; then
  [[ "$SAJ_COMMIT" =~ ^[0-9a-f]{40}$ ]] || { echo "Expected a full GitHub commit SHA" >&2; exit 2; }
  archive="$SAJ_COMMIT"
  folder="$repo-$SAJ_COMMIT"
fi
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
curl --fail --location --silent --show-error \
  "https://github.com/userdc-dev/$repo/archive/$archive.tar.gz" \
  --output "$tmp/repo.tar.gz"
mkdir -p "$tmp/download"
tar -xzf "$tmp/repo.tar.gz" -C "$tmp/download"
root="$tmp/download/$folder"
control_src="$root/custom_components/saj_h2_control_enhanced"
monitor_src="$root/bundled_components/saj_h2_safe"

# Validate all required files before changing any installation.
for item in "$control_src/manifest.json" "$control_src/__init__.py"; do
  [[ -f "$item" ]] || { echo "Incomplete controller archive: $item" >&2; exit 1; }
done
# Refuse a partial package before touching the installed controller.
card=frontend/saj-tou-dynamic-card.js
for file in "$card" frontend_setup.py dashboard_title.py; do
  [[ -s "$control_src/$file" ]] || { echo "Missing controller file: $file" >&2; exit 1; }
done
if [[ "${2:-}" != "--control-only" ]]; then
  for item in "$monitor_src/manifest.json" "$monitor_src/__init__.py" \
              "$monitor_src/const.py" "$monitor_src/sensor.py" \
              "$monitor_src/solar_forecast.py" "$monitor_src/solar_model.py"; do
    [[ -f "$item" ]] || { echo "Incomplete bundled Safe Monitor: $item" >&2; exit 1; }
  done
fi

components="$HA_CONFIG/custom_components"
mkdir -p "$components"
control_dest="$components/saj_h2_control_enhanced"
monitor_dest="$components/saj_h2_safe"

# Explicit offline migration; never edit live HA storage.
if [[ "${2:-}" == "--retire-legacy-dashboard" ]]; then
  command -v python3 >/dev/null || { echo "Missing python3" >&2; exit 1; }
  [[ "${SAJ_HA_STOPPED:-}" == "1" ]] || { echo "Stop Home Assistant first; set SAJ_HA_STOPPED=1 only when stopped." >&2; exit 1; }
  [[ -s "$root/scripts/retire_legacy_dashboard.py" ]] || { echo "Missing migration script" >&2; exit 1; }
  python3 "$root/scripts/retire_legacy_dashboard.py" "$HA_CONFIG" --ha-stopped
fi

# Preserve existing monitor files, except the explicitly retired dashboard function.
if [[ "${2:-}" != "--control-only" ]]; then
  if [[ -e "$monitor_dest" ]]; then
    echo "Existing SAJ H2 Safe Monitor detected; preserving it unchanged."
  else
    cp -a "$monitor_src" "$monitor_dest"
    echo "Installed bundled SAJ H2 Safe Monitor (read-only)."
  fi
else
  echo "Controller-only option selected; Safe Monitor left unchanged."
fi

if [[ -d "$control_dest" ]]; then
  backup="$HA_CONFIG/.saj-h2-backups/$(date +%Y%m%d-%H%M%S)"
  mkdir -p "$backup"
  cp -a "$control_dest" "$backup/saj_h2_control_enhanced"
  echo "Backed up existing controller code: $backup/saj_h2_control_enhanced"
fi
mkdir -p "$control_dest"
cp -a "$control_src/." "$control_dest/"
for file in manifest.json "$card" frontend_setup.py dashboard_title.py; do
  cmp "$control_src/$file" "$control_dest/$file" || { echo "Verify failed: $file" >&2; exit 1; }
done
echo "Installed/updated SAJ H2 Control Enhanced from THIS GitHub repository."
echo "Verified controller files in $control_dest"
grep -m1 '"version"' "$control_dest/manifest.json"
echo
echo "Restart Home Assistant using its normal service/UI."
if [[ "${2:-}" == "--control-only" ]]; then
  echo "Reopen SAJ TOU Control and check the version under Historic Data."
  exit 0
fi
echo "Open Settings → Devices & services → Add integration."
echo "1. If not already configured, add SAJ H2 Safe Monitor with your inverter IP."
echo "2. Add SAJ H2 Control Enhanced and select your monitor or enter the same IP."
echo "The SAJ TOU Control dashboard is created automatically."
echo "No configuration.yaml, Lovelace YAML or JS resource edits required."
echo "Restoring a code backup does not revert settings already written to the inverter."
