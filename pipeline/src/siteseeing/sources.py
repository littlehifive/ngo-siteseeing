"""Sampling frame and pilot draw.

`frame` merges two open lists into data/sources/frame.csv, one row per registrable domain:

* IATI Registry publishers whose organisation type is an NGO (21, 22, 23, 24). The registry API
  (CKAN) has no website field, so each publisher's website comes from, in order:
    1. Wikidata: the item whose "IATI organisation ID" (P13305) equals the publisher's IATI id,
       and that item's official website (P856);
    2. the publisher's own IATI activity file: the most common <contact-info><website>;
    3. the host its IATI files are published on, when that host serves no other publisher
       and is not a file-hosting platform.
  A publisher with no website from any route is dropped.
* Wikidata items that are instances of NGO, charity, aid-agency and related classes, with an
  official website and an English Wikipedia article, not dissolved, and not also an instance of an
  excluded class (school, hospital, religious congregation, think tank, union, government body,
  company, grantmaking foundation, museum, ...).

`draw` takes a seeded random sample of the frame, stratified by source.

Raw API responses are cached under data/raw/sources/ so re-runs do not refetch.
"""

from __future__ import annotations

import csv
import html
import http.client
import json
import random
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .paths import RAW, SOURCES

CACHE = RAW / "sources"
UA = "research-sampling-script/0.1 (python-urllib)"
FRAME_COLUMNS = ["id", "name", "url", "source", "source_type", "country"]
PILOT_COLUMNS = ["id", "name", "url", "group_note"]
MIN_SOURCE_SHARE = 0.35

# --------------------------------------------------------------------------------------------
# HTTP and cache
# --------------------------------------------------------------------------------------------


def http_get(url: str, *, data: bytes | None = None, headers: dict | None = None, timeout: int = 60,
             max_bytes: int | None = None, retries: int = 3) -> bytes:
    """GET (or POST when data is given) with a generic User-Agent and polite retries."""
    hdrs = {"User-Agent": UA, "Accept-Encoding": "identity"}
    hdrs.update(headers or {})
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, data=data, headers=hdrs)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                if max_bytes is None:
                    return resp.read()
                return resp.read(max_bytes)
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and attempt < retries:
                wait = e.headers.get("Retry-After")
                time.sleep(min(int(wait), 120) if wait and wait.isdigit() else 5 * (attempt + 1))
                continue
            raise
        except (urllib.error.URLError, http.client.HTTPException, TimeoutError, ConnectionError):
            if attempt < retries:
                time.sleep(3 * (attempt + 1))
                continue
            raise
    raise RuntimeError("unreachable")


def cached_json(path: Path, fetch, refresh: bool = False):
    if path.exists() and not refresh:
        return json.loads(path.read_text())
    value = fetch()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False))
    return value


def log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


# --------------------------------------------------------------------------------------------
# URLs and domains
# --------------------------------------------------------------------------------------------

# second-level labels under a two-letter country TLD that are not registrable on their own
# (org.uk, co.za, or.ke, ngo.ph, ...). A small stand-in for the public suffix list.
_SECOND_LEVEL = {
    "ac", "asso", "biz", "co", "com", "edu", "firm", "gen", "go", "gob", "gouv", "gov", "govt", "gv",
    "in", "ind", "info", "int", "lg", "ltd", "mil", "mobi", "ne", "net", "ngo", "nhs", "nic", "nom",
    "ong", "or", "org", "plc", "police", "res", "sc", "sch", "web",
}
# country-specific ones (Canadian provinces: oxfam.qc.ca is registrable, qc.ca is not)
_SECOND_LEVEL_BY_TLD = {
    "ca": {"ab", "bc", "mb", "nb", "nl", "ns", "nt", "nu", "on", "pe", "qc", "sk", "yk"},
    "au": {"asn", "id"},
    "jp": {"ad", "ed", "gr"},
    "uk": {"me"},
}


def _is_suffix_pair(sld: str, tld: str) -> bool:
    return len(tld) == 2 and (sld in _SECOND_LEVEL or sld in _SECOND_LEVEL_BY_TLD.get(tld, ()))


def registrable_domain(host: str) -> str:
    host = host.lower().strip(".")
    if host.startswith("www."):
        host = host[4:]
    labels = host.split(".")
    if len(labels) >= 3 and _is_suffix_pair(labels[-2], labels[-1]):
        return ".".join(labels[-3:])
    return ".".join(labels[-2:])


def homepage(raw: str) -> tuple[str, str] | None:
    """Return (homepage URL, host) or None if the value is not a usable web address."""
    s = html.unescape(raw or "").strip().strip("\"'<>")
    if not s or " " in s or s.lower().startswith("mailto:") or ("@" in s and "://" not in s):
        return None
    if s.startswith("//"):
        s = "http:" + s
    if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", s):
        s = "http://" + s
    try:
        p = urllib.parse.urlsplit(s)
        host = (p.hostname or "").strip(".").lower()
    except ValueError:
        return None
    if p.scheme not in ("http", "https") or "." not in host or re.fullmatch(r"[\d.]+", host):
        return None
    try:
        host = host.encode("idna").decode("ascii")
    except UnicodeError:
        return None
    if not re.fullmatch(r"[a-z0-9.-]+", host):
        return None
    tld = host.rsplit(".", 1)[-1]
    if not re.fullmatch(r"[a-z]{2,24}|xn--[a-z0-9-]+", tld) or tld in {"htm", "html", "php", "asp", "aspx"}:
        return None
    return f"{p.scheme}://{host}/", host


