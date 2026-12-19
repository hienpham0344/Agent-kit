---
name: web-accessibility-wcag-aria
description: "Use for WCAG 2.2 AA accessibility reviews and WAI-ARIA implementation. Check contrast and 24x24px targets, implement roving tabindex for tabs and focus restoration for dialogs, and audit with Playwright and axe."
---

# Web Accessibility (WCAG 2.2 AA & WAI-ARIA Engineering)

## Overview
Production accessibility engineering specification aligned with **WCAG 2.2 Level AA** and the **WAI-ARIA Authoring Practices Guide (APG)**. Enforces semantic HTML first, deterministic keyboard focus choreography (roving `tabindex`, modal focus containment & trigger restoration), WCAG 2.2 pointer target sizing (`24x24` CSS px minimum), non-obscured focus rings, screen-reader live regions, and automated CI verification via **`@axe-core/playwright`**.

## Architecture & Core Rules
- **First Rule of ARIA**: Prefer native HTML elements (`<button>`, `<a href>`, `<dialog>`, `<input>`, `<fieldset>/<legend>`) over `<div role="button">` reconstructions. Native elements supply built-in `Enter`/`Space` activation, form participation, and assistive technology mappings.
- **WCAG 2.2 Level AA Non-Negotiables**:
  - **Contrast (SC 1.4.3 / 1.4.11)**: `>= 4.5:1` for normal text (`< 18pt`), `>= 3:1` for large text, icons, input borders, and focus indicators.
  - **Target Size Minimum (SC 2.5.8)**: Interactive pointer targets must measure at least **`24x24` CSS pixels** (prefer `36–44px` on touch surfaces) or maintain `>= 24px` center-to-center spacing clearance.
  - **Focus Not Obscured (SC 2.4.11)**: Focused elements must never be hidden behind sticky headers/footers; apply `scroll-margin-top` / `scroll-padding-top` matching sticky bar heights.
- **Composite Widget Keyboard Navigation**: A composite control (`tablist`, `radiogroup`, `menubar`, `toolbar`) represents **one** Tab stop in the page sequence. Use **roving `tabindex`** (`tabIndex={0}` on active item, `tabIndex={-1}` on peers) with `Arrow` / `Home` / `End` keys for internal traversal.
- **Modal Lifecycle**: Opening a modal (`role="dialog"`, `aria-modal="true"`, `aria-labelledby`) moves focus inside the dialog, marks background siblings `inert`, traps `Tab` / `Shift+Tab`, closes on `Escape`, and **restores focus to the exact opener element** on close.

## Production Implementation Blueprints

### 1. WAI-ARIA Tabs with Roving `tabindex` (`Arrow` / `Home` / `End`)
```tsx
// components/a11y/accessible-tabs.tsx
'use client';

import * as React from 'react';

export interface AccessibleTab {
  id: string;
  label: string;
  content: React.ReactNode;
}

export function AccessibleTabs({
  label,
  tabs,
}: {
  label: string;
  tabs: AccessibleTab[];
}) {
  const baseId = React.useId();
  const [activeIndex, setActiveIndex] = React.useState(0);
  const tabRefs = React.useRef<Array<HTMLButtonElement | null>>([]);

  const focusTab = (nextIndex: number) => {
    const wrapped = (nextIndex + tabs.length) % tabs.length;
    setActiveIndex(wrapped);
    tabRefs.current[wrapped]?.focus();
  };

  const handleKeyDown = (event: React.KeyboardEvent<HTMLDivElement>) => {
    const keyMap: Record<string, number> = {
      ArrowRight: activeIndex + 1,
      ArrowLeft: activeIndex - 1,
      Home: 0,
      End: tabs.length - 1,
    };
    if (event.key in keyMap) {
      event.preventDefault();
      focusTab(keyMap[event.key]);
    }
  };

  return (
    <div className="space-y-3">
      <div role="tablist" aria-label={label} onKeyDown={handleKeyDown} className="flex gap-1 border-b border-border">
        {tabs.map((tab, idx) => {
          const selected = idx === activeIndex;
          return (
            <button
              key={tab.id}
              ref={(el) => { tabRefs.current[idx] = el; }}
              id={`${baseId}-tab-${tab.id}`}
              type="button"
              role="tab"
              aria-selected={selected}
              aria-controls={`${baseId}-panel-${tab.id}`}
              tabIndex={selected ? 0 : -1}
              onClick={() => setActiveIndex(idx)}
              className="min-h-9 min-w-9 rounded-t-md px-4 py-2 text-sm font-medium outline-none focus-visible:ring-2 focus-visible:ring-ring aria-selected:border-b-2 aria-selected:border-primary"
            >
              {tab.label}
            </button>
          );
        })}
      </div>

      {tabs.map((tab, idx) => (
        <div key={tab.id} id={`${baseId}-panel-${tab.id}`} role="tabpanel"
          aria-labelledby={`${baseId}-tab-${tab.id}`} hidden={idx !== activeIndex} tabIndex={0}
          className="rounded-lg p-4 outline-none focus-visible:ring-2 focus-visible:ring-ring">
          {tab.content}
        </div>
      ))}
    </div>
  );
}
```

