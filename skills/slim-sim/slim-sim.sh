#!/bin/zsh
# Create or check a SimSlim simulator with Cohen's default profile.
#   slim-sim.sh create [name] [device-type] [runtime]   new sim -> slim -> verify -> doctor -> measure -> shutdown
#   slim-sim.sh check  <udid>                            boot if needed, verify profile, doctor, measure (shuts down if it booted it)
# Only ever touches sims it creates or the UDID you pass.
set -euo pipefail
DIR=${0:A:h}; PROFILE="$DIR/profile.json"
REQUIRES=push,storekit,app-store,universal-links,screen-time,widgets,wallet,maps

wait_ready() {
  local u=$1 timeout=${2:-120} elapsed=0
  while (( elapsed < timeout )); do
    if simslim list --booted 2>/dev/null | grep -Fq "$u" && \
       xcrun simctl spawn "$u" launchctl print system >/dev/null 2>&1; then
      return 0
    fi
    sleep 2
    elapsed=$((elapsed + 2))
  done
  echo "slim-sim: simulator $u did not become ready within ${timeout}s" >&2
  return 1
}

latest_ios_runtime() {
  xcrun simctl list runtimes -j | python3 -c '
import json, sys
runtimes = [x for x in json.load(sys.stdin).get("runtimes", []) if x.get("platform") == "iOS" and x.get("isAvailable")]
if not runtimes:
    sys.stderr.write("slim-sim: no available iOS simulator runtimes found. Install one in Xcode Settings > Components.\n")
    sys.exit(1)
print(sorted(runtimes, key=lambda x: [int(p) for p in x["version"].split(".")])[-1]["identifier"])
'
}

check() {
  local u=$1 was_booted=0
  if simslim list --booted 2>/dev/null | grep -Fq "$u"; then
    was_booted=1
  else
    simslim boot "$u"
    wait_ready "$u" 120
  fi
  local rc=0
  {
    simslim verify "$u" --profile "$PROFILE"
    simslim doctor "$u" --requires "$REQUIRES"
    simslim measure "$u"
  } || rc=$?
  if (( ! was_booted )); then
    xcrun simctl shutdown "$u" 2>/dev/null || true
  fi
  return $rc
}

case ${1:-} in
  create)
    name=${2:-"Slim iPhone 17"}; type=${3:-com.apple.CoreSimulator.SimDeviceType.iPhone-17}
    rt=${4:-$(latest_ios_runtime)}
    u=$(xcrun simctl create "$name" "$type" "$rt"); echo "created $name $u ($rt)"
    simslim boot "$u"
    wait_ready "$u" 120
    echo "stock: $(simslim measure "$u")"
    simslim on "$u" --profile "$PROFILE"
    wait_ready "$u" 120
    check "$u"
    xcrun simctl shutdown "$u" 2>/dev/null || true ;;
  check) check "${2:?udid}" ;;
  *) sed -n 2,5p "$0"; exit 1 ;;
esac
