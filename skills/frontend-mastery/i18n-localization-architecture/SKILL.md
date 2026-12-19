---
name: i18n-localization-architecture
description: "Use for Next.js SSR and RSC internationalization with next-intl. Configure locale routing, type-check message keys, format ICU plurals, numbers and dates, and adapt layouts for RTL with logical CSS properties."
---

# Internationalization (i18n) & Localization Architecture

## Overview
Production architecture for multilingual Next.js App Router and React Server Component applications using **`next-intl`**, **ICU MessageFormat**, compile-time TypeScript key validation, and bidirectional **RTL logical CSS**. Preserves static/cached RSC rendering (including Next.js 15/16 Partial Prerendering and `'use cache'`), prevents shipping multi-locale JSON dictionaries to the browser, and guarantees layout symmetry across LTR (`en`, `vi`, `ja`) and RTL (`ar`, `he`, `fa`) scripts.

## Architecture & Core Rules
- **RSC-First Dictionary Isolation**: Resolve translations on the server via `getTranslations()` so full message catalogs stay at `0 KB` in client JavaScript bundles. When a Client Component requires dynamic strings, pass pre-formatted strings as props or scope `<NextIntlClientProvider>` strictly to the needed namespace via `pick(messages, ['Checkout'])`.
- **Static & Cache Compatibility**: Call `setRequestLocale(locale)` at the top of `app/[locale]/layout.tsx` and every statically rendered `[locale]` page after awaiting `params` so `next-intl` does not fall back to dynamic `headers()` reads.
- **Compile-Time Key & Interpolation Safety**: Augment `next-intl`'s global `AppConfig` / `IntlMessages` type from the canonical default locale (`messages/en.json`) so missing keys or mistyped ICU placeholders fail `tsc --noEmit`.
- **Logical CSS Only (Zero Physical Left/Right)**: Replace physical directional utilities (`ml-*`, `mr-*`, `pl-*`, `pr-*`, `left-*`, `right-*`, `text-left`, `rounded-l-*`) with CSS logical equivalents (`ms-*`, `me-*`, `ps-*`, `pe-*`, `start-*`, `end-*`, `text-start`, `rounded-s-*`).

## Production Implementation Blueprints

### 1. Locale Routing, Type-Safe Augmentation & Static-Safe RSC Layout
```ts
// i18n/routing.ts
import { defineRouting } from 'next-intl/routing';

export const routing = defineRouting({
  locales: ['en', 'vi', 'ar'] as const,
  defaultLocale: 'en',
  localePrefix: 'as-needed',
});

export type AppLocale = (typeof routing.locales)[number];
const RTL_LOCALES = new Set<AppLocale>(['ar']);
export const getLocaleDirection = (locale: AppLocale): 'ltr' | 'rtl' =>
  RTL_LOCALES.has(locale) ? 'rtl' : 'ltr';
```

```ts
// global.d.ts
import type enMessages from './messages/en.json';
import type { routing } from './i18n/routing';

declare module 'next-intl' {
  interface AppConfig {
    Locale: (typeof routing.locales)[number];
    Messages: typeof enMessages;
  }
}
```

```tsx
// app/[locale]/layout.tsx
import { notFound } from 'next/navigation';
import { hasLocale, NextIntlClientProvider } from 'next-intl';
import { getMessages, setRequestLocale } from 'next-intl/server';
import { getLocaleDirection, routing } from '@/i18n/routing';

export function generateStaticParams() {
  return routing.locales.map((locale) => ({ locale }));
}

export default async function LocaleLayout({
  children,
  params,
}: {
  children: React.ReactNode;
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  if (!hasLocale(routing.locales, locale)) notFound();

  // Enables static rendering / PPR without dynamic header opt-out
  setRequestLocale(locale);
  const messages = await getMessages();

  return (
    <html lang={locale} dir={getLocaleDirection(locale)} suppressHydrationWarning>
      <body className="min-h-dvh bg-background text-foreground antialiased">
        <NextIntlClientProvider locale={locale} messages={{ Common: messages.Common }}>
          {children}
        </NextIntlClientProvider>
      </body>
    </html>
  );
}
```