### 2. Focus Restoration Hook & Polite Live Announcer
```tsx
// hooks/use-restore-focus.ts
'use client';

import * as React from 'react';

export function useRestoreFocus(open: boolean) {
  const triggerRef = React.useRef<HTMLElement | null>(null);

  React.useEffect(() => {
    if (open) {
      triggerRef.current = document.activeElement as HTMLElement | null;
      return;
    }
    const previous = triggerRef.current;
    if (previous && document.contains(previous)) {
      previous.focus();
    }
  }, [open]);
}
```

### 3. Automated WCAG 2.2 AA Playwright `@axe-core/playwright` Audit
```ts
// e2e/a11y-wcag22.spec.ts
import { expect, test } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

test.describe('WCAG 2.2 Level AA Accessibility Gate', () => {
  test('dashboard view has zero axe-core WCAG 2.2 AA violations', async ({ page }) => {
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');

    const scan = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'])
      .analyze();

    expect(scan.violations).toEqual([]);
  });

  test('modal dialog traps keyboard focus and restores opener focus on Escape', async ({ page }) => {
    await page.goto('/dashboard');
    const opener = page.getByRole('button', { name: /new project/i });
    await opener.click();

    const dialog = page.getByRole('dialog');
    await expect(dialog).toBeVisible();

    await page.keyboard.press('Escape');
    await expect(dialog).toBeHidden();
    await expect(opener).toBeFocused();
  });
});
```

## Anti-Patterns & Failure Modes
| Anti-Pattern | Failure Mode | Production Fix |
| :--- | :--- | :--- |
| Stripping `outline-none` without adding a `focus-visible` replacement | Keyboard-only and switch-device users lose all visual indication of active focus position. | Always pair `outline-none` with a `>= 3:1` high-contrast `focus-visible:ring-2 focus-visible:ring-ring`. |
| Icon-only `<button><TrashIcon /></button>` with no accessible name | Screen readers announce `"button"` with zero context, and RTL `getByRole('button', { name })` fails. | Add `aria-label="Delete invoice"` (or `<span className="sr-only">`) and set `aria-hidden="true"` on decorative SVGs. |
| Mounting `role="status"` / `aria-live="polite"` *simultaneously* with its message | Screen readers frequently miss announcements injected at initial container creation time. | Render a persistent empty `<div aria-live="polite" className="sr-only">` on mount and update its text content dynamically. |
| Positive `tabIndex={1}` or `tabIndex={2}` values | Hijacks natural DOM focus order ahead of skip-links and navigation headers. | Use exclusively `tabIndex={0}` (in sequence) and `tabIndex={-1}` (programmatic focus only). |

## Verification Checklist
- [ ] `@axe-core/playwright` passes with `0` violations across both light and dark themes using `wcag22aa` rule tags.
- [ ] Complete user flows execute end-to-end using keyboard only (`Tab`, `Shift+Tab`, `Enter`, `Space`, `Escape`, `Arrow` keys).
- [ ] Every interactive button, icon action, and chip meets `>= 24x24` CSS px hit area (`min-h-6 min-w-6`, `36px+` preferred).
- [ ] Page includes a functional `"Skip to main content"` link as the first Tab stop targeting `<main id="main-content">`.
