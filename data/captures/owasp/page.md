# OWASP

- id: `owasp`
- url: https://owasp.org/
- title: OWASP Foundation - The Open Source Foundation for Application Security
- meta description: OWASP is the nonprofit behind the Top 10, ASVS, ZAP, and hundreds more free application security projects. Explore our tools, standards, local chapters, global events, and news from a community of 250+ chapters worldwide.
- html lang: en
- page height: 7959 px (first screen is y < 900)
- captured: 2026-12-22T03:23:07+00:00
- 35 text blocks were off-screen horizontally (carousel slides not showing) and are omitted

## Segments (screenshots in data/raw/owasp/seg/)

- `s0` y 0 to 900 (first screen, before scrolling)
- `s1` y 900 to 2700
- `s2` y 2700 to 4500
- `s3` y 4500 to 6300
- `s4` y 6300 to 7959

## Blocks

Format: id | y | font px, heading, region | text. `->lN` marks text that is a link label.

b1 | y=30 | 14px nav ->l2 | Home
b2 | y=30 | 14px nav ->l3 | Projects
b3 | y=30 | 14px nav ->l4 | Chapters
b4 | y=30 | 14px nav ->l5 | Events
b5 | y=30 | 14px nav ->l6 | Meetings
b6 | y=30 | 14px nav ->l7 | News
b7 | y=30 | 14px nav ->l8 | About
b8 | y=30 | 14px header ->l10 | Sign in
b9 | y=30 | 14px header ->l11 | Donate
b10 | y=202 | 64px h1 main | Explore the World of
b11 | y=290 | 64px h1 main | Cyber
b12 | y=290 | 64px h1 main | Security
b13 | y=394 | 18px main | Empowering a global community to build secure software through open-source tools, expert education, and collaborative innovation — free for everyone, everywhere.
b14 | y=542 | 14px main ->l13 | Explore OWASP Projects
b15 | y=542 | 14px main ->l14 | Join the Community
b16 | y=542 | 14px main ->l15 | Become a Corporate Supporter
b17 | y=844 | 56px main | 21-25
b18 | y=856 | 16px main | JUN
b19 | y=876 | 16px main | 2027

---- end of first screen (y = 900) in reading order; later blocks may still have small y ----

