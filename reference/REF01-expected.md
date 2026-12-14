# REF01 expected behaviour: webindustry.co.uk

**Status:** confirmed by the owner on 14 December 2026. Google Analytics is intended to run only with **marketing** consent, and only the owner can edit the GTM container.
**Owner:** Web Industry Ltd (the author's company)
**URL tested:** `https://webindustry.co.uk/`
**Prepared:** 14 December 2026, from the live homepage's HTML, the site's JavaScript bundles and the public Google Tag Manager container. It was **not** prepared by running the harness, so it gives an independent check on it.

Update this file, with the date, whenever the site's cookie, consent or tag setup changes. Each run is compared with the version that was current on the day of the run.

---

## How the site is set up

| Part | Setting | Evidence |
|---|---|---|
| Consent banner | vanilla-cookieconsent v3. Categories: `necessary` (always on), `analytics` (off by default), `marketing` (off by default). Bottom bar, with a settings box. | bundle `4-…js` config; bundle `59-…js` library |
| Consent record | cookie `cc_cookie`, first party, 182 days, `Secure`, `SameSite=Lax`, path `/` | bundle `59-…js` |
| Script blocking | `manageScriptTags` is on. The GTM loader sits in `<script type="text/plain" data-category="marketing">`, so it does not run until **marketing** is accepted. | homepage `<head>` |
| Tag manager | `GTM-MC8694J5`. Holds one tag, a Google tag for **GA4 `G-JWEEMLQ3W7`**, which fires on every page (`gtm.js`) with `send_page_view=true`. The tag has no consent settings of its own, because the banner blocks the whole container. | `gtm.js?id=GTM-MC8694J5` |
| Lead-magnet form | The page script injects `https://hub.webindustry.co.uk/egapps_form/js/embed.js` (form `5x-website-mistakes-guide`) on load, **not gated by consent**. That script fetches the form definition from `hub.webindustry.co.uk`. It does not read or write cookies or storage itself. `data-no-style="true"`, so no stylesheet is requested. Cloudflare Turnstile (`challenges.cloudflare.com`) loads only if a form submission is answered with `captcha_required`. | bundle `page-…js`; `embed.js` |
| Hub server cookie | The form-definition response sends `Set-Cookie: csrfToken=…; path=/; HttpOnly`, a session cookie on `hub.webindustry.co.uk`. The `fetch()` call sets no `credentials` option, so cross-origin it defaults to `same-origin`, and the browser should **discard** the cookie. | response headers, 14 Dec 2026 |
| Other third parties | None. The `<noscript>` GTM iframe runs only when JavaScript is off. The links to `developers.google.com` and `web.dev` are ordinary links. Font URLs appear only in Next.js library code, not in the page. | homepage HTML, CSS |

---

## Expected observations

### 1. Before any choice (clean profile, first load)

| Item | Expected |
|---|---|
| Cookies, first party | **none** |
| Cookies, on `hub.webindustry.co.uk` | **none**. `csrfToken` is sent by the server but should be discarded (see above). If the harness records it, check whether the fetch call has changed; it is a security token (`strictly_necessary`), not a finding. |
| Cookies, third party | **none** |
| localStorage / sessionStorage | **none** (the banner stores consent in a cookie; the form script uses no storage) |
| Requests to `hub.webindustry.co.uk` | **yes, before consent**: `GET /egapps_form/js/embed.js` and `GET /egapps-form/definition/…/5x-website-mistakes-guide` |
| Requests to `googletagmanager.com` / `google-analytics.com` / `challenges.cloudflare.com` | **none** |
| Banner | shown on the first layer, with accept and reject controls |
| `consent_required` cookies | **0** |

### 2. After "Reject all" (or "Necessary only")

| Item | Expected |
|---|---|
| Cookies | `cc_cookie` only (`strictly_necessary`) |
| Google requests | none, on this page or on reload |
| `consent_required` cookies | **0**, on reload and on a second page view |

### 3. After "Accept all"

| Item | Expected |
|---|---|
| Cookies | `cc_cookie`; `_ga`; `_ga_JWEEMLQ3W7` (first party, `.webindustry.co.uk`; Google sets 2 years, but current Chrome caps cookie lifetime at about 400 days) |
| Requests | `www.googletagmanager.com/gtm.js?id=GTM-MC8694J5`; `www.googletagmanager.com/gtag/js?id=G-JWEEMLQ3W7`; GA4 collect hits to `*.google-analytics.com` |
| Harness classification | `_ga` and `_ga_JWEEMLQ3W7` → `statistical` (§2 of the pre-registration). `cc_cookie` → `unclassified` unless added to the dictionary. `csrfToken`, if ever seen, → `unclassified`, because the dictionary has only lowercase `csrftoken`. |

### 4. Accept analytics only, marketing off

| Item | Expected |
|---|---|
| Cookies | `cc_cookie` only. GTM is tagged as `marketing`, so GA4 does **not** load. |

---

## Differences between the banner's cookie table and what the site does

These don't affect the test, but the banner's cookie table doesn't match what the site does. You may want to fix them on the site. If you do, record the date here.

1. **`_ga` / `_gat` are listed under Marketing.** This is intended: the owner confirmed that GA4 runs only with marketing consent. Accepting only "Performance and Analytics" does not load GA4.
2. **`CONSENT` is listed as necessary, on `webindustry.co.uk`.** That name is a Google cookie set on `google.com`/`youtube.com`, and nothing on the homepage sets it.
3. **Inspectlet (`__insp*`) is listed under analytics**, but no Inspectlet script is loaded.
4. **`__Secure-ENID` on `google.com` is listed under analytics.** It's a Google cookie on Google's own domain, and this site does not set it.
5. **`_gat` is described as used by Google Tag Manager.** GA4 through GTM does not normally set `_gat`.

---

## Limits of this draft

- The hub form makes requests before consent. They go to your own subdomain and set no stored cookie, so they are not a `consent_required` event. A harness that counts every pre-consent request to a subdomain as third-party should show them, and that's worth checking.
- Only the homepage was examined. Other pages may embed video, maps or forms that set third-party cookies, but the reference test uses the homepage only.
- Only the owner can edit the GTM container. Any change to it is a change to the reference site, and must be recorded here before the next run.
- It assumes vanilla-cookieconsent behaves as documented. The harness run is what tests that.
