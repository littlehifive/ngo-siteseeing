"""Capture homepages with Playwright: screenshots, HTML, and positioned text, images and links.

One page load per viewport (desktop and phone). robots.txt is checked first; a site that
disallows us is skipped and recorded as such.
"""

from __future__ import annotations

import asyncio
import csv
import json
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib import robotparser
from urllib.parse import urlparse

from playwright.async_api import Browser, Page, async_playwright

from .paths import DESKTOP, MOBILE, capture_dir, raw_dir
from .redact import redact

ROBOTS_TOKEN = "ngo-siteseeing"
MAX_FULL_H = 16000  # CSS px; longer pages are cut here
MAX_MOBILE_H = 8000
EXTRACT_JS = (Path(__file__).parent / "extract.js").read_text()

COOKIE_JS = r"""
() => {
  // Collect elements from the document and from every open shadow root (consent tools often use one).
  const deepAll = (sel) => {
    const out = [];
    const visit = (root) => {
      out.push(...root.querySelectorAll(sel));
      for (const el of root.querySelectorAll('*')) if (el.shadowRoot) visit(el.shadowRoot);
    };
    visit(document);
    return out;
  };
  const up = (p) => p.parentElement || (p.getRootNode && p.getRootNode() instanceof ShadowRoot ? p.getRootNode().host : null);
  // Country or site choosers are not signals either: stay on the site we asked for.
  const GEO = /^(stay on (the )?(global|international|current|this) (site|website)|continue to (the )?(global|international) (site|website)|stay here)$/i;
  for (const el of deepAll('button, a, [role="button"], input[type="submit"], input[type="button"]')) {
    const t = (el.innerText || el.value || el.getAttribute('aria-label') || '').replace(/\s+/g, ' ').trim();
    if (t && GEO.test(t) && el.getBoundingClientRect().width > 0) { el.click(); return 'geo:' + t; }
  }
  const SEL = ['#onetrust-accept-btn-handler', '#CybotCookiebotDialogBodyLevelButtonLevelOptinAllowAll',
    '#CybotCookiebotDialogBodyButtonAccept', '.cc-allow', '.cc-dismiss', '#truste-consent-button',
    '[data-testid="uc-accept-all-button"]', '.cky-btn-accept', '#cookie_action_close_header',
    '.cmplz-accept', '#wt-cli-accept-all-btn', '.osano-cm-accept-all', '#accept-cookies',
    '.js-accept-cookies', '#hs-eu-confirmation-button', '.iubenda-cs-accept-btn'];
  for (const s of SEL) {
    const el = deepAll(s)[0];
    if (el && el.getBoundingClientRect().width > 0) { el.click(); return 'selector:' + s; }
  }
  // Accept-type labels first, then reject-type, then a plain close: whichever dismisses the banner.
  const TIERS = [
    /^(accept( all)?( cookies)?|allow( all)?( cookies)?|i agree|agree( (and|&) (close|continue))?|got it!?|ok(ay)?|i accept|accept (and|&) (close|continue)|allow cookies|i understand|continue|understood)$/i,
    /^(decline( all)?|reject( all)?( cookies)?|deny( all)?|necessary (cookies )?only|only (necessary|essential)( cookies)?)$/i,
    /^(close|dismiss|x|×)$/i,
  ];
  // The button must sit in a small box (not a page wrapper) whose id, class or text is about cookies.
  const inCookieBox = (el, maxLevels) => {
    let p = el;
    for (let i = 0; i < maxLevels && p; i++, p = up(p)) {
      const cls = typeof p.className === 'string' ? p.className : '';
      const full = i >= 1 ? (p.innerText || '') : '';
      if (full.length > 2500) return false;
      if (/cookie|consent|gdpr|tracking technolog/i.test((p.id || '') + ' ' + cls + ' ' + full)) return true;
    }
    return false;
  };
  const cands = deepAll('button, a, [role="button"], input[type="button"], input[type="submit"]');
  for (let tier = 0; tier < TIERS.length; tier++) {
    const re = TIERS[tier];
    for (const el of cands) {
      const t = (el.innerText || el.value || el.getAttribute('aria-label') || '').replace(/\s+/g, ' ').trim();
      if (!t || t.length > 40 || !re.test(t)) continue;
      const r = el.getBoundingClientRect();
      if (r.width === 0 || r.height === 0) continue;
      if (!inCookieBox(el, tier === 2 ? 4 : 8)) continue;
      el.click();
      return 'text:' + t;
    }
  }
  return null;
}
"""

