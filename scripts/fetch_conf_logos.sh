#!/usr/bin/env bash
# One-time: copy ESPN's conference logos into logos/ under readable names.
set -e
B=https://a.espncdn.com/i/teamlogos/ncaa_conf/500
while read -r name file; do
  [ -z "$name" ] && continue
  curl -fsSL "$B/$file.png" -o "logos/$name.png" && echo "ok $name" || echo "MISSING $name ($file)"
done <<'L'
acc acc
american american
america-east america_east
asun atlantic_sun
atlantic-10 atlantic_10
big-12 big_12
big-east big_east
big-sky big_sky
big-south big_south
big-ten big_ten
big-west big_west
caa caa
conference-usa conference_usa
fbs-independents fbs_independents
fcs-independents fcs_independents
horizon horizon
ivy-league ivy
maac maac
mac mid_american
meac meac
missouri-valley missouri_valley
mountain-west mountain_west
nec northeast
ovc ohio_valley
pac-12 pac_12
patriot-league patriot_league
pioneer pioneer
sec sec
socon southern
southland southland
summit-league summit_league
sun-belt sun_belt
swac swac
uac uac
wac wac
wcc west_coast
L
