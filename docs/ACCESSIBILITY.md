# Accessibility

Target: WCAG 2.2 Level A and AA. **No claim of full WCAG conformance is made.** Automated tools detect only a portion of issues (commonly estimated at well under half), so this page separates what is automatically verified from what needs a person.

## Automated coverage (every CI run)

`e2e/accessibility.spec.js` runs axe-core (`@axe-core/playwright`, tags `wcag2a wcag2aa wcag21a wcag21aa wcag22aa`) on:

- Initial state and API-response state of Evaluate, Get Charges, Get Available Catalogue and Refund
- Business-rule failure (Evaluate, conflicting TV), HTTP 400 error (Refund), and API-unavailable states
- 320px viewport (reflow, WCAG 1.4.10)

Explicit Playwright checks cover keyboard operation, visible focus (outline ≥ 2px), accessible names for all controls, landmarks/language/title/single `h1`, skip link, `aria-pressed` on operation buttons, polite live-region result announcements, `role="alert"` for errors, text-based (not colour-only) error identification, focusable scrollable panels and 24×24px target sizes (2.5.8).

Every scan writes a JSON report to `reports/accessibility/<scenario>.json` (rule ID, impact, WCAG tags, affected elements with selectors and HTML, remediation, plus `incomplete` items axe could not decide). The CI job publishes them as the `CATS-Accessibility-Reports` artefact and a violations-by-severity table in the job summary. Any violation fails the job.

## Defects found and fixed

| # | Finding | Found by | WCAG | Fix |
|---|---|---|---|---|
| 1 | JSON request/response panels scroll but are not keyboard-focusable (`scrollable-region-focusable`, serious) | axe-core | 2.1.1 | `tabindex="0"`, `role="region"` and `aria-label` on both `<pre>` elements |
| 2 | "Engineering sandbox" header text was 85%-opaque white on the brand gradient, ≈3.5:1 contrast (axe reports gradient text only as *incomplete*) | Manual calculation, now asserted in test | 1.4.3 | Solid white (≥ 4.5:1 on every gradient stop). Gradient unchanged |
| 3 | No way to bypass the header and navigation | Review | 2.4.1 | Added "Skip to main content" link (visible on focus) and `main#main` |
| 4 | Connection status changes were not announced | Review | 4.1.3 | `role="status"` on the status area; decorative dot `aria-hidden` |
| 5 | Request errors were announced only politely, mixed with success results | Review | 3.3.1 / 4.1.3 | Error results switch the region to `role="alert"`; success stays `aria-live="polite"` |

Brand colours, fonts and layout are unchanged.

## Known limitations / needs human judgement

- Contrast of text over the header gradient cannot be computed by axe; the white text is ≥ 4.5:1 against every stop (checked by calculation), but verify visually on any brand change.
- Checkboxes are 16px; the whole 40px+ row is the label hit area, so target size is met via the label.
- Screen-reader output quality (verbosity, reading order, announcement timing) is not automatically testable.
- The refund date inputs use native `type="date"`, whose accessibility varies by browser.

## Manual testing checklist

Record tester, date, browser, OS and assistive technology for each pass. Tick only what you actually observed.

### VoiceOver (macOS, Safari)
- [ ] Page title and language announced; landmarks (banner, navigation "Catalogue operations", main, contentinfo) listed in the rotor
- [ ] Heading order is sensible via rotor (one h1, then h2s)
- [ ] Each operation button announces name, "toggle button", and pressed state; description text is meaningful
- [ ] Every checkbox, select and date input announces its label and (for checkboxes) price/discount
- [ ] Fieldset legends (Requested products, Requested offers, Active products) are read with their group
- [ ] After "Run", the result is announced without moving focus; errors are announced immediately
- [ ] Status "API connected / unavailable" is announced
- [ ] Request/Response JSON regions can be entered and read; "Request JSON"/"Response JSON" disclosure state announced
- [ ] Refund: adding/removing a product line is perceivable; focus does not get lost after "Remove product"
- [ ] Decorative icons are not announced

### Keyboard only
- [ ] First Tab stop is the skip link; Enter moves to main content
- [ ] Logical tab order: header → operations → form → actions → response panels
- [ ] All controls operable with Enter/Space/arrow keys (select, checkboxes, date pickers)
- [ ] Focus indicator is always visible and not obscured (2.4.11)
- [ ] No keyboard traps; Escape closes native pickers
- [ ] Form can be submitted from any field with Enter where expected

### Zoom, reflow and display
- [ ] 200% browser zoom: no loss of content or function
- [ ] 400% zoom / 320 CSS px width: single column, no horizontal scrolling (except the JSON panels' own wrapping)
- [ ] Text-spacing override (line 1.5, paragraph 2×, letter 0.12em, word 0.16em): no clipping
- [ ] Windows High Contrast / forced-colours: controls and focus remain visible
- [ ] `prefers-reduced-motion`: no essential motion (none is used)
- [ ] Mobile: iOS VoiceOver and Android TalkBack can complete an Evaluate and a Refund

### Content
- [ ] Error messages explain what is wrong and how to fix it
- [ ] Colour is never the only indicator of valid/invalid results