b20 | y=924 | 56px h2 main | OWASP Global AppSec EU (Vienna) 2027
b21 | y=1009 | 24px main | Vienna, Austria
b22 | y=1071 | 18px main | From June 21-25, 2027, join 900+ cybersecurity experts at the legendary Austria Center in Vienna, Austria for an event like no other. This year's reimagined conference promises to ignite your passion for security with world class keynotes, newly designed tracks, OWASP Project Demo Lab, interactive PODS, and mobile…
b23 | y=1280 | 16px main ->l16 | Register Now
b24 | y=1280 | 16px main ->l17 | More Info
b25 | y=862 | 16px main | TBA
b26 | y=1587 | 60px h2 main | Latest News
b27 | y=1669 | 20px main | Stay updated with OWASP announcements, events, and community highlights.
b28 | y=1815 | 18px main ->l18 | DependencyTrack 5.0 released!
b29 | y=1846 | 14px main ->l18 | OWASP Dependency-Track, the open source platform that organizations use to identify and reduce risk in the software supply chain, today announced the general availability of version 5.0. Developed under the codename Hyades, v5 is the most extensive redesign since the platform’s inception. It rebuilds how Dependency-Track scales, survives failure, and reasons about risk, while keeping the workflows teams already rely on.
b30 | y=2014 | 14px main | Lauren Thomas
b31 | y=2166 | 30px h3 main | DependencyTrack 5.0 released!
b32 | y=2216 | 18px main | OWASP Dependency-Track, the open source platform that organizations use to identify and reduce risk in the software supply chain, today announced the general availability of version 5.0. Developed under the codename Hyades, v5 is the most extensive redesign since the platform’s inception. It rebuilds how Dependency-Track scales, survives failure, and reasons about risk, while keeping the workflows teams already rely on.
b33 | y=2400 | 16px main | Horizontal scaling and active/active high availability. Stateless API server instances coordinate through PostgreSQL alone, with no message broker and no peer to peer networking, so a cluster can span availability zones and scale up or down without reconfiguration.
b34 | y=2544 | 16px main | Processing that survives crashes. An embedded durable execution engine resumes bill of materials processing, vulnerability analysis, and notification delivery from the exact step they reached, and retries failed steps automatically with backoff instead of waiting for someone to trigger them again.
b35 | y=2688 | 16px main | Software supply chain integrity verification. Dependency-Track now flags components whose published hashes do not match what the upstream package registry served, catching typosquatting and registry side tampering, a class of attack that v4 left to tools further down the pipeline.
b36 | y=2832 | 16px main | Smarter, expression based policies. A new policy engine built on Common Expression Language (CEL) powers component policies, vulnerability policies that can automatically audit or suppress findings before they reach analysts, and notification filters that can match on any field of an event, such as firing only at or above a chosen severity.
b37 | y=2976 | 16px main | One database, fewer failure modes. v5 standardizes on PostgreSQL and moves search, caching, and metrics into the database. The local search index disappears, along with the index corruption and disk space failures that came with it, and metrics become a proper time series with bounded retention.
b38 | y=3120 | 16px main | Built for operations. A dedicated management endpoint exposes Prometheus metrics and Kubernetes style liveness and readiness probes on their own port, integration secrets are centralized behind a pluggable provider for easier rotation and audit, and pluggable file storage supports shared volumes or S3 compatible object storage.
b39 | y=3264 | 16px main | Governance and data lifecycle. Portfolio access control graduates out of beta with bounded overhead at scale, and configurable retention keeps inactive project versions and time series metrics from growing without bound.
b40 | y=3390 | 14px main ->l19 | Continue Reading
b41 | y=3657 | 16px main | GSoC 2026
b42 | y=3691 | 60px h2 main | What's on Deck?
b43 | y=3782 | 18px main | Contributors will get hands-on experience improving and expanding some of OWASP's most vital tools:
b44 | y=3931 | 16px h3 main ->l20 | Juice Shop
b45 | y=3974 | 16px main ->l20 | A globally-used, intentionally insecure web app for security training.
b46 | y=3931 | 16px h3 main ->l21 | Nettacker
b47 | y=3974 | 16px main ->l21 | A fast, automated network scanner built for vulnerability detection.
b48 | y=3931 | 16px h3 main ->l22 | Offensive Web Testing Framework
b49 | y=3974 | 16px main ->l22 | A smart framework for streamlined penetration testing.
b50 | y=3931 | 16px h3 main ->l23 | Bug Logging Tool (BLT)
b51 | y=3974 | 16px main ->l23 | A next-gen bug tracker focused on gamification to incentivize bug and security reporting.
b52 | y=4087 | 16px h3 main ->l24 | Nest
b53 | y=4130 | 16px main ->l24 | Core infrastructure to power and enable the OWASP projects and contributors ecosystem.
b54 | y=4087 | 16px h3 main ->l25 | PyGoat
b55 | y=4130 | 16px main ->l25 | A Python-based sandbox for learning and exposing security flaws in modern stacks.
b56 | y=4087 | 16px h3 main ->l26 | OpenCRE
b57 | y=4130 | 16px main ->l26 | A collaborative cybersecurity knowledge base & reference system.
b58 | y=4319 | 56px h2 main | Upcoming Events
b59 | y=4413 | 16px main | Stay connected with the global AppSec community through OWASP's upcoming conferences, chapter meetups, and training sessions.
b60 | y=4427 | 14px main ->l27 | See All Events
b61 | y=4796 | 40px main | 6
b62 | y=4790 | 14px main | Jan
b63 | y=4810 | 14px main | 6:00 PM GMT+0
b64 | y=4831 | 12px main | Ends 01/06/2027
b65 | y=4867 | 24px h3 main ->l29 | Developer - Security Forum -> Creating and using an HTTP policy
b66 | y=4968 | 14px main ->l30 | More Info
b67 | y=4968 | 14px main ->l31 | Register Now
b68 | y=4796 | 40px main | 3
b69 | y=4790 | 14px main | Apr
b70 | y=4810 | 14px main | 9:00 AM EDT
b71 | y=4831 | 12px main | Ends 04/03/2027
b72 | y=4867 | 24px h3 main ->l33 | Boston Application Security Conference (BASC) 2027
b73 | y=4968 | 14px main ->l34 | More Info
b74 | y=4968 | 14px main ->l35 | Register Now
b75 | y=4796 | 40px main | 21
b76 | y=4790 | 14px main | Jun
b77 | y=4810 | 14px main | 9:00 AM GMT+2
b78 | y=4831 | 12px main | Ends 06/25/2027
b79 | y=4867 | 24px h3 main ->l37 | OWASP Global AppSec EU (Vienna) 2027
b80 | y=4968 | 14px main ->l38 | More Info
b81 | y=4968 | 14px main ->l39 | Register Now
b82 | y=5300 | 48px h2 main | Join the OWASP Community
b83 | y=5383 | 16px main | Connect with developers and security professionals worldwide. Contribute to open-source projects building the future of application security.
b84 | y=5511 | 16px main ->l40 | Become a Member
b85 | y=5744 | 32px main | Corporate Supporters
b86 | y=5823 | 28px h3 main | Corporate Supporter Spotlight: Guardsquare
b87 | y=5882 | 16px main | Guardsquare offers the most complete approach to mobile application security on the market. Guardsquare's software integrates seamlessly across the development cycle: from app security testing to code hardening to real-time visibility into the threat landscape. Guardsquare products provide enhanced mobile application security from early in the development process through publication. More than 900 customers worldwide across all major industries rely on Guardsquare to help them identify security risks and protect their mobile applications against reverse engineering and tampering. Learn more at www.guardsquare.com.
b88 | y=7035 | 14px main ->l84 | Become a Corporate Supporter
b89 | y=7035 | 14px main ->l85 | Meet our Corporate Supporters
b90 | y=7035 | 14px main ->l86 | Jobs Board
b91 | y=7385 | 14px main | OWASP is a nonprofit foundation improving software security through open-source projects, global communities, and education. All resources are free and open to everyone.
b92 | y=7197 | 16px main | Quick Links
b93 | y=7238 | 20px main ->l87 | Awards
b94 | y=7276 | 20px main ->l88 | Chapters
b95 | y=7314 | 20px main ->l89 | Community
b96 | y=7352 | 20px main ->l90 | Contact
b97 | y=7390 | 20px main ->l91 | Corporate Supporters
b98 | y=7428 | 20px main ->l92 | Events
b99 | y=7466 | 20px main ->l93 | Jobs Board
b100 | y=7504 | 20px main ->l94 | News
b101 | y=7542 | 20px main ->l95 | OWASP Community
b102 | y=7580 | 20px main ->l96 | Projects
b103 | y=7618 | 20px main ->l97 | Security
b104 | y=7656 | 20px main ->l98 | Staff
b105 | y=7694 | 20px main ->l99 | OWASP Merch
b106 | y=7197 | 16px main | Legal & Governance
b107 | y=7238 | 20px main ->l100 | About OWASP
b108 | y=7276 | 20px main ->l101 | Board
b109 | y=7314 | 20px main ->l102 | Board EU
b110 | y=7352 | 20px main ->l103 | Finance (all documents)
b111 | y=7390 | 20px main ->l104 | Finance & Governance
b112 | y=7428 | 20px main ->l105 | Policies
b113 | y=7466 | 20px main ->l106 | Impact Report 2025
b114 | y=7504 | 20px main ->l107 | Strategic Plan 2026
b115 | y=7197 | 16px main | Socials
b116 | y=7238 | 20px main ->l108 | Bluesky
b117 | y=7276 | 20px main ->l109 | GitHub
b118 | y=7314 | 20px main ->l110 | LinkedIn
b119 | y=7352 | 20px main ->l111 | Mastodon
b120 | y=7390 | 20px main ->l112 | Slack
b121 | y=7428 | 20px main ->l113 | X
b122 | y=7466 | 20px main ->l114 | YouTube
b123 | y=7765 | 14px main ->l115 | Make a Donation
b124 | y=7765 | 14px main ->l116 | Join Now
b125 | y=7765 | 14px main ->l117 | Join Slack
b126 | y=7862 | 12px main | OWASP, the OWASP logo, and Global AppSec are registered trademarks and AppSec Days, AppSec California, AppSec Cali, SnowFROC, OWASP Boston Application Security Conference, and LASCON are trademarks of the OWASP Foundation, Inc.
b127 | y=7878 | 12px main | © 2026, OWASP Foundation Inc. All rights reserved.