# hosts that are not an organisation's own website
_SOCIAL = {
    "facebook.com", "fb.com", "fb.me", "linkedin.com", "twitter.com", "x.com", "instagram.com",
    "youtube.com", "youtu.be", "tiktok.com", "vk.com", "t.me", "wa.me", "medium.com", "tumblr.com",
    "linktr.ee", "about.me", "flickr.com", "pinterest.com", "wikipedia.org", "wikidata.org",
    "archive.org", "google.com", "goo.gl", "bit.ly", "github.com", "gitlab.com",
}
_BUILDERS = (
    "wixsite.com", "wix.com", "blogspot.com", "wordpress.com", "weebly.com", "squarespace.com",
    "jimdo.com", "jimdosite.com", "jimdofree.com", "webnode.com", "webnode.page", "yolasite.com",
    "github.io", "gitlab.io", "carrd.co", "godaddysites.com", "business.site", "mystrikingly.com",
    "strikingly.com", "webs.com", "tripod.com", "angelfire.com", "site123.me", "wordpress.org",
    "netlify.app", "vercel.app", "herokuapp.com", "azurewebsites.net", "web.app", "firebaseapp.com",
    "canva.site", "framer.website", "notion.site", "ueniweb.com", "over-blog.com", "blogger.com",
)
# file hosts and IATI publishing tools (for the "where the IATI file is hosted" route)
_FILE_HOSTS = (
    "amazonaws.com", "googleapis.com", "googleusercontent.com", "githubusercontent.com", "github.com",
    "dropbox.com", "dropboxusercontent.com", "box.com", "sharepoint.com", "onedrive.live.com",
    "1drv.ms", "drive.google.com", "docs.google.com", "aidstream.org", "iatistandard.org",
    "iatiregistry.org", "akvo.org", "aida.tools", "dataworkbench.io", "iati.cloud", "d-portal.org",
    "cloudfront.net", "blob.core.windows.net", "digitaloceanspaces.com", "wetransfer.com",
    "openaid.se", "iatipublisher.org", "opendataservices.coop", "codeforiati.org",
)
# UN agencies, development banks and other multilateral or government bodies on non-gov domains
_MULTILATERAL = {
    "un.org", "unicef.org", "undp.org", "unhcr.org", "wfp.org", "unfpa.org", "unesco.org", "ilo.org",
    "fao.org", "ifad.org", "unops.org", "unwomen.org", "unaids.org", "unep.org", "unido.org",
    "unrwa.org", "unocha.org", "uncdf.org", "unv.org", "unhabitat.org", "unitar.org", "itcilo.org",
    "worldbank.org", "ifc.org", "adb.org", "afdb.org", "iadb.org", "isdb.org", "ebrd.com", "eib.org",
    "aiib.org", "ndb.int", "oecd.org", "imf.org", "theglobalfund.org", "gavi.org", "europa.eu",
    "admin.ch", "canada.ca", "gc.ca", "giz.de", "kfw.de", "afd.fr", "enabel.be", "sida.se",
    "norad.no", "um.dk", "minbuza.nl", "rijksoverheid.nl", "government.nl", "diplomatie.be",
    "jica.go.jp", "koica.go.kr", "usaid.gov", "gov.uk", "commonwealth.int", "commonwealthfoundation.com",
    "thecommonwealth.org", "ifrc.org", "icrc.org",
}
# second-level labels under a ccTLD that mean government, military or academic
_GOV_SLD = {"go", "gov", "gouv", "gob", "govt", "gub", "mil", "edu", "ac", "gv"}
_GOV_ANY = {"gov", "gouv", "gob", "govt", "gub"}


def url_problem(host: str) -> str | None:
    """Reason a host is not an organisation homepage we want, or None."""
    dom = registrable_domain(host)
    if dom in _SOCIAL or any(host == b or host.endswith("." + b) for b in _BUILDERS):
        return "social media or site builder"
    labels = host.split(".")
    if labels[-1] in ("gov", "mil", "int", "edu") or any(lab in _GOV_ANY for lab in labels[:-1]):
        return "government/edu/int domain"
    if len(labels) >= 3 and len(labels[-1]) == 2 and labels[-2] in _GOV_SLD:
        return "government/edu/int domain"
    if dom in _MULTILATERAL or host in _MULTILATERAL:
        return "UN, multilateral or government body"
    return None


def _domain_core(domain: str) -> str:
    """The registrable label: savethechildren.org.uk -> savethechildren."""
    labels = domain.split(".")
    core = labels[-3] if len(labels) >= 3 and _is_suffix_pair(labels[-2], labels[-1]) else labels[-2]
    return re.sub(r"[^a-z0-9]", "", core.lower())


def slug_base(domain: str) -> str:
    return _domain_core(domain)[:30] or "site"


