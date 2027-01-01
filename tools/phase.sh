#!/usr/bin/env bash
# Prints the sky phase for a Singapore clock time given as HHMM (for example 0645).
# Singapore's sunrise and sunset stay close to 7am and 7pm all year.
#
#   06:30 to 07:29  dawn
#   07:30 to 18:29  day
#   18:30 to 19:29  dusk
#   19:30 to 06:29  night

set -euo pipefail

hhmm="${1:?usage: phase.sh HHMM}"
t=$((10#$hhmm))

if   [ "$t" -ge 630 ]  && [ "$t" -lt 730 ];  then echo dawn
elif [ "$t" -ge 730 ]  && [ "$t" -lt 1830 ]; then echo day
elif [ "$t" -ge 1830 ] && [ "$t" -lt 1930 ]; then echo dusk
else echo night
fi