# Detects a cookie notice still showing in the viewport; as a last resort hides fixed or sticky ones.
COOKIE_LEFT_JS = r"""
(hide) => {
  const vh = window.innerHeight;
  const found = [];
  for (const el of document.querySelectorAll('body *')) {
    const cs = getComputedStyle(el);
    if (!['fixed', 'sticky'].includes(cs.position)) continue;
    const r = el.getBoundingClientRect();
    if (r.width < 200 || r.height < 30 || r.bottom <= 0 || r.top >= vh) continue;
    const txt = (el.innerText || '').slice(0, 1500);
    if (txt.length > 1400 || !/cookie|consent/i.test(txt)) continue;
    if (el.checkVisibility && !el.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true })) continue;
    found.push(el);
  }
  const top = found.filter((el) => !found.some((o) => o !== el && o.contains(el)));
  if (hide) for (const el of top) el.style.setProperty('display', 'none', 'important');
  return top.length;
}
"""

# Content that fades in on scroll (AOS, WOW, Elementor and similar) is real page content: reveal it
# before reading text and taking the full-page shot. The first-screen shot is taken before this.
REVEAL_JS = r"""
() => {
  const SEL = '[data-aos], [data-animate], [data-animation], [data-sal], [data-scroll], [data-reveal], ' +
    '.wow, .aos-init, .elementor-invisible, [class*="fade-in"], [class*="fadeIn"], [class*="reveal"], ' +
    '[class*="animate-on-scroll"], [class*="scroll-anim"], [class*="in-view"], [class*="inview"]';
  let n = 0;
  for (const el of document.querySelectorAll(SEL)) {
    if (el.closest('header, nav, [role="navigation"], [role="dialog"]')) continue;
    const cs = getComputedStyle(el);
    if (cs.display === 'none') continue;
    if (parseFloat(cs.opacity) < 0.99 || cs.visibility === 'hidden' || cs.transform !== 'none') {
      el.style.setProperty('opacity', '1', 'important');
      el.style.setProperty('visibility', 'visible', 'important');
      el.style.setProperty('transform', 'none', 'important');
      n++;
    }
  }
  // Count-up counters that never started: show the number they count up to.
  const ATTRS = ['data-to-value', 'data-to', 'data-count', 'data-countup', 'data-target', 'data-number', 'data-end', 'data-value'];
  for (const el of document.querySelectorAll(ATTRS.map((a) => `[${a}]`).join(','))) {
    if (el.children.length) continue;
    const t = (el.textContent || '').trim();
    const from = el.getAttribute('data-from-value') || el.getAttribute('data-from') || '0';
    if (!(t === '' || t === '0' || t === from || /^0+([.,]0+)?$/.test(t))) continue;
    const a = ATTRS.find((x) => el.hasAttribute(x));
    const raw = (el.getAttribute(a) || '').trim();
    if (!/^-?\d+(\.\d+)?$/.test(raw)) continue;
    const delim = el.getAttribute('data-delimiter');
    const [i, d] = raw.split('.');
    const grouped = delim ? i.replace(/\B(?=(\d{3})+(?!\d))/g, delim) : i;
    el.textContent = d ? `${grouped}.${d}` : grouped;
    n++;
  }
  return n;
}
"""

# content-visibility: auto skips painting anything off screen, which left whole sections blank in
# full-page screenshots (caretakers). Force everything to render.
RENDER_ALL_CSS = "*{content-visibility:visible !important;contain-intrinsic-size:none !important}"

