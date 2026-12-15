#!/bin/sh
# Prints the field route (Save Data 40 -> Julia Islands). The load list is newest first and every test battle
# adds a save, so the number of down presses = saves newer than Save Data 40 (folder _39).
SD="$(dirname "$0")/../captures/rpcs3/dev_hdd0/home/00000001/savedata"
N=$(ls -t "$SD" | grep BLJS10184_SAVEDATA | grep -n "_39$" | cut -d: -f1); N=$((N-1))
sed "s/key:down:0.3:7/key:down:0.3:$N/" "$(dirname "$0")/../work/route_field40.txt"
