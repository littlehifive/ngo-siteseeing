// Runs inside the page (Playwright page.evaluate). Returns positioned text blocks, images, links
// and page metadata. All boxes are in document coordinates (CSS px from the top-left of the page).
() => {
  const vw = window.innerWidth;
  const vh = window.innerHeight;
  const sx = window.scrollX;
  const sy = window.scrollY;

  const SKIP_TAGS = new Set(["SCRIPT", "STYLE", "NOSCRIPT", "TEMPLATE", "TITLE", "OPTION"]);

  const region = (el) => {
    if (el.closest('footer, [role="contentinfo"]')) return "footer";
    if (el.closest('nav, [role="navigation"]')) return "nav";
    if (el.closest('header, [role="banner"]')) return "header";
    return "main";
  };
  const isVisible = (el) => {
    if (!el || !el.checkVisibility) return true;
    return el.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true });
  };
  const box = (r) => ({
    x: Math.round(r.left + sx),
    y: Math.round(r.top + sy),
    w: Math.round(r.width),
    h: Math.round(r.height),
  });
  const offscreenX = (r) => r.right <= 0 || r.left >= vw;
  // True when an ancestor with overflow hidden/clip cuts off most of the rect: text in a collapsed
  // accordion or "+ Info" card, or a carousel slide parked inside its track. Scroll containers
  // (auto/scroll) are left alone, since some sites wrap the whole page in one.
  const clippedOut = (el, r) => {
    const area = Math.max(1, r.width * r.height);
    let l = r.left, t = r.top, rr = r.right, b = r.bottom;
    for (let cur = el.parentElement; cur && cur !== document.body && cur !== document.documentElement; cur = cur.parentElement) {
      const cs = getComputedStyle(cur);
      const cx = cs.overflowX === "hidden" || cs.overflowX === "clip";
      const cy = cs.overflowY === "hidden" || cs.overflowY === "clip";
      if (!cx && !cy) continue;
      const c = cur.getBoundingClientRect();
      if (cx) { l = Math.max(l, c.left); rr = Math.min(rr, c.right); }
      if (cy) { t = Math.max(t, c.top); b = Math.min(b, c.bottom); }
      if (rr <= l || b <= t) return true;
    }
    return (rr - l) * (b - t) < 0.2 * area;
  };
  const firstFamily = (f) => clean((f || "").split(",")[0].replace(/["']/g, ""));
  const transparent = (c) => !c || c === "transparent" || /rgba\([^)]*,\s*0\)$/.test(c);
  let hiddenClipped = 0;
  const clean = (s) => (s || "").replace(/\s+/g, " ").trim();

  // ---- links and buttons -------------------------------------------------
  const linkEls = [];
  const linkIndex = new Map();
  const links = [];
  const host = location.hostname.replace(/^www\./, "");
  for (const el of document.querySelectorAll('a[href], button, [role="button"], input[type="submit"]')) {
    if (!isVisible(el)) continue;
    const r = el.getBoundingClientRect();
    if (r.width < 2 || r.height < 2 || offscreenX(r)) continue;
    if (clippedOut(el, r)) { hiddenClipped++; continue; }
    let text = clean(el.innerText || el.value || "");
    if (!text) text = clean(el.getAttribute("aria-label") || el.getAttribute("title") || "");
    if (!text) {
      const img = el.querySelector("img[alt]");
      if (img) text = clean(img.getAttribute("alt"));
    }
    if (!text) continue;
    let href = null;
    let internal = null;
    if (el.tagName === "A") {
      try {
        const u = new URL(el.getAttribute("href"), location.href);
        href = u.href;
        internal = u.hostname.replace(/^www\./, "") === host;
      } catch (e) {
        href = el.getAttribute("href");
      }
    }
    linkIndex.set(el, links.length);
    linkEls.push(el);
    links.push({
      kind: el.tagName === "A" ? "link" : "button",
      text: text.slice(0, 160),
      href,
      internal,
      region: region(el),
      box: box(r),
    });
    if (r.top + sy < 2 * vh) {
      const cs = getComputedStyle(el);
      links[links.length - 1].style = {
        bg: cs.backgroundColor,
        color: cs.color,
        border: cs.borderTopWidth !== "0px" && cs.borderTopStyle !== "none" ? `${cs.borderTopWidth} ${cs.borderTopColor}` : null,
        radius: cs.borderTopLeftRadius,
        weight: parseInt(cs.fontWeight, 10) || 400,
        transform: cs.textTransform,
        font: firstFamily(cs.fontFamily),
        size: Math.round(parseFloat(cs.fontSize) || 0),
      };
    }
    if (links.length >= 600) break;
  }

  // ---- text blocks ---------------------------------------------------------
  // Group visible text nodes by their nearest non-inline ancestor.
  const blockOf = (el) => {
    let cur = el;
    while (cur && cur !== document.body) {
      const d = getComputedStyle(cur).display;
      if (d !== "inline" && d !== "contents") return cur;
      cur = cur.parentElement;
    }
    return cur || document.body;
  };
  const groups = new Map();
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let node;
  let hiddenOffscreen = 0;
  while ((node = walker.nextNode())) {
    const raw = node.nodeValue;
    if (!raw || !raw.trim()) continue;
    const p = node.parentElement;
    if (!p || SKIP_TAGS.has(p.tagName) || p.closest("svg")) continue;
    if (!isVisible(p)) continue;
    const range = document.createRange();
    range.selectNodeContents(node);
    const rects = Array.from(range.getClientRects()).filter((r) => r.width > 0 && r.height > 0);
    if (!rects.length) continue;
    const blk = blockOf(p);
    let g = groups.get(blk);
    if (!g) {
      g = { el: blk, parts: [], rects: [], styleEl: p };
      groups.set(blk, g);
    }
    g.parts.push(raw);
    g.rects.push(...rects);
  }
  const blocks = [];
  for (const g of groups.values()) {
    const text = clean(g.parts.join(""));
    if (!text) continue;
    let l = Infinity, t = Infinity, rr = -Infinity, b = -Infinity;
    for (const r of g.rects) {
      l = Math.min(l, r.left); t = Math.min(t, r.top);
      rr = Math.max(rr, r.right); b = Math.max(b, r.bottom);
    }
    const r = { left: l, top: t, right: rr, bottom: b, width: rr - l, height: b - t };
    if (offscreenX(r)) { hiddenOffscreen++; continue; }
    if (clippedOut(g.styleEl, r)) { hiddenClipped++; continue; }
    const cs = getComputedStyle(g.styleEl);
    const heading = g.styleEl.closest("h1,h2,h3,h4,h5,h6");
    const linkEl = g.styleEl.closest('a[href], button, [role="button"]');
    const li = linkEl && linkIndex.has(linkEl) ? linkIndex.get(linkEl) : null;
    // A block is "link text" when the whole block is the label of one link or button.
    const linkText = li !== null && clean(linkEl.innerText) === text;
    blocks.push({
      text: text.slice(0, 2000),
      tag: g.el.tagName.toLowerCase(),
      heading: heading ? heading.tagName.toLowerCase() : null,
      font_px: Math.round(parseFloat(cs.fontSize) || 0),
      font_weight: parseInt(cs.fontWeight, 10) || 400,
      font_family: firstFamily(cs.fontFamily),
      color: cs.color,
      transform: cs.textTransform !== "none" ? cs.textTransform : null,
      letter_spacing: cs.letterSpacing !== "normal" ? cs.letterSpacing : null,
      region: region(g.el),
      link: li,
      link_text: linkText,
      box: box(r),
    });
  }

  // ---- images, video, large backgrounds --------------------------------------
  const images = [];
  for (const img of document.images) {
    if (!isVisible(img)) continue;
    const r = img.getBoundingClientRect();
    if (r.width < 24 || r.height < 16 || offscreenX(r)) continue;
    if (clippedOut(img, r)) continue;
    const a = img.closest("a[href]");
    const rad = [img, img.parentElement].map((e) => (e ? getComputedStyle(e).borderTopLeftRadius : "0px")).find((v) => v && v !== "0px") || "0px";
    images.push({
      kind: "img",
      alt: clean(img.getAttribute("alt") || "").slice(0, 200),
      src: (img.currentSrc || img.src || "").slice(0, 300),
      region: region(img),
      link: a && linkIndex.has(a) ? linkIndex.get(a) : null,
      radius: rad,
      box: box(r),
    });
  }
  for (const svg of document.querySelectorAll("svg")) {
    if (svg.parentElement && svg.parentElement.closest("svg")) continue;
    if (!isVisible(svg)) continue;
    const r = svg.getBoundingClientRect();
    if (r.width < 60 || r.height < 24 || offscreenX(r)) continue;
    const label = clean(
      svg.getAttribute("aria-label") || (svg.querySelector("title") || {}).textContent || ""
    );
    const a = svg.closest("a[href]");
    images.push({
      kind: "svg",
      alt: label.slice(0, 200),
      src: "",
      region: region(svg),
      link: a && linkIndex.has(a) ? linkIndex.get(a) : null,
      box: box(r),
    });
  }
  for (const v of document.querySelectorAll("video, iframe")) {
    if (!isVisible(v)) continue;
    const r = v.getBoundingClientRect();
    if (r.width < 120 || r.height < 80 || offscreenX(r)) continue;
    const src = v.tagName === "VIDEO" ? v.currentSrc || v.src || "" : v.src || "";
    if (v.tagName === "IFRAME" && !/youtube|vimeo|wistia|player|video/i.test(src)) continue;
    images.push({
      kind: "video",
      alt: clean(v.getAttribute("title") || v.getAttribute("aria-label") || "").slice(0, 200),
      src: src.slice(0, 300),
      region: region(v),
      link: null,
      box: box(r),
    });
  }
  const bigArea = 0.15 * vw * vh;
  for (const el of document.body.querySelectorAll("*")) {
    const r = el.getBoundingClientRect();
    if (r.width * r.height < bigArea || offscreenX(r)) continue;
    const bg = getComputedStyle(el).backgroundImage;
    if (!bg || bg === "none" || !bg.includes("url(")) continue;
    if (!isVisible(el)) continue;
    images.push({
      kind: "background",
      alt: "",
      src: (bg.match(/url\(["']?([^"')]+)/) || [])[1] || "",
      region: region(el),
      link: null,
      box: box(r),
    });
    if (images.length > 400) break;
  }

  // ---- design: page sections and header ---------------------------------------
  // Full-width painted bands down the page (the innermost one wins at each height), so the
  // alternation of light, dark and photo sections can be described.
  const bands = [];
  for (const el of document.body.querySelectorAll("*")) {
    const r = el.getBoundingClientRect();
    if (r.width < 0.9 * vw || r.height < 120) continue;
    const cs = getComputedStyle(el);
    const img = cs.backgroundImage && cs.backgroundImage.includes("url(");
    const vid = el.tagName === "VIDEO";
    if (transparent(cs.backgroundColor) && !img && !vid && !cs.backgroundImage.includes("gradient")) continue;
    if (!isVisible(el)) continue;
    bands.push({ y0: r.top + sy, y1: r.bottom + sy, area: r.width * r.height,
                 bg: transparent(cs.backgroundColor) ? null : cs.backgroundColor,
                 image: !!(img || vid), gradient: cs.backgroundImage.includes("gradient") });
    if (bands.length > 800) break;
  }
  for (const im of images) {
    if (im.box.w >= 0.9 * vw && im.box.h >= 120 && im.kind !== "svg")
      bands.push({ y0: im.box.y, y1: im.box.y + im.box.h, area: im.box.w * im.box.h, bg: null, image: true, gradient: false });
  }
  const sections = [];
  const pageBg = transparent(getComputedStyle(document.body).backgroundColor)
    ? getComputedStyle(document.documentElement).backgroundColor
    : getComputedStyle(document.body).backgroundColor;
  const maxY = Math.min(document.documentElement.scrollHeight, 16000);
  for (let y = 0; y < maxY; y += 40) {
    let best = null;
    for (const b of bands) if (b.y0 <= y && y < b.y1 && (!best || b.area < best.area)) best = b;
    const key = best ? (best.image ? "image" : best.bg || (best.gradient ? "gradient" : pageBg)) : pageBg;
    const last = sections[sections.length - 1];
    if (last && last.fill === key) last.y1 = y + 40;
    else sections.push({ y0: y, y1: y + 40, fill: key });
  }
  const headerEl = document.querySelector('header, [role="banner"]');
  let header = null;
  if (headerEl) {
    const hcs = getComputedStyle(headerEl);
    const hr = headerEl.getBoundingClientRect();
    header = { position: hcs.position, height: Math.round(hr.height), bg: hcs.backgroundColor };
  }
  const bodyCs = getComputedStyle(document.body);
  const design = {
    page_bg: pageBg,
    body_font: firstFamily(bodyCs.fontFamily),
    header,
    sections: sections.filter((x) => x.y1 - x.y0 >= 80).slice(0, 60),
  };

  const meta = (sel) => {
    const m = document.querySelector(sel);
    return m ? clean(m.getAttribute("content")) : null;
  };
  const docH = Math.max(
    document.documentElement.scrollHeight,
    document.body ? document.body.scrollHeight : 0
  );

  return {
    url: location.href,
    title: clean(document.title),
    lang: document.documentElement.getAttribute("lang"),
    description: meta('meta[name="description"]'),
    og_title: meta('meta[property="og:title"]'),
    og_description: meta('meta[property="og:description"]'),
    generator: meta('meta[name="generator"]'),
    viewport: { width: vw, height: vh },
    doc_height: docH,
    hidden_offscreen_blocks: hiddenOffscreen,
    hidden_clipped: hiddenClipped,
    design,
    blocks,
    images,
    links,
  };
}
