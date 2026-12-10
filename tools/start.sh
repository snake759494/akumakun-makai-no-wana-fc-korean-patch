#!/bin/bash
# start interactive emulator: start.sh rom
cd /y; taskkill //F //IM EmuHawk.exe >/dev/null 2>&1
rm -f log.txt; : > cmd.txt
(cd bizhawk; ./EmuHawk.exe --lua=Y:/drv.lua "Y:/$1" >/dev/null 2>&1 &)