def _name_tokens(name: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", name.lower())
    acronym = "".join(w[0] for w in words if w not in {"of", "the", "and", "for", "in", "de", "la"})
    return {w for w in words if len(w) >= 3} | ({acronym} if len(acronym) >= 3 else set())


def foreign_subsite(host: str, name: str) -> bool:
    """True when the URL is a named sub-site of a domain the organisation's name does not match,
    e.g. womeninleague.nrl.com or foreninger.uio.no (language and country prefixes are fine)."""
    dom = registrable_domain(host)
    sub = host[: -len(dom)].rstrip(".")
    labels = [lab for lab in sub.split(".") if lab and not re.fullmatch(r"www\d*", lab)]
    if not any(len(lab) > 3 for lab in labels):
        return False
    core = _domain_core(dom)
    return not any(t in core for t in _name_tokens(name))


# --------------------------------------------------------------------------------------------
# Name-based exclusions (both sources)
# --------------------------------------------------------------------------------------------

_NAME_RULES: list[tuple[str, re.Pattern]] = [
    ("education", re.compile(
        r"\buniversit(y|ies|é|e|at|ät|ario|aria|à|y college)\b|\bcollege\b|\bcollège\b|\bschool\b|"
        r"\bpolytechnic\b|\bseminary\b|\bécole\b|\bescuela\b|\bschule\b|\bacademy of sciences?\b|"
        r"\bboard of education\b|\bschool district\b", re.I)),
    ("hospital", re.compile(
        r"\bhospitals?\b|\bhospice\b|\bmedical (cent(er|re)|college)\b|\binfirmary\b|\bclinic\b|"
        r"\bhealth (system|trust)\b|\bnhs\b", re.I)),
    ("religious congregation", re.compile(
        r"\bchurch\b(?!.*\b(aid|relief|world service|development|action|act)\b)|\bparish\b|"
        r"\b(arch)?diocese\b|\bcathedral\b|\bmosque\b|\bsynagogue\b|\btemple\b|\bcongregation\b|"
        r"\bmonastery\b|\babbey\b|\bministries\b|\bsisters of\b|\bbrothers of\b|\border of\b|"
        r"\bjesuits?\b|\bconvent\b", re.I)),
    ("think tank or research", re.compile(
        r"\bthink[- ]?tank\b|\bresearch (institute|centre|center|council|foundation|network)\b|"
        r"\binstitute (of|for) [\w\s,'&-]*(studies|research|policy|economics|affairs)\b|"
        r"\bpolicy (institute|centre|center|research|studies)\b|"
        r"\bcent(er|re) for [\w\s,'&-]*(studies|research|policy|affairs)\b|\bobservatory\b|"
        r"\bdevelopment institute\b|\binstitute of development\b", re.I)),
    ("membership association", re.compile(
        r"\btrade union\b|\blabou?r union\b|\bunion of [\w\s]*workers\b|\bworkers'? union\b|"
        r"\bchambers? of (commerce|industry)\b|\bprofessional association\b|\bbar association\b|"
        r"\bmedical association\b|\bassociation of (chartered|certified)\b|\bchartered institute\b|"
        r"\binstitute of directors\b|\bemployers'? (federation|association|organi[sz]ation)\b|"
        r"\b(con)?federation of [\w\s]*(industr|business|employers)|\bbusiness council\b|"
        r"\btrade association\b|\bco-?operative\b|\bcredit union\b|\brotary\b|\blions clubs?\b|"
        r"\bkiwanis\b|\bscout\w*\b|\bgirl guides\b|\bguiding\b|\bstudents'? union\b|"
        r"\balumni\b|\bhospitality alliance\b", re.I)),
    ("government or multilateral", re.compile(
        r"\bministry\b|\bministère\b|\bministerio\b|\bministerie\b|\bministerium\b|"
        r"\bgovernment of\b|\bgovt\.? of\b|\bembassy\b|\bunited nations\b|\bunicef\b|\bundp\b|"
        r"\bunhcr\b|\bunesco\b|\bunfpa\b|\bunops\b|\bunaids\b|\bun women\b|\bworld bank\b|"
        r"\bdevelopment bank\b|\bworld food programme\b|\bworld health organi[sz]ation\b|"
        r"\b(agency|cooperation) for (international )?development\b|\bdevelopment (agency|cooperation agency)\b|"
        r"\bcouncil of europe\b|\beuropean (union|commission)\b|\bmunicipality\b|"
        r"\b(city|county|district|regional) council\b|\bstate of\b", re.I)),
    ("grantmaking foundation", re.compile(
        r"\bcommunity foundation\b|\bfamily foundation\b|\bcharitable (trust|foundation|fund)\b|"
        r"\bphilanthrop|\bendowment\b|\bgrant-?mak|\bwomen'?s fund\b|\burgent action fund\b|"
        r"\bgreengrants\b|\bfoundation for the\b.*\bcommunity\b|\blottery\b|\bfondation de france\b|"
        r"\bgiving\b", re.I)),
    ("arts, culture or sport", re.compile(
        r"\bmuseum\b|\borchestra\b|\btheat(er|re)\b|\bopera\b|\bballet\b|\bgallery\b|\blibrary\b|"
        r"\bzoo\b|\barts?\b|\bcrafts\b|\bfestival\b|\bchoir\b|\bfilm\b|\bcinema\w*\b|\bmusic\w*\b|"
        r"\bcomposers\b|\bliterary\b|\bpoetry\b|\bwriters\b|\bpreservation\b|\bheritage\b|"
        r"\bphilharmoni\w*\b|\bsymphony\b|\bdance\b|\bsong\b|\bmagazine\b|\bnewspaper\b|"
        r"\barchaeolog\w*\b|\bhistoric(al)?\b|\bhistory\b|\barchives?\b|\bcivic society\b|"
        r"\balliance fran[cç]aise\b|\bbuildings trust\b|\bcanals?\b|\bwaterways?\b|\brailway\b|"
        r"\bglider\b|\baviation\b|\bmemorial\b(?!.*\bhuman rights\b)|"
        r"\b(football|cricket|rugby|golf|tennis|yacht|sports?|athletic|swimming|bird) club\b|"
        r"\bair sports\b|\bautomobile\b|\bbandy\b|\bshooting\b|\browing\b|\bmotorists\b|"
        r"\bkennel\b|\bpoultry\b|\bpony\b|\bhorse society\b|\bolympic committee\b", re.I)),
    # learned societies, professional bodies, faith councils, umbrella networks and the like that
    # the rules above miss; found by reading the first frame
    ("learned or professional body", re.compile(
        r"\b(society|societies|federation|union|council|association|institute|institution|academy)"
        r" (of|for|on) ([\w\s,&'-]*\s)?(accountants|engineer\w*|journalists|architects|surgeons|"
        r"gyn\w*|obstetric\w*|medicine|scien\w*|technolog\w*|forecasters|philosophy|actuaries|"
        r"statistic\w*|mathemati\w*|economists|nurses|pharmac\w*|dentists|veterinar\w*|chemists|"
        r"physicists|geolog\w*|radiolog\w*|nuclear|horticultur\w*|remote sensing|soil|nutrition\w*|"
        r"food science|brewing|fundraising|business ethics|risk|administrative sciences|professors|"
        r"inventors\w*|laboratory)\b|"
        r"\b(computer|meteor|speleological|ornithologi\w*|horticultural|geological|astronomical|"
        r"mathematical|philosophical|numismatic|zoological|botanical|statistical|chemical|physical|"
        r"nuclear|dental|veterinary|garden|philatelic|crop production|safety|design|meteorological|"
        r"scientific|science|engineering|astronautical|medicine|reed) "
        r"(society|societies|club|federation|union|council|association|institute|alliance)\b|"
        r"\bmedical women'?s\b|\bprofessors\b|\bstudents?'?\b|\bknights?\b|\bmasonic\b|\bfreemason|"
        r"\bveterans'? (federation|association)\b|\bex-servicemen\b|\bfriendship (association|society)\b|"
        r"\bfarmers\b|\bproducers\b|\bmanufacturers\b|\bpublishers\b|\bindustrialists\b|"
        r"\bentrepreneurs\b|(?<!food )\bbanks\b|\bbusiness (council|alliance|network)\b|\beconomic forum\b|"
        r"\bshea alliance\b|\bproducers?\b|\bexporters?\b|\blaw association\b|"
        r"\b(international|national|american|british|european) (association|federation|union) of "
        r"[\w\s]*lawyers\b|\bjewish federation\b|\buja\b|\bimpact investing\b|"
        r"\bconsult(ing|ancy|ants)\b", re.I)),
    ("grantmaking foundation", re.compile(
        r"\b(advocacy|rights|freedom|community|innovation|challenge|venture|impact) fund\b|"
        r"\bfund for (women|human rights|global human rights)\b|\bopen society\b", re.I)),
    ("arts, culture or sport", re.compile(
        r"\bcemetery\b|\bgenealog\w*\b|\bvictorian society\b|\bgeorgian group\b", re.I)),
    ("religious body", re.compile(
        r"\bchurches\b(?!.*\b(aid|relief|development|action)\b)|\bimams?\b|\barchbishops?'?\b|"
        r"\bbishops?'?\b|\bprotestant council\b|\bjewish communit(y|ies)\b|\bmethodist\b|"
        r"\bevangelical (christian )?alliance\b|\bbuddhist (publication|society)\b|\bbrahma kumaris\b|"
        r"\bfaith alliance\b|\binterfaith alliance\b|\bspiritual\b", re.I)),
    ("NGO umbrella network", re.compile(
        r"\bngos?\b.*\b(network|forum|council|federation|platform|coalition|consortium)\b|"
        r"\b(network|forum|council|federation|platform|coalition|consortium) of [\w\s]*"
        r"(ngos|organi[sz]ations|agencies|associations|societies|charities)\b|\binter-?agency\b|"
        r"\bvoluntary agencies\b|\bcouncil for international development\b|"
        r"\binternational development alliance\b|\bpartos\b|\bbond\b|\bcalp network\b|"
        r"\bcdac network\b|\bchs alliance\b|\bact alliance\b", re.I)),
    ("government or multilateral", re.compile(
        r"\bhuman rights commission\b|\bcommission (on|for) human rights\b|\bombudsman\b|"
        r"\bnational human rights institutions?\b|\btax administrations?\b|\blocal government\b|"
        r"\bmunicipalities\b|\bmayors'?\b|\bparliamentarians\b|\bcapital commission\b|"
        r"\bcanada council\b|\bdesign council\b", re.I)),
    ("think tank or research", re.compile(
        r"\bstudies\b|\bétudes\b|\bforeign (relations|policy|affairs)\b|\binternational relations\b|"
        r"\bstrateg(y|ic)\b|\bsecurity forum\b|\bpolicy forum\b|\bstudy of\b|\brecherche\b|"
        r"\bresearch\b(?!.*\b(and|&) (education|action|advocacy|development)\b)|\bcgiar\b|"
        r"\btropical agriculture\b|\bvegetable center\b|\bcrop diversity\b|\bagroforestry\b|"
        r"\bgenomics\b|\bmicrobiolog\w*\b|\bbiochemi\w*\b|\bchemistry\b|\bphysics\b|\bastronom\w*\b|"
        r"\bconference board\b", re.I)),
    ("hospital", re.compile(r"\bhealthcare\b(?! (foundation|without))|\bnursing home\b|\bcare home\b|"
                            r"\bgeriatric\b", re.I)),
]


def name_problem(name: str) -> str | None:
    for reason, pat in _NAME_RULES:
        if pat.search(name):
            return reason
    return None


# --------------------------------------------------------------------------------------------
# Wikidata
# --------------------------------------------------------------------------------------------

WDQS = "https://query.wikidata.org/sparql"

# P31 classes that put an item in the frame
WD_SEED = {
    "Q79913": "non-governmental organization",
    "Q1194093": "international non-governmental organization",
    "Q708676": "charitable organization",
    "Q336473": "aid agency",
    "Q1920810": "human rights organization",
    "Q96943524": "health charity",
    "Q3356062": "environmental non-governmental organization",
    "Q3356057": "non-governmental organization for development",
    "Q4651900": "AIDS service organization",
    "Q1618571": "hilfswerk",
    "Q1968122": "National Red Cross and Red Crescent society",
    "Q18325436": "501(c)(3) organization",
}

# an item that is also an instance of one of these classes, or of any subclass, is excluded.
# None of these may be a superclass of a seed class (checked at run time).
WD_EXCLUDE_TREE = {
    "education": ["Q2385804", "Q3918", "Q189004", "Q38723", "Q3914", "Q398141", "Q399541"],
    "hospital": ["Q16917"],
    "religious congregation": ["Q2135977", "Q1384677", "Q2993243", "Q2061186", "Q13414953",
                               "Q879146", "Q1370598", "Q102496", "Q665487", "Q44613", "Q2742167",
                               "Q781549"],
    "think tank or research": ["Q155271", "Q31855"],
    "membership association": ["Q178790", "Q829080", "Q2178147", "Q955824", "Q748019", "Q877998",
                               "Q1897098", "Q66742026", "Q1123526", "Q627272", "Q4539", "Q745877",
                               "Q1328899", "Q87415039", "Q1110684", "Q872181"],
    "government or multilateral": ["Q327333", "Q2659904", "Q245065", "Q2082226", "Q15343039",
                                   "Q192350", "Q15925165", "Q105758271", "Q270791", "Q7188",
                                   "Q5162950"],
    "company": ["Q1071015", "Q4887441"],
    "grantmaking foundation": ["Q1021488", "Q7246201", "Q7246202", "Q56242138", "Q127244328",
                               "Q29555301", "Q3747233", "Q1695502", "Q104832689", "Q7210312"],
    "arts, culture or sport": ["Q33506", "Q2085381", "Q11812394", "Q742421", "Q105815710",
                               "Q215380", "Q42998", "Q7168296", "Q2190251", "Q7075", "Q43501",
                               "Q166118", "Q20897549", "Q3152824", "Q1007870", "Q24354", "Q41253",
                               "Q4438121", "Q2485448", "Q847017", "Q18127", "Q1364157"],
    "political party": ["Q7278"],
    "military": ["Q176799"],
    "not an organisation": ["Q35127", "Q8513", "Q618779", "Q131569", "Q11032", "Q41298"],
    "housing association": ["Q8207109"],
}
# classes excluded only as a direct P31 (their subclass trees reach in-scope NGOs)
WD_EXCLUDE_DIRECT = {
    "company": ["Q4830453", "Q783794", "Q6881511", "Q891723", "Q167037"],
    "religious congregation": ["Q1530022"],
    "political party": ["Q7210356", "Q2738074"],
    "not an organisation": ["Q170584"],
    "membership association": ["Q1156831", "Q6815100", "Q988108"],
}

_WD_CANDIDATES = """
SELECT ?item ?label ?art ?w ?cc (GROUP_CONCAT(DISTINCT STRAFTER(STR(?t), "entity/"); separator=" ") AS ?types)
WHERE {
  ?item wdt:P31 wd:%s ; wdt:P856 ?w .
  ?art schema:about ?item ; schema:isPartOf <https://en.wikipedia.org/> .
  FILTER NOT EXISTS { ?item wdt:P576 [] }
  ?item wdt:P31 ?t .
  OPTIONAL { ?item wdt:P17 ?c . ?c wdt:P297 ?cc }
  OPTIONAL { ?item rdfs:label ?label FILTER(LANG(?label) = "en") }
}
GROUP BY ?item ?label ?art ?w ?cc
"""

_WD_IATI = """
SELECT ?item ?iati ?w WHERE {
  ?item wdt:P13305 ?iati ; wdt:P856 ?w .
  FILTER NOT EXISTS { ?item wdt:P576 [] }
}
"""

_WD_ROOTS = """
SELECT DISTINCT ?t ?root WHERE {
  VALUES ?t { %s }
  VALUES ?root { %s }
  ?t wdt:P279* ?root .
}
"""


def sparql(query: str) -> list[dict]:
    body = urllib.parse.urlencode({"query": query}).encode()
    raw = http_get(WDQS, data=body, timeout=120, headers={
        "Accept": "application/sparql-results+json",
        "Content-Type": "application/x-www-form-urlencoded",
    })
    time.sleep(1.0)
    return [{k: v["value"] for k, v in b.items()} for b in json.loads(raw)["results"]["bindings"]]


def _qid(uri: str) -> str:
    return uri.rsplit("/", 1)[-1]


def wikidata_candidates(refresh: bool) -> list[dict]:
    """One record per item: qid, name, websites, countries, types, seeds."""
    items: dict[str, dict] = {}
    for seed in WD_SEED:
        rows = cached_json(CACHE / "wikidata" / f"seed_{seed}.json",
                           lambda s=seed: sparql(_WD_CANDIDATES % s), refresh)
        log(f"  wikidata {seed} ({WD_SEED[seed]}): {len(rows)} rows")
        for r in rows:
            q = _qid(r["item"])
            rec = items.setdefault(q, {"qid": q, "name": "", "websites": [], "countries": set(),
                                       "types": set(), "seeds": []})
            if not rec["name"]:
                title = urllib.parse.unquote(r["art"].rsplit("/wiki/", 1)[-1]).replace("_", " ")
                rec["name"] = r.get("label") or title
            if r["w"] not in rec["websites"]:
                rec["websites"].append(r["w"])
            if r.get("cc"):
                rec["countries"].add(r["cc"])
            rec["types"].update(r["types"].split())
            if seed not in rec["seeds"]:
                rec["seeds"].append(seed)
    return list(items.values())


def wikidata_type_roots(types: set[str], refresh: bool) -> dict[str, list[str]]:
    """Map each class QID to the exclusion roots it falls under (via subclass-of*)."""
    roots = sorted({r for rs in WD_EXCLUDE_TREE.values() for r in rs})
    path = CACHE / "wikidata" / "type_roots.json"
    cache = {} if refresh or not path.exists() else json.loads(path.read_text())
    if cache.get("_roots") != roots:
        cache = {"_roots": roots}
    todo = sorted(t for t in types if t not in cache)
    step = 100
    for i in range(0, len(todo), step):
        batch = todo[i:i + step]
        q = _WD_ROOTS % (" ".join("wd:" + t for t in batch), " ".join("wd:" + r for r in roots))
        found = defaultdict(list)
        for r in sparql(q):
            found[_qid(r["t"])].append(_qid(r["root"]))
        for t in batch:
            cache[t] = sorted(set(found[t]))
        log(f"  wikidata class closure: {min(i + step, len(todo))}/{len(todo)}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cache))
    return cache


def wikidata_records(refresh: bool, drops: Counter) -> list[dict]:
    cands = wikidata_candidates(refresh)
    all_types = {t for c in cands for t in c["types"]} | set(WD_SEED)
    roots_of = wikidata_type_roots(all_types, refresh)
    bad_seed = {s: roots_of.get(s) for s in WD_SEED if roots_of.get(s)}
    if bad_seed:
        raise SystemExit(f"exclusion roots reach a seed class, fix WD_EXCLUDE_TREE: {bad_seed}")
    root_reason = {r: reason for reason, rs in WD_EXCLUDE_TREE.items() for r in rs}
    direct_reason = {q: reason for reason, qs in WD_EXCLUDE_DIRECT.items() for q in qs}
    out = []
    for c in sorted(cands, key=lambda c: int(c["qid"][1:])):
        reason = None
        for t in sorted(c["types"]):
            if t in direct_reason:
                reason = direct_reason[t]
            elif roots_of.get(t):
                reason = root_reason[roots_of[t][0]]
            if reason:
                break
        if reason:
            drops[f"excluded type: {reason}"] += 1
            continue
        out.append({
            "name": c["name"],
            "websites": c["websites"],
            "source": "wikidata",
            "source_type": "|".join(c["seeds"]),
            "country": sorted(c["countries"])[0] if c["countries"] else "",
            "ref": c["qid"],
        })
    return out


# --------------------------------------------------------------------------------------------
# IATI
# --------------------------------------------------------------------------------------------

IATI_API = "https://iatiregistry.org/api/3/action/"
IATI_NGO_TYPES = {"21": "International NGO", "22": "National NGO", "23": "Regional NGO",
                  "24": "Partner country based NGO"}
_WEBSITE_RE = re.compile(rb"<website>\s*(.*?)\s*</website>", re.S)
SCAN_BYTES = 1_000_000  # read at most this much of an activity file
SCAN_STOP = 5  # stop reading once this many <website> values were seen


def iati_publishers(refresh: bool) -> list[dict]:
    out, offset = [], 0
    while True:
        url = f"{IATI_API}organization_list?all_fields=true&limit=1000&offset={offset}"

        def fetch(u=url):
            time.sleep(0.5)
            return json.loads(http_get(u))["result"]

        page = cached_json(CACHE / "iati" / f"organization_list_{offset:05d}.json", fetch, refresh)
        out += page
        if len(page) < 1000:
            return out
        offset += 1000


def iati_packages(refresh: bool) -> list[dict]:
    """All registry datasets, slimmed to owner, file type and resource URLs."""
    out, start, total = [], 0, None
    while total is None or start < total:
        url = f"{IATI_API}package_search?rows=1000&start={start}&sort=name%20asc"

        def fetch(u=url):
            time.sleep(0.5)
            res = json.loads(http_get(u, timeout=120))["result"]
            slim = []
            for p in res["results"]:
                extras = {e["key"]: e["value"] for e in p.get("extras", [])}
                slim.append({"name": p["name"], "owner_org": p.get("owner_org"),
                             "filetype": extras.get("filetype"),
                             "activity_count": extras.get("activity_count"),
                             "urls": [r.get("url") for r in p.get("resources", []) if r.get("url")]})
            return {"count": res["count"], "results": slim}

        page = cached_json(CACHE / "iati" / f"package_search_{start:05d}.json", fetch, refresh)
        total = page["count"]
        out += page["results"]
        if not page["results"]:
            break
        start += 1000
    return out


def scan_activity_file(url: str) -> dict:
    """Read the start of an IATI activity file and collect <contact-info><website> values."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
        buf = b""
        with urllib.request.urlopen(req, timeout=30) as resp:
            while len(buf) < SCAN_BYTES:
                chunk = resp.read(65536)
                if not chunk:
                    break
                buf += chunk
                if len(_WEBSITE_RE.findall(buf)) >= SCAN_STOP:
                    break
        sites = [html.unescape(m.decode("utf-8", "replace")) for m in _WEBSITE_RE.findall(buf)]
        return {"websites": sites, "error": None}
    except Exception as e:  # noqa: BLE001 - any failure means "no website from this file"
        return {"websites": [], "error": f"{type(e).__name__}: {e}"[:200]}
    finally:
        time.sleep(0.2)


def pick_website(values: list[str], name: str) -> str | None:
    """Most common usable website; ties go to the one whose domain shares a token with the name."""
    usable = []
    for v in values:
        hp = homepage(v)
        if hp and not url_problem(hp[1]):
            usable.append((registrable_domain(hp[1]), v))
    if not usable:
        return None
    counts = Counter(d for d, _ in usable)
    toks = _name_tokens(name)
    first = {}
    for i, (d, v) in enumerate(usable):
        first.setdefault(d, (i, v))
    best = max(counts, key=lambda d: (counts[d], any(t in d.replace("-", "") for t in toks), -first[d][0]))
    return first[best][1]


def iati_records(refresh: bool, drops: Counter, routes: Counter) -> list[dict]:
    pubs = iati_publishers(refresh)
    ngos = [p for p in pubs if p.get("publisher_organization_type") in IATI_NGO_TYPES]
    log(f"  iati: {len(pubs)} publishers, {len(ngos)} with an NGO organisation type")
    pkgs = iati_packages(refresh)
    log(f"  iati: {len(pkgs)} datasets")

    # route 1: Wikidata items carrying the publisher's IATI organisation id
    wd = cached_json(CACHE / "wikidata" / "iati_org_ids.json", lambda: sparql(_WD_IATI), refresh)
    by_iati = defaultdict(list)
    for r in wd:
        by_iati[r["iati"].strip().upper()].append(r["w"])

    files_by_org = defaultdict(list)
    orgs_by_host = defaultdict(set)
    for p in pkgs:
        for u in p["urls"]:
            host = (urllib.parse.urlsplit(u).hostname or "").lower()
            orgs_by_host[host].add(p["owner_org"])
            if p["filetype"] == "activity":
                files_by_org[p["owner_org"]].append(u)

    # route 2: contact-info/website in the publisher's own activity files
    scan_path = CACHE / "iati" / "activity_websites.json"
    scans: dict = {} if refresh or not scan_path.exists() else json.loads(scan_path.read_text())
    chosen: dict[str, tuple[str, str]] = {}
    need_scan = []
    for p in ngos:
        wid = (p.get("publisher_iati_id") or "").strip().upper()
        site = pick_website(by_iati.get(wid, []), p["title"]) if wid else None
        if site:
            chosen[p["id"]] = (site, "wikidata P13305")
        else:
            need_scan.append(p)

    lock = threading.Lock()

    def save_scans() -> None:
        with lock:
            snapshot = json.dumps(scans)
        scan_path.parent.mkdir(parents=True, exist_ok=True)
        scan_path.write_text(snapshot)

    def scan_publisher(p: dict) -> None:
        for u in files_by_org.get(p["id"], [])[:2]:
            if u not in scans:
                res = scan_activity_file(u)
                with lock:
                    scans[u] = res
            site = pick_website(scans[u]["websites"], p["title"])
            if site:
                chosen[p["id"]] = (site, "activity contact-info/website")
                return

    def needs_fetch(p: dict) -> bool:
        for u in files_by_org.get(p["id"], [])[:2]:
            if u not in scans:
                return True
            if pick_website(scans[u]["websites"], p["title"]):
                return False
        return False

    todo = [p for p in need_scan if needs_fetch(p)]
    if todo:
        log(f"  iati: scanning activity files for {len(todo)} publishers (cached afterwards)")
    done = 0
    with ThreadPoolExecutor(max_workers=6) as pool:
        for _ in pool.map(scan_publisher, need_scan):
            done += 1
            if todo and done % 100 == 0:
                log(f"    {done}/{len(need_scan)}")
                save_scans()
    save_scans()

    # route 3: the publisher's files sit on a host that serves no other publisher
    for p in need_scan:
        if p["id"] in chosen:
            continue
        for u in files_by_org.get(p["id"], []):
            host = (urllib.parse.urlsplit(u).hostname or "").lower()
            if not host or len(orgs_by_host[host]) != 1:
                continue
            if any(host == f or host.endswith("." + f) for f in _FILE_HOSTS) or url_problem(host):
                continue
            target = host if host.startswith("www.") else registrable_domain(host)
            chosen[p["id"]] = (f"https://{target}/", "own file host")
            break

    out = []
    for p in sorted(ngos, key=lambda p: p["name"]):
        if p["id"] not in chosen:
            drops["iati: no website found"] += 1
            continue
        site, route = chosen[p["id"]]
        routes[route] += 1
        out.append({
            "name": " ".join((p.get("title") or p["name"]).split()),
            "websites": [site],
            "source": "iati",
            "source_type": p["publisher_organization_type"],
            "country": (p.get("publisher_country") or "").upper(),
            "ref": p["name"],
        })
    return out


# --------------------------------------------------------------------------------------------
# frame and draw
# --------------------------------------------------------------------------------------------


def _read_csv(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _write_csv(path: Path, columns: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def build_frame(refresh: bool = False, out: Path = SOURCES / "frame.csv",
                anchors: Path = SOURCES / "anchors.csv") -> list[dict]:
    drops: dict[str, Counter] = {"iati": Counter(), "wikidata": Counter()}
    routes: Counter = Counter()
    log("fetching IATI ...")
    iati = iati_records(refresh, drops["iati"], routes)
    log("fetching Wikidata ...")
    wiki = wikidata_records(refresh, drops["wikidata"])
    raw_counts = {"iati": len(iati) + sum(drops["iati"].values()),
                  "wikidata": len(wiki) + sum(drops["wikidata"].values())}

    anchor_rows = _read_csv(anchors)
    anchor_domains = set()
    for a in anchor_rows:
        hp = homepage(a["url"])
        if hp:
            anchor_domains.add(registrable_domain(hp[1]))
    taken_ids = {a["id"] for a in anchor_rows}

    kept: dict[str, dict] = {}
    for rec in iati + wiki:  # IATI first: a domain in both lists keeps its IATI row
        d = drops[rec["source"]]
        hp = None
        for w in rec["websites"]:
            hp = homepage(w)
            if hp:
                break
        if not hp:
            d["invalid or missing URL"] += 1
            continue
        url, host = hp
        problem = url_problem(host)
        if problem:
            d[problem] += 1
            continue
        if foreign_subsite(host, rec["name"]):
            d["sub-site of an unrelated domain"] += 1
            continue
        problem = name_problem(rec["name"])
        if problem:
            d[f"excluded name: {problem}"] += 1
            continue
        dom = registrable_domain(host)
        if dom in anchor_domains:
            d["already an anchor"] += 1
            continue
        if dom in kept:
            other = kept[dom]["source"]
            d["duplicate domain" + ("" if other == rec["source"] else f" (kept {other} row)")] += 1
            continue
        kept[dom] = {**rec, "url": url, "domain": dom}

    rows = sorted(kept.values(), key=lambda r: (slug_base(r["domain"]), r["domain"]))
    for r in rows:
        base = slug_base(r["domain"])
        sid, k = base, 2
        while sid in taken_ids:
            sfx = str(k)
            sid = base[:30 - len(sfx)] + sfx
            k += 1
        taken_ids.add(sid)
        r["id"] = sid
    rows.sort(key=lambda r: r["id"])
    _write_csv(out, FRAME_COLUMNS, rows)

    final = Counter(r["source"] for r in rows)
    print(f"frame written: {out} ({len(rows)} rows)")
    for src in ("iati", "wikidata"):
        print(f"\n{src}: {raw_counts[src]} candidates -> {final[src]} in frame")
        for reason, n in drops[src].most_common():
            print(f"  dropped {n:5d}  {reason}")
    print("\niati website route (rows before filtering):")
    for route, n in routes.most_common():
        print(f"  {n:5d}  {route}")
    by_type = Counter(r["source_type"] for r in rows if r["source"] == "iati")
    print("\niati rows in frame by organisation type: "
          + ", ".join(f"{t} {IATI_NGO_TYPES[t]}: {n}" for t, n in sorted(by_type.items())))
    return rows


def draw(n: int, seed: int, frame: Path = SOURCES / "frame.csv",
         out: Path = SOURCES / "pilot.csv", exclude: list[Path] | None = None) -> list[dict]:
    """Seeded random sample, stratified by source; each source gets its frame share, floored at 35%.
    Ids listed in the `exclude` CSVs (an earlier draw) are left out of the frame first."""
    rows = _read_csv(frame)
    drawn = {r["id"] for p in (exclude or []) for r in _read_csv(p)}
    rows = [r for r in rows if r["id"] not in drawn]
    strata: dict[str, list[dict]] = defaultdict(list)
    for r in sorted(rows, key=lambda r: r["id"]):
        strata[r["source"]].append(r)
    total = len(rows)
    if n > total:
        raise SystemExit(f"cannot draw {n} from a frame of {total}")
    sources = sorted(strata)
    share = {s: len(strata[s]) / total for s in sources}
    if len(sources) == 2:
        a, b = sources
        sa = min(max(share[a], MIN_SOURCE_SHARE), 1 - MIN_SOURCE_SHARE)
        share = {a: sa, b: 1 - sa}
    alloc = {s: min(round(n * share[s]), len(strata[s])) for s in sources}
    while sum(alloc.values()) != n:  # rounding or a small stratum: top up / trim the largest
        diff = n - sum(alloc.values())
        room = [s for s in sources if (alloc[s] < len(strata[s]) if diff > 0 else alloc[s] > 0)]
        s = max(room, key=lambda s: share[s])
        alloc[s] += 1 if diff > 0 else -1

    rng = random.Random(seed)
    picked = []
    for s in sources:
        for r in rng.sample(strata[s], alloc[s]):
            note = f"iati:{r['source_type']}" if s == "iati" else s
            picked.append({"id": r["id"], "name": r["name"], "url": r["url"], "group_note": note})
    picked.sort(key=lambda r: r["id"])
    _write_csv(out, PILOT_COLUMNS, picked)
    print(f"sample written: {out} ({len(picked)} rows, seed {seed})")
    for s in sources:
        print(f"  {s}: {alloc[s]} drawn of {len(strata[s])} in frame "
              f"(frame share {len(strata[s]) / total:.0%}, draw share {alloc[s] / n:.0%})")
    notes = Counter(r["group_note"] for r in picked)
    print("  by group_note: " + ", ".join(f"{k} {v}" for k, v in sorted(notes.items())))
    return picked
