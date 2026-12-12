/* FE-Kit: Web Awesome, the look's library (GP, 11 Dec 2026, dec11 part C4-C8). A classic script, named in
   web/rightcost.html before the pages (index() stamps it as every page file); import() inside it, so CI's parse step
   (node --check) still reads it.
   - Web Awesome 3.15.0 (web/vendor/webawesome-3.15.0/, MIT, as released): not its autoloader. webawesome.js first, its
     base path set, then the two icon libraries registered again against files of this app (web/icons/wa/): "default"
     (the app's own icons, web/shell-base.js ICONS as files) and "system" (the few Font Awesome Free icons the components
     draw: a tick, a chevron, a close ×). Only then the components the app uses: a component drawn before the libraries
     are registered would ask Web Awesome's own, from fontawesome.com or a data: address, which the CSP refuses.
   - RP_WA.ready: a promise kept once the components are defined (or refused: the shared pieces then draw today's markup,
     web/shell-base.js). RP_WA.on(): true once they are.
   - Offline (C8): the page hands the service worker every /vendor/ and /icons/ address it loaded (they come by import(),
     so they are not in the page's HTML), on every load, as each deploy's new worker starts with empty caches. */
"use strict";
window.RP_WA = (function () {
  const BASE = "/vendor/webawesome-3.15.0";
  // exactly the components the app uses (C4): the shared pieces (menus, pop-ups, side sheets, toasts, tooltips, an icon
  // button) and the controls of the pages rebuilt in the new look (E-J: buttons, selects, tick boxes, switches, tags, text boxes)
  const COMPONENTS = ["icon", "button", "dropdown", "dropdown-item", "divider", "dialog", "drawer", "toast", "toast-item", "tooltip",
    "input", "select", "option", "checkbox", "switch", "tag"];
  // a first visit fills the browser's default 250 entries before the hand-over below reads them
  try { performance.setResourceTimingBufferSize(1000); } catch (e) { /* an older browser: the worker keeps them on the next load */ }
  let on = false;
  const ready = (async () => {
    const wa = await import(BASE + "/webawesome.js");
    wa.setBasePath(BASE);
    // the app's own icons: the stroke icons of web/shell-base.js ICONS, one file each
    wa.registerIconLibrary("default", { resolver: name => `/icons/wa/${encodeURIComponent(name)}.svg` });
    // the components' own: Font Awesome Free's solid and regular, the few they draw (licence comment kept in each file)
    wa.registerIconLibrary("system", {
      resolver: (name, family, variant) => `/icons/wa/system/${variant === "regular" ? "regular" : "solid"}/${encodeURIComponent(name)}.svg`,
      mutator: svg => { if (!svg.hasAttribute("fill")) svg.setAttribute("fill", "currentColor"); },
    });
    await Promise.all(COMPONENTS.map(c => import(`${BASE}/components/${c}/${c}.js`)));
    await Promise.all(COMPONENTS.map(c => customElements.whenDefined("wa-" + c)));
    on = true;
    document.documentElement.classList.add("wa-ready");
    return wa;
  })();
  ready.catch(() => { /* offline on a first visit, or refused: the shared pieces keep today's markup */ });

  // the hand-over to the service worker (web/sw.js "keep"), once it is active and the components are in
  const handOver = () => {
    if (!("serviceWorker" in navigator) || !window.isSecureContext) return;
    navigator.serviceWorker.ready.then(reg => {
      const urls = [...new Set(performance.getEntriesByType("resource").map(e => e.name).filter(u => {
        try { const x = new URL(u); return x.origin === location.origin && /^\/(vendor|icons)\//.test(x.pathname); } catch (e) { return false; }
      }))];
      if (urls.length && reg.active) reg.active.postMessage({ type: "keep", urls });
    }).catch(() => null);
  };
  ready.then(() => { if (document.readyState === "complete") handOver(); else addEventListener("load", handOver, { once: true }); }, () => null);
  // icons drawn later (a menu opened, a page with icons) are handed over too, a few seconds after the first
  ready.then(() => setTimeout(handOver, 8000), () => null);

  return { ready, on: () => on, BASE };
})();
