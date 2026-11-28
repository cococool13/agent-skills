#!/bin/zsh
# Create or check a SimSlim simulator with Cohen's default profile.
#   slim-sim.sh create [name] [device-type] [runtime]   new sim -> stock clone backup -> slim -> doctor -> measure
#   slim-sim.sh check  <udid>                            boot if needed, verify profile, doctor, measure
# Only ever touches sims it creates or the UDID you pass.
set -euo pipefail
DIR=${0:A:h}; PROFILE="$DIR/profile.json"
REQUIRES=push,storekit,app-store,universal-links,screen-time,widgets,wallet,maps

check() {
  local u=$1
  simslim list --booted | grep -q "$u" || simslim boot "$u"
  simslim verify "$u" --profile "$PROFILE"
  simslim doctor "$u" --requires "$REQUIRES"
  simslim measure "$u"
}

case ${1:-} in
  create)
    name=${2:-"Slim iPhone 17"}; type=${3:-com.apple.CoreSimulator.SimDeviceType.iPhone-17}
    rt=${4:-$(xcrun simctl list runtimes -j | python3 -c 'import json,sys; r=[x for x in json.load(sys.stdin)["runtimes"] if x["platform"]=="iOS" and x["isAvailable"]]; print(sorted(r,key=lambda x:[int(p) for p in x["version"].split(".")])[-1]["identifier"])')}
    u=$(xcrun simctl create "$name" "$type" "$rt"); echo "created $name $u ($rt)"
    simslim boot "$u"; sleep 120; echo "stock: $(simslim measure "$u")"
    simslim clone "$u" "$name (stock backup)"
    simslim on "$u" --profile "$PROFILE"
    sleep 120; check "$u" ;;
  check) check "${2:?udid}" ;;
  *) sed -n 2,5p "$0"; exit 1 ;;
esac