### 2. ICU Plurals, Currency, Dates & RTL Logical Component Styling
```json
// messages/en.json
{
  "Common": { "retry": "Try again" },
  "Cart": {
    "summary": "{count, plural, =0 {Your cart is empty} one {# item ready} other {# items ready}}",
    "updatedAt": "Updated {relativeTime}",
    "checkoutCta": "Pay {total}"
  }
}
```

```tsx
// app/[locale]/cart/cart-summary-card.tsx
import { getFormatter, getTranslations } from 'next-intl/server';
import { ArrowRight } from 'lucide-react';

export async function CartSummaryCard({
  itemCount,
  totalMinorUnits,
  currency,
  updatedAtIso,
}: {
  itemCount: number;
  totalMinorUnits: number;
  currency: 'USD' | 'VND' | 'AED';
  updatedAtIso: string;
}) {
  const [t, format] = await Promise.all([getTranslations('Cart'), getFormatter()]);
  const divisor = currency === 'VND' ? 1 : 100;

  const formattedTotal = format.number(totalMinorUnits / divisor, {
    style: 'currency',
    currency,
  });

  const relativeTime = format.relativeTime(new Date(updatedAtIso), new Date());

  return (
    <section className="flex items-center justify-between gap-4 rounded-xl border border-border bg-card ps-5 pe-4 py-4 text-start">
      <div className="space-y-1">
        <h2 className="text-base font-semibold">{t('summary', { count: itemCount })}</h2>
        <p className="text-xs text-muted-foreground">{t('updatedAt', { relativeTime })}</p>
      </div>
      <button
        type="button"
        disabled={itemCount === 0}
        className="inline-flex items-center gap-2 rounded-lg bg-primary ps-4 pe-3.5 py-2 text-sm font-medium text-primary-foreground disabled:opacity-50"
      >
        <span className="tabular-nums">{t('checkoutCta', { total: formattedTotal })}</span>
        <ArrowRight className="size-4 shrink-0 rtl:-scale-x-100" aria-hidden="true" />
      </button>
    </section>
  );
}
```

## Anti-Patterns & Failure Modes
| Anti-Pattern | Failure Mode | Production Fix |
| :--- | :--- | :--- |
| String concatenation for plurals (`count + ' ' + t('items')`) | Breaks Slavic, Arabic (6 plural forms: zero/one/two/few/many/other), and CJK grammar rules. | Always author single atomic ICU `{count, plural, ...}` messages. |
| Calling `new Date().toLocaleDateString()` without explicit `timeZone` | Server renders UTC date while browser hydrates local timezone, causing React hydration mismatches around midnight. | Configure explicit `timeZone` in `i18n/request.ts` and format via `useFormatter` / `getFormatter`. |
| Dumping entire `messages` JSON into root `<NextIntlClientProvider>` | Ships 100+ KB of unused admin/marketing translations to every public page load. | Keep text in RSCs via `getTranslations`, and pass only minimal namespaces (`Common`) to the client provider. |
| Hardcoding `ml-2`, `right-4`, `text-left`, or unmirrored directional chevrons | Broken alignment, overlapping close buttons, and backward navigation arrows in Arabic/Hebrew RTL views. | Enforce logical Tailwind classes (`ms-2`, `end-4`, `text-start`) and apply `rtl:-scale-x-100` to directional icons. |

## Verification Checklist
- [ ] Every locale JSON file contains identical nested key structures validated against the canonical `en.json` schema in CI.
- [ ] `<html lang={locale} dir={dir}>` sets both language and text direction accurately before hydration.
- [ ] Switching to `ar` (`dir="rtl"`) flips padding, borders, popovers, and directional arrows cleanly without horizontal overflow.
- [ ] Zero currency decimals are assumed (`JPY`, `VND` minor units vs. 2-decimal `USD`, 3-decimal `KWD` handled accurately).