SCROLL_JS = r"""
async (maxH) => {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const step = Math.round(window.innerHeight * 0.6);
  let y = 0;
  while (y < Math.min(document.documentElement.scrollHeight, maxH)) {
    y += step;
    window.scrollTo({ top: y, behavior: 'instant' });
    window.dispatchEvent(new Event('scroll'));
    await sleep(250);
  }
  window.scrollTo({ top: 0, behavior: 'instant' });
  await sleep(500);
}
"""


def load_sources(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return [row for row in csv.DictReader(f) if row.get("id") and row.get("url")]


def robots_check(url: str) -> dict:
    """Return {'allowed': bool, 'note': str}. Missing robots.txt means allowed."""
    parts = urlparse(url)
    robots_url = f"{parts.scheme}://{parts.netloc}/robots.txt"
    rp = robotparser.RobotFileParser()
    try:
        req = urllib.request.Request(robots_url, headers={"User-Agent": ROBOTS_TOKEN})
        with urllib.request.urlopen(req, timeout=12) as resp:
            body = resp.read().decode("utf-8", errors="replace")
        rp.parse(body.splitlines())
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            return {"allowed": False, "note": f"robots.txt returned {e.code}"}
        return {"allowed": True, "note": f"robots.txt returned {e.code}"}
    except Exception as e:  # network trouble fetching robots.txt: treat as no robots.txt
        return {"allowed": True, "note": f"robots.txt unavailable ({type(e).__name__})"}
    allowed = rp.can_fetch(ROBOTS_TOKEN, url)
    return {"allowed": allowed, "note": "allowed by robots.txt" if allowed else "disallowed by robots.txt"}


# Freeze carousels on whatever slide is showing, so the first-screen shot and the text extracted later
# show the same slide. Known slider APIs are paused first; then every timer pending at this moment is
# cleared (timers created later, such as scroll-triggered counters, still run).
PAUSE_JS = r"""
() => {
  const out = { apis: [], timers: 0 };
  const tryIt = (name, fn) => { try { if (fn()) out.apis.push(name); } catch (e) {} };
  document.querySelectorAll('.swiper, .swiper-container, [class*="swiper"]').forEach((el) =>
    tryIt('swiper', () => { const s = el.swiper; if (s && s.autoplay) { s.autoplay.stop(); return true; } }));
  const jq = window.jQuery;
  if (jq) {
    tryIt('slick', () => { const s = jq('.slick-initialized'); if (s.length) { s.slick('slickPause'); return true; } });
    tryIt('owl', () => { const s = jq('.owl-carousel'); if (s.length) { s.trigger('stop.owl.autoplay'); return true; } });
    tryIt('flexslider', () => { const s = jq('.flexslider'); if (s.length && s.flexslider) { s.flexslider('pause'); return true; } });
  }
  tryIt('bootstrap', () => {
    const B = window.bootstrap && window.bootstrap.Carousel;
    let hit = false;
    document.querySelectorAll('.carousel').forEach((el) => { const c = B && B.getInstance(el); if (c) { c.pause(); hit = true; } });
    return hit;
  });
  tryIt('flickity', () => {
    let hit = false;
    if (window.Flickity) document.querySelectorAll('.flickity-enabled').forEach((el) => { const f = window.Flickity.data(el); if (f) { f.stopPlayer(); hit = true; } });
    return hit;
  });
  tryIt('splide', () => {
    let hit = false;
    document.querySelectorAll('.splide').forEach((el) => { const s = el.splide; if (s && s.Components && s.Components.Autoplay) { s.Components.Autoplay.pause(); hit = true; } });
    return hit;
  });
  // Browsers share one id pool for timeouts and intervals, so this clears both.
  const top = window.setTimeout(() => {}, 0);
  for (let i = 1; i <= top; i++) { window.clearTimeout(i); }
  out.timers = top;
  return out;
}
"""


async def settle(page: Page) -> None:
    for state, timeout in (("load", 20000), ("networkidle", 6000)):
        try:
            await page.wait_for_load_state(state, timeout=timeout)
        except Exception:
            pass


async def _dismiss_once(page: Page) -> str | None:
    for frame in page.frames:
        try:
            hit = await frame.evaluate(COOKIE_JS)
        except Exception:
            continue
        if hit:
            await page.wait_for_timeout(900)
            return hit
    return None


async def dismiss_cookies(page: Page) -> dict:
    """Click through cookie notices, including ones that appear late. Returns what was done."""
    clicks: list[str] = []
    for delay in (0, 1500, 2500):
        if delay:
            await page.wait_for_timeout(delay)
        for _ in range(2):
            hit = await _dismiss_once(page)
            if not hit:
                break
            clicks.append(hit)
            if hit.startswith("geo:"):  # a site chooser may reload the page
                await settle(page)
    hidden = 0
    try:
        if await page.evaluate(COOKIE_LEFT_JS, False):
            hidden = await page.evaluate(COOKIE_LEFT_JS, True)
            await page.wait_for_timeout(300)
    except Exception:
        pass
    return {"clicked": clicks, "hidden_fixed": hidden}


async def _render_all(page: Page) -> None:
    try:
        await page.add_style_tag(content=RENDER_ALL_CSS)
    except Exception:
        pass  # a strict CSP can refuse injected styles; capture as before


async def goto(page: Page, url: str) -> None:
    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=45000)
    except Exception:
        # one retry, waiting only for the response to start
        await page.goto(url, wait_until="commit", timeout=45000)
    await settle(page)