## Links and buttons

Format: id | y | region, kind | label -> target

### header

l1 | y=20 | link | OWASP home -> /
l9 | y=20 | button | Theme: Light. Switch to Dark.
l10 | y=20 | link | Sign in -> /auth/sign-in
l11 | y=20 | link | Donate -> /donate
l12 | y=20 | button | Open search

### nav

l2 | y=20 | link | Home -> /
l3 | y=20 | link | Projects -> /projects
l4 | y=20 | link | Chapters -> /chapters
l5 | y=20 | link | Events -> /events
l6 | y=20 | link | Meetings -> /meetings
l7 | y=20 | link | News -> /news
l8 | y=20 | link | About -> /about

### main

l13 | y=529 | button | Explore OWASP Projects
l14 | y=529 | button | Join the Community
l15 | y=529 | button | Become a Corporate Supporter
l16 | y=1264 | link | Register Now -> owasp.glueup.com/event/owasp-global-appsec-eu-vienna-2027-203782/
l17 | y=1264 | link | More Info -> owasp.glueup.com/event/owasp-global-appsec-eu-vienna-2027-203782/
l18 | y=1789 | button | DependencyTrack 5.0 released! OWASP Dependency-Track, the open source platform that organizations us
l19 | y=3376 | link | Continue Reading -> /news
l20 | y=3917 | link | Juice Shop A globally-used, intentionally insecure web app for security training. -> /projects/juice-shop
l21 | y=3917 | link | Nettacker A fast, automated network scanner built for vulnerability detection. -> /projects/nettacker
l22 | y=3917 | link | Offensive Web Testing Framework A smart framework for streamlined penetration testing. -> /projects/owtf
l23 | y=3917 | link | Bug Logging Tool (BLT) A next-gen bug tracker focused on gamification to incentivize bug and securit -> /projects/blt
l24 | y=4073 | link | Nest Core infrastructure to power and enable the OWASP projects and contributors ecosystem. -> /projects/nest
l25 | y=4073 | link | PyGoat A Python-based sandbox for learning and exposing security flaws in modern stacks. -> /projects/pygoat
l26 | y=4073 | link | OpenCRE A collaborative cybersecurity knowledge base & reference system. -> /projects/opencre
l27 | y=4413 | link | See All Events -> /events
l28 | y=4526 | link | Developer - Security Forum -> Creating and using an HTTP policy -> /events/99cc0dd5-665e-4185-b773-a5d9183e3af2
l29 | y=4867 | link | Developer - Security Forum -> Creating and using an HTTP policy -> /events/99cc0dd5-665e-4185-b773-a5d9183e3af2
l30 | y=4954 | link | More Info -> /events/99cc0dd5-665e-4185-b773-a5d9183e3af2
l31 | y=4954 | link | Register Now -> us06web.zoom.us/j/6849042961
l32 | y=4526 | link | Boston Application Security Conference (BASC) 2027 -> basconf.org
l33 | y=4867 | link | Boston Application Security Conference (BASC) 2027 -> basconf.org
l34 | y=4954 | link | More Info -> basconf.org
l35 | y=4954 | link | Register Now -> basconf.org
l36 | y=4526 | link | OWASP Global AppSec EU (Vienna) 2027 -> owasp.glueup.com/event/owasp-global-appsec-eu-vienna-2027-203782/
l37 | y=4867 | link | OWASP Global AppSec EU (Vienna) 2027 -> owasp.glueup.com/event/owasp-global-appsec-eu-vienna-2027-203782/
l38 | y=4954 | link | More Info -> owasp.glueup.com/event/owasp-global-appsec-eu-vienna-2027-203782/
l39 | y=4954 | link | Register Now -> owasp.glueup.com/event/owasp-global-appsec-eu-vienna-2027-203782/
l40 | y=5495 | link | Become a Member -> owasp.glueup.com/organization/6727/memberships
l41 | y=5881 | link | Visit Guardsquare website -> guardsquare.com
l42 | y=6077 | link | Visit SerpApi website -> serpapi.com
l43 | y=6077 | link | Visit InfoSecMap website -> infosecmap.com
l44 | y=6077 | link | Visit Secure Code Warrior website -> securecodewarrior.com
l45 | y=6077 | link | Visit Bloomberg website -> bloomberg.com/company/values/tech-at-bloomberg/
l46 | y=6077 | link | Visit Digital.ai website -> digital.ai
l47 | y=6181 | link | Visit Atlassian website -> atlassian.com
l48 | y=6181 | link | Visit Clover Security website -> clover.security
l49 | y=6181 | link | Visit 7ASecurity website -> 7asecurity.com
l50 | y=6181 | link | Visit Salesforce website -> salesforce.com
l51 | y=6181 | link | Visit SecureFlag website -> secureflag.com
l52 | y=6285 | link | Visit Adobe website -> trust.adobe.com
l53 | y=6285 | link | Visit Aikido website -> aikido.dev
l54 | y=6285 | link | Visit Semgrep website -> semgrep.dev
l55 | y=6285 | link | Visit BDO website -> bdo.global/en-gb/services/advisory/cybersecurity
l56 | y=6285 | link | Visit Security Journey website -> securityjourney.com
l57 | y=6389 | link | Visit GitGuardian website -> gitguardian.com
l58 | y=6389 | link | Visit Trent AI website -> trent.ai
l59 | y=6389 | link | Visit Private.Ki website -> private.ki/en/
l60 | y=6389 | link | Visit DefectDojo website -> defectdojo.com
l61 | y=6389 | link | Visit Borg website -> borghq.io
l62 | y=6493 | link | Visit ThreatModeler website -> threatmodeler.ai
l63 | y=6493 | link | Visit TryHackMe website -> tryhackme.com
l64 | y=6493 | link | Visit OrcaRouter website -> orcarouter.ai
l65 | y=6493 | link | Visit Oligo Security website -> oligo.security
l66 | y=6493 | link | Visit Red Hat website -> redhat.com
l67 | y=6597 | link | Visit Approov website -> approov.io
l68 | y=6597 | link | Visit Invadel website -> invadel.com
l69 | y=6597 | link | Visit Raxis website -> raxis.com
l70 | y=6597 | link | Visit SDS Ltd website -> specialistdata.com
l71 | y=6597 | link | Visit Hitachi Solutions, Ltd. website -> hitachi-solutions.com
l72 | y=6701 | link | Visit Axiarete AI website -> axiarete.ai
l73 | y=6701 | link | Visit secuvera-GmbH website -> secuvera.de
l74 | y=6701 | link | Visit Modulate website -> modulate.ai
l75 | y=6701 | link | Visit GuidePoint Security website -> guidepointsecurity.com
l76 | y=6701 | link | Visit Xint.io website -> xint.io
l77 | y=6805 | link | Visit Chainloop website -> chainloop.dev
l78 | y=6805 | link | Visit Kairal website -> kairal.io
l79 | y=6805 | link | Visit Rakuten website -> global.rakuten.com/corp/
l80 | y=6805 | link | Visit Osec website -> osec.com
l81 | y=6805 | link | Visit SCSK Security Corporation website -> scsk.jp/index_en.html
l82 | y=6909 | link | Visit Appfend website -> appfend.com
l83 | y=6909 | link | Visit Cyata website -> cyata.ai
l84 | y=7021 | link | Become a Corporate Supporter -> /supporters
l85 | y=7021 | link | Meet our Corporate Supporters -> /supporters/bios
l86 | y=7021 | link | Jobs Board -> /jobs
l87 | y=7237 | link | Awards -> /awards
l88 | y=7275 | link | Chapters -> /chapters
l89 | y=7313 | link | Community -> /community
l90 | y=7351 | link | Contact -> /contact
l91 | y=7389 | link | Corporate Supporters -> /supporters
l92 | y=7427 | link | Events -> /events
l93 | y=7465 | link | Jobs Board -> /jobs
l94 | y=7503 | link | News -> /news
l95 | y=7541 | link | OWASP Community -> community.owasp.org
l96 | y=7579 | link | Projects -> /projects
l97 | y=7617 | link | Security -> /security
l98 | y=7655 | link | Staff -> /staff
l99 | y=7693 | link | OWASP Merch -> cybersecgames.com/pages/owasp-merchandise
l100 | y=7237 | link | About OWASP -> /about
l101 | y=7275 | link | Board -> /board
l102 | y=7313 | link | Board EU -> /board-eu
l103 | y=7351 | link | Finance (all documents) -> /finance
l104 | y=7389 | link | Finance & Governance -> /finance-governance
l105 | y=7427 | link | Policies -> /policy
l106 | y=7465 | link | Impact Report 2025 -> /docs/OWASP-Impact-Report-2025.pdf
l107 | y=7503 | link | Strategic Plan 2026 -> /docs/OWASP-Foundation-Strategic-Plan.pdf
l108 | y=7237 | link | Bluesky -> bsky.app/profile/owasp.org
l109 | y=7275 | link | GitHub -> github.com/OWASP
l110 | y=7313 | link | LinkedIn -> linkedin.com/company/owasp/
l111 | y=7351 | link | Mastodon -> infosec.exchange/@owasp
l112 | y=7389 | link | Slack -> /slack/invite
l113 | y=7427 | link | X -> twitter.com/owasp
l114 | y=7465 | link | YouTube -> youtube.com/@OWASPGlobal
l115 | y=7751 | link | Make a Donation -> /donate
l116 | y=7751 | link | Join Now -> owasp.glueup.com/organization/6727/memberships
l117 | y=7751 | link | Join Slack -> /slack/invite

