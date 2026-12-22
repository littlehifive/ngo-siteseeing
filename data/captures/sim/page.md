# Serving In Mission

- id: `sim`
- url: https://www.sim.org/landing/?display=1
- title: 
- html lang: None
- page height: 900 px (first screen is y < 900)
- captured: 2026-12-22T03:35:51+00:00

## Segments (screenshots in data/raw/sim/seg/)

- `s0` y 0 to 900 (first screen, before scrolling)

## Blocks

Format: id | y | font px, heading, region | text. `->lN` marks text that is a link label.

b1 | y=207 | 46px h1 main | It looks like you're in the USA
b2 | y=282 | 18px main | Where would you like to go?
b3 | y=587 | 24px main ->l2 | Take me to the SIM USA website
b4 | y=587 | 24px main ->l3 | Take me to the SIM Global website

## Links and buttons

Format: id | y | region, kind | label -> target

### main

l1 | y=102 | link | SIM International -> /
l2 | y=346 | link | Take me to the SIM USA website -> simusa.org
l3 | y=346 | link | Take me to the SIM Global website -> /

## Images

Format: id | y | size | region, kind | alt text | file name

i1 | y=102 | 216x78 | main img ->l1 | SIM International | Image-Mark_SIM_By-Prayer_Red_Updated.png