async def capture_desktop(browser: Browser, url: str, ua: str, out_raw: Path) -> dict:
    ctx = await browser.new_context(viewport=DESKTOP, user_agent=ua, locale="en-US", device_scale_factor=1)
    page = await ctx.new_page()
    t0 = time.time()
    try:
        await goto(page, url)
        load_s = round(time.time() - t0, 2)
        cookie = await dismiss_cookies(page)
        await page.wait_for_timeout(1000)
        try:
            paused = await page.evaluate(PAUSE_JS)
        except Exception as e:
            paused = {"error": type(e).__name__}
        await page.wait_for_timeout(200)
        await page.screenshot(path=out_raw / "desktop_first.png", animations="disabled", timeout=60000)
        await _render_all(page)
        await page.evaluate(SCROLL_JS, MAX_FULL_H)
        await page.wait_for_timeout(2500)  # let scroll-triggered counters finish
        revealed = await page.evaluate(REVEAL_JS)
        await page.wait_for_timeout(300)
        data = await page.evaluate(EXTRACT_JS)
        data["revealed_on_scroll"] = revealed
        data["carousel_pause"] = paused
        full_h = min(int(data["doc_height"]), MAX_FULL_H)
        shot_kwargs = dict(path=out_raw / "desktop_full.png", full_page=True, animations="disabled", timeout=90000)
        if data["doc_height"] > MAX_FULL_H:
            shot_kwargs["clip"] = {"x": 0, "y": 0, "width": DESKTOP["width"], "height": MAX_FULL_H}
        await page.screenshot(**shot_kwargs)
        (out_raw / "page.html").write_text(await page.content(), encoding="utf-8", errors="replace")
        data.update({"load_seconds": load_s, "cookie_banner": cookie, "full_shot_height": full_h})
        return data
    finally:
        await ctx.close()


