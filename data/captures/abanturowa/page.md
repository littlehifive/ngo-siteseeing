# ABANTU for Development

- id: `abanturowa`
- url: https://abantu-rowa.com/cgi-sys/defaultwebpage.cgi
- title: Default Web Site Page
- html lang: None
- page height: 900 px (first screen is y < 900)
- captured: 2026-12-22T02:19:34+00:00

## Segments (screenshots in data/raw/abanturowa/seg/)

- `s0` y 0 to 900 (first screen, before scrolling)

## Blocks

Format: id | y | font px, heading, region | text. `->lN` marks text that is a link label.

b1 | y=19 | 126px main | SORRY!
b2 | y=182 | 18px main | If you are the owner of this website, please contact your hosting provider: webmaster@abantu-rowa.com
b3 | y=228 | 18px main | It is possible you have reached this page because:
b4 | y=466 | 14px main | The IP address has changed.
b5 | y=486 | 14px main | The IP address for this domain may have changed recently. Check your DNS settings to verify that the domain is set up correctly. It may take 8-24 hours for DNS changes to propagate. It may be possible to restore access to this site by following these instructions for clearing your dns cache.
b6 | y=466 | 14px main | There has been a server misconfiguration.
b7 | y=506 | 14px main | You must verify that your hosting provider has the correct IP address configured for your Apache settings and DNS records. A restart of Apache may be required for new settings to take effect.
b8 | y=466 | 14px main | The site may have moved to a different server.
b9 | y=506 | 14px main | The URL for this domain may have changed or the hosting provider may have moved the account to a different server.
b10 | y=775 | 10px footer ->l3 | Copyright © 2026 cPanel, L.L.C.

## Links and buttons

Format: id | y | region, kind | label -> target

### main

l1 | y=182 | link | webmaster@abantu-rowa.com -> mailto:
l2 | y=606 | link | following these instructions -> go.cpanel.net/cleardnscache

### footer

l3 | y=756 | link | Copyright © 2026 cPanel, L.L.C. -> cpanel.net

## Images

Format: id | y | size | region, kind | alt text | file name

i1 | y=321 | 128x128 | main img | (no alt) | IP_changed.png
i2 | y=321 | 128x128 | main img | (no alt) | server_misconfigured.png
i3 | y=321 | 128x128 | main img | (no alt) | server_moved.png
i4 | y=749 | 95x20 | footer img ->l3 | cPanel, L.L.C. | powered_by_cpanel.svg
i5 | y=271 | 1440x418 | main background | (no alt) | error-bg-left.png