## Images

Format: id | y | size | region, kind | alt text | file name

i1 | y=305 | 48x48 | main img | Pulse Icon | pulse.svg
i2 | y=786 | 1282x598 | main img | OWASP Global AppSec EU (Vienna) 2027 | image
i3 | y=1012 | 24x24 | main img | (no alt) | marker.svg
i4 | y=1790 | 910x256 | main img | OWASP Project | event-1.png
i5 | y=4526 | 414x240 | main img ->l28 | Developer - Security Forum -> Creating and using an HTTP policy | image
i6 | y=4526 | 414x240 | main img ->l32 | Boston Application Security Conference (BASC) 2027 | image
i7 | y=4526 | 414x240 | main img ->l36 | OWASP Global AppSec EU (Vienna) 2027 | image
i8 | y=5153 | 480x480 | main img | (no alt) | owasp-logo-bg.svg
i9 | y=5235 | 41x40 | main img | OWASP Logo | owasp-logo-small.svg
i10 | y=5917 | 220x40 | main img ->l41 | Guardsquare | 1767891105492-jg89amgwphf.png
i11 | y=6093 | 160x40 | main img ->l42 | SerpApi | 1788951749110-o0xhl681awc.png
i12 | y=6089 | 160x48 | main img ->l43 | InfoSecMap | 1767891252017-wet58zj17x8.png
i13 | y=6089 | 160x48 | main img ->l44 | Secure Code Warrior | 1767890244134-enqfaq1hiko.png
i14 | y=6098 | 160x31 | main img ->l45 | Bloomberg | 1767891231991-039t9mm82rzc.png
i15 | y=6089 | 160x48 | main img ->l46 | Digital.ai | 1767892269181-mwsxbatzf2o.png
i16 | y=6195 | 160x45 | main img ->l47 | Atlassian | 1767888576394-rna6j2pusg.png
i17 | y=6200 | 160x34 | main img ->l48 | Clover Security | 1788949464094-dwfrzq0p9fs.png
i18 | y=6193 | 160x48 | main img ->l49 | 7ASecurity | 1788503264743-kd3fv2mpu7p.png
i19 | y=6193 | 160x48 | main img ->l50 | Salesforce | 1767890040282-v7i98sr51i.png
i20 | y=6193 | 160x48 | main img ->l51 | SecureFlag | 1767890328202-nfhz1il3q0c.png
i21 | y=6302 | 160x39 | main img ->l52 | Adobe | 1767888499619-ycsh1drjqq.png
i22 | y=6297 | 160x48 | main img ->l53 | Aikido | 1767891611550-co9cxdunbf4.png
i23 | y=6309 | 160x24 | main img ->l54 | Semgrep | 1788969862043-itl2bke69j.png
i24 | y=6297 | 160x48 | main img ->l55 | BDO | 1767890785748-20xkbkir1rr.png
i25 | y=6297 | 160x48 | main img ->l56 | Security Journey | 1767893024898-j0n637z127.png
i26 | y=6401 | 160x48 | main img ->l57 | GitGuardian | 1767892309251-mfiqcmv41ea.png
i27 | y=6401 | 160x48 | main img ->l58 | Trent AI | 1790069180994-5w8un3thrh9.png
i28 | y=6403 | 160x44 | main img ->l59 | Private.Ki | 1797345326166-ml08nwsctb9.png
i29 | y=6416 | 160x18 | main img ->l60 | DefectDojo | 1795434468913-eka3akj69hj.png
i30 | y=6401 | 160x48 | main img ->l61 | Borg | 1788952202793-bkew44rbaga.png
i31 | y=6519 | 160x20 | main img ->l62 | ThreatModeler | 1791477424326-1dsdpveu9wp.png
i32 | y=6505 | 160x48 | main img ->l63 | TryHackMe | 1788951838217-h6jfzdk5gnp.png
i33 | y=6506 | 160x47 | main img ->l64 | OrcaRouter | 1791978128074-hcy1fuejh7r.png
i34 | y=6510 | 160x38 | main img ->l65 | Oligo Security | 1788969261186-2n50g21j5av.png
i35 | y=6510 | 160x38 | main img ->l66 | Red Hat | 1767892858273-ex0sxn2z36.svg
i36 | y=6609 | 160x48 | main img ->l67 | Approov | 1767891759985-gymos3tlbxv.png
i37 | y=6609 | 160x48 | main img ->l68 | Invadel | 1795006425223-j9we5iadt2.png
i38 | y=6609 | 160x48 | main img ->l69 | Raxis | 1767892817316-jmkcklr3dph.png
i39 | y=6609 | 160x48 | main img ->l70 | SDS Ltd | 1788969327042-znbjcwkc88f.png
i40 | y=6713 | 160x48 | main img ->l72 | Axiarete AI | 1795103950992-na4wjyaf79.png
i41 | y=6723 | 160x29 | main img ->l73 | secuvera-GmbH | 1788951520833-865tsk1ia0k.png
i42 | y=6716 | 160x43 | main img ->l74 | Modulate | 1792077637860-92jc8axlqwh.png
i43 | y=6713 | 160x48 | main img ->l75 | GuidePoint Security | 1767892344510-6ah9naqoctu.png
i44 | y=6716 | 160x42 | main img ->l76 | Xint.io | 1788951854216-342z1nhzsmv.png
i45 | y=6817 | 160x48 | main img ->l77 | Chainloop | 1788952127474-e0lelbtp216.png
i46 | y=6823 | 160x36 | main img ->l78 | Kairal | 1796210685940-faj2fsxun3n.png
i47 | y=6817 | 160x48 | main img ->l79 | Rakuten | 1767892778606-l9pa3a844k.png
i48 | y=6817 | 160x48 | main img ->l80 | Osec | 1794827902285-piky13gzkaf.jpeg
i49 | y=6817 | 160x48 | main img ->l81 | SCSK Security Corporation | 1797345940730-g8dsh4fhexo.jpg
i50 | y=6924 | 160x43 | main img ->l82 | Appfend | 1789479038935-rx3vkcr23cr.png
i51 | y=6922 | 160x47 | main img ->l83 | Cyata | 1767891988336-remlei29fhm.png
i52 | y=7229 | 213x64 | main img | OWASP Logo | owasp-logo-footer.svg
i53 | y=20 | 133x40 | header svg ->l1 | OWASP Foundation | 