async def capture_mobile(browser: Browser, url: str, version: str, out_raw: Path) -> dict:
    ua = (
        "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) "
        f"Chrome/{version.split('.')[0]}.0.0.0 Mobile Safari/537.36"
    )
    ctx = await browser.new_context(
        viewport=MOBILE, user_agent=ua, locale="en-US", device_scale_factor=2, is_mobile=True, has_touch=True
    )
    page = await ctx.new_page()
    try:
        await goto(page, url)
        cookie = await dismiss_cookies(page)
        await page.wait_for_timeout(800)
        await page.screenshot(path=out_raw / "mobile_first.png", animations="disabled", timeout=60000)
        await _render_all(page)
        await page.evaluate(SCROLL_JS, MAX_MOBILE_H)
        doc_h = await page.evaluate("Math.max(document.documentElement.scrollHeight, document.body.scrollHeight)")
        kwargs = dict(path=out_raw / "mobile_full.png", full_page=True, animations="disabled", timeout=90000)
        if doc_h > MAX_MOBILE_H:
            kwargs["clip"] = {"x": 0, "y": 0, "width": MOBILE["width"], "height": MAX_MOBILE_H}
        await page.screenshot(**kwargs)
        return {"doc_height": doc_h, "cookie_banner": cookie, "title": await page.title()}
    finally:
        await ctx.close()


async def capture_one(browser: Browser, row: dict, force: bool) -> dict:
    site_id, url = row["id"], row["url"]
    out_cap, out_raw = capture_dir(site_id), raw_dir(site_id)
    record_path = out_cap / "capture.json"
    if record_path.exists() and not force:
        prev = json.loads(record_path.read_text())
        if prev.get("status") == "ok":
            return {"id": site_id, "status": "skipped (already captured)"}
    out_cap.mkdir(parents=True, exist_ok=True)
    out_raw.mkdir(parents=True, exist_ok=True)

    record: dict = {
        "site_id": site_id,
        "name": row.get("name", site_id),
        "source_url": url,
        "source": row.get("_source", ""),
        "captured_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    robots = await asyncio.to_thread(robots_check, url)
    record["robots"] = robots
    if not robots["allowed"]:
        record["status"] = "robots_disallowed"
        record_path.write_text(json.dumps(redact(record), indent=1, ensure_ascii=False), encoding="utf-8", errors="replace")
        return {"id": site_id, "status": record["status"]}

    version = browser.version
    desktop_ua = (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) "
        f"Chrome/{version.split('.')[0]}.0.0.0 Safari/537.36"
    )
    try:
        desktop = await capture_desktop(browser, url, desktop_ua, out_raw)
        record["final_url"] = desktop.pop("url")
        record["desktop"] = desktop
        record["status"] = "ok"
    except Exception as e:
        record["status"] = "error"
        record["error"] = f"{type(e).__name__}: {str(e).splitlines()[0][:300]}"
        record_path.write_text(json.dumps(redact(record), indent=1, ensure_ascii=False), encoding="utf-8", errors="replace")
        return {"id": site_id, "status": f"error: {record['error']}"}
    try:
        record["mobile"] = await capture_mobile(browser, record["final_url"], version, out_raw)
    except Exception as e:
        record["mobile"] = {"error": f"{type(e).__name__}: {str(e).splitlines()[0][:300]}"}
    record_path.write_text(json.dumps(redact(record), indent=1, ensure_ascii=False), encoding="utf-8", errors="replace")
    d = record["desktop"]
    return {
        "id": site_id,
        "status": "ok",
        "blocks": len(d["blocks"]),
        "height": d["doc_height"],
        "cookie": d.get("cookie_banner"),
    }


async def run(source: Path, only: set[str] | None, concurrency: int, force: bool) -> list[dict]:
    rows = load_sources(source)
    for r in rows:
        r["_source"] = source.stem
    if only:
        rows = [r for r in rows if r["id"] in only]
    sem = asyncio.Semaphore(concurrency)
    results: list[dict] = []
    async with async_playwright() as p:
        browser = await p.chromium.launch()

        async def worker(row: dict) -> None:
            async with sem:
                try:
                    res = await asyncio.wait_for(capture_one(browser, row, force), timeout=300)
                except asyncio.TimeoutError:
                    res = {"id": row["id"], "status": "error: timed out after 300 s"}
                results.append(res)
                print(json.dumps(res, ensure_ascii=False), flush=True)

        await asyncio.gather(*(worker(r) for r in rows))
        await browser.close()
    return results
