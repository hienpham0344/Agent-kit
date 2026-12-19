---
name: shadcn-tailwind-v4-design-tokens
description: "Use when building a CSS-first shadcn/ui design system with Tailwind CSS v4. Map semantic OKLCH colors to @theme inline tokens, compose CVA variants with Radix Slot and prevent dark mode hydration mismatches during SSR."
---

# Shadcn & Tailwind CSS v4 Design Token Architecture

## Overview
Production blueprint for building accessible, multi-theme React 19 component systems on **Tailwind CSS v4** and **shadcn/ui**. Replaces legacy `tailwind.config.js` files and brittle HSL channel splitting with CSS-first `@theme inline` directives, perceptually uniform **OKLCH** semantic tokens, **Class Variance Authority (CVA)** compound variants, `data-slot` targeting, and polymorphic **Radix `Slot`** / **Base UI** composition.

## Architecture & Core Rules
- **CSS-First Configuration**: Define every design token in CSS (`app/globals.css`) via `@import "tailwindcss"` and `@theme inline`. Do not introduce JavaScript theme config files unless integrating legacy plugins.
- **Two-Tier OKLCH Token Hierarchy**:
  1. **Theme Context Variables (`:root` / `.dark`)**: Raw `oklch(L C H)` values paired strictly as `<surface>` and `<surface>-foreground` (`--primary` / `--primary-foreground`, `--card` / `--card-foreground`).
  2. **Utility Bridge (`@theme inline`)**: Maps `--color-<token>: var(--<token>)` so utilities like `bg-primary/90` and `ring-ring/50` compose native CSS `color-mix()` alpha modifiers cleanly.
- **React 19 Primitive Hygiene**: Pass `ref` as a standard prop (never `React.forwardRef`), stamp every primitive root with `data-slot="<component>"`, and expose `asChild` via `@radix-ui/react-slot` so links and triggers share styling without extra DOM wrappers.
- **Zero-Flash Dark Mode**: Pair class-driven dark mode (`@custom-variant dark (&:is(.dark *));`) with synchronous `<head>` theme resolution and `suppressHydrationWarning` on `<html>`.

## Production Implementation Blueprints

### 1. Tailwind CSS v4 `@theme inline` & OKLCH Semantic Layer
```css
/* app/globals.css */
@import "tailwindcss";
@custom-variant dark (&:is(.dark *));

:root {
  --radius: 0.625rem;
  --background: oklch(0.99 0.002 247.8); --foreground: oklch(0.145 0.014 252.4);
  --card: oklch(1 0 0); --card-foreground: oklch(0.145 0.014 252.4);
  --popover: oklch(1 0 0); --popover-foreground: oklch(0.145 0.014 252.4);
  --primary: oklch(0.51 0.21 264.1); --primary-foreground: oklch(0.985 0.003 247.8);
  --secondary: oklch(0.955 0.008 252.4); --secondary-foreground: oklch(0.21 0.02 256.8);
  --muted: oklch(0.96 0.006 252.4); --muted-foreground: oklch(0.52 0.02 256.8);
  --accent: oklch(0.95 0.015 264.1); --accent-foreground: oklch(0.21 0.02 256.8);
  --destructive: oklch(0.58 0.22 27.3); --destructive-foreground: oklch(0.985 0 0);
  --border: oklch(0.91 0.008 252.4); --input: oklch(0.91 0.008 252.4); --ring: oklch(0.59 0.19 264.1);
}

.dark {
  --background: oklch(0.145 0.014 252.4); --foreground: oklch(0.98 0.004 247.8);
  --card: oklch(0.19 0.016 254.1); --card-foreground: oklch(0.98 0.004 247.8);
  --popover: oklch(0.19 0.016 254.1); --popover-foreground: oklch(0.98 0.004 247.8);
  --primary: oklch(0.66 0.18 264.1); --primary-foreground: oklch(0.145 0.014 252.4);
  --secondary: oklch(0.26 0.018 255.2); --secondary-foreground: oklch(0.98 0.004 247.8);
  --muted: oklch(0.25 0.016 255.2); --muted-foreground: oklch(0.71 0.018 256.8);
  --accent: oklch(0.28 0.025 264.1); --accent-foreground: oklch(0.98 0.004 247.8);
  --destructive: oklch(0.64 0.21 25.4); --destructive-foreground: oklch(0.145 0.014 252.4);
  --border: oklch(1 0 0 / 12%); --input: oklch(1 0 0 / 16%); --ring: oklch(0.66 0.18 264.1);
}

@theme inline {
  --color-background: var(--background); --color-foreground: var(--foreground);
  --color-card: var(--card); --color-card-foreground: var(--card-foreground);
  --color-popover: var(--popover); --color-popover-foreground: var(--popover-foreground);
  --color-primary: var(--primary); --color-primary-foreground: var(--primary-foreground);
  --color-secondary: var(--secondary); --color-secondary-foreground: var(--secondary-foreground);
  --color-muted: var(--muted); --color-muted-foreground: var(--muted-foreground);
  --color-accent: var(--accent); --color-accent-foreground: var(--accent-foreground);
  --color-destructive: var(--destructive); --color-destructive-foreground: var(--destructive-foreground);
  --color-border: var(--border); --color-input: var(--input); --color-ring: var(--ring);
  --radius-sm: calc(var(--radius) - 4px); --radius-md: calc(var(--radius) - 2px);
  --radius-lg: var(--radius); --radius-xl: calc(var(--radius) + 4px);
}
```

### 2. CVA Compound Variants + Radix `Slot` + React 19 `ref` Prop
```tsx
// components/ui/button.tsx
import * as React from 'react';
import { Slot } from '@radix-ui/react-slot';
import { cva, type VariantProps } from 'class-variance-authority';
import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export const buttonVariants = cva(
  [
    'inline-flex shrink-0 items-center justify-center gap-2 whitespace-nowrap rounded-md text-sm font-medium',
    'transition-colors outline-none select-none',
    'focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/40',
    'aria-invalid:border-destructive aria-invalid:ring-destructive/25',
    'disabled:pointer-events-none disabled:opacity-50',
    '[&_svg]:pointer-events-none [&_svg:not([class*="size-"])]:size-4 [&_svg]:shrink-0',
  ],
  {
    variants: {
      variant: {
        default: 'bg-primary text-primary-foreground shadow-xs hover:bg-primary/90',
        destructive: 'bg-destructive text-destructive-foreground shadow-xs hover:bg-destructive/90',
        outline: 'border border-input bg-background shadow-xs hover:bg-accent hover:text-accent-foreground',
        secondary: 'bg-secondary text-secondary-foreground hover:bg-secondary/80',
        ghost: 'hover:bg-accent hover:text-accent-foreground',
      },
      size: {
        sm: 'h-8 px-3 text-xs has-[>svg]:px-2.5',
        md: 'h-9 px-4 py-2 has-[>svg]:px-3',
        lg: 'h-10 px-6 has-[>svg]:px-4',
        icon: 'size-9',
      },
    },
    compoundVariants: [
      {
        variant: 'outline',
        size: 'sm',
        className: 'border-border/80 shadow-none',
      },
    ],
    defaultVariants: { variant: 'default', size: 'md' },
  },
);

export interface ButtonProps extends React.ComponentProps<'button'>, VariantProps<typeof buttonVariants> {
  asChild?: boolean;
}

export function Button({ className, variant, size, asChild = false, type = 'button', ...props }: ButtonProps) {
  const Comp = asChild ? Slot : 'button';
  return (
    <Comp data-slot="button" type={asChild ? undefined : type}
      className={cn(buttonVariants({ variant, size }), className)} {...props} />
  );
}
```

### 3. Hydration-Safe SSR Theme Root
```tsx
// app/layout.tsx
import { ThemeProvider } from 'next-themes';
import './globals.css';

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className="min-h-dvh bg-background font-sans text-foreground antialiased">
        <ThemeProvider
          attribute="class"
          defaultTheme="system"
          enableSystem
          disableTransitionOnChange
        >
          {children}
        </ThemeProvider>
      </body>
    </html>
  );
}
```

## Anti-Patterns & Failure Modes
| Anti-Pattern | Failure Mode | Production Fix |
| :--- | :--- | :--- |
| Wrapping v4 variables in `hsl(var(--primary))` | Invalid CSS color output when tokens store `oklch(...)` values; alpha utilities (`bg-primary/50`) silently fail. | Store full `oklch(...)` in `--primary` and expose via `@theme inline { --color-primary: var(--primary); }`. |
| Using `@theme` instead of `@theme inline` for indirect vars | `var(--color-primary)` resolves at `:root` definition time rather than tracking `.dark` overrides on descendants. | Use `@theme inline` whenever `--color-*` points to dynamic runtime CSS custom properties. |
| Reading `resolvedTheme` during initial render without mount guard | SSR renders undefined/default icon while client renders dark icon, throwing React hydration mismatch errors. | Style theme toggles purely with CSS (`dark:hidden` / `hidden dark:block`) or gate state behind a post-mount check. |
| Passing multiple children into `<Button asChild>` | Radix `Slot` calls `React.Children.only` and crashes at runtime if icons sit outside the single child element. | Place icons inside the single slotted child (`<Button asChild><Link href="/"><Icon />Home</Link></Button>`). |

## Verification Checklist
- [ ] Zero hardcoded hex/RGB literals exist in `components/ui/**`; every surface pairs `bg-<token>` with `text-<token>-foreground`.
- [ ] Light and dark OKLCH pairings pass WCAG 2.2 AA contrast (`>= 4.5:1` body text, `>= 3:1` borders/focus rings).
- [ ] Reloading in dark mode produces zero white flash (FOUC) and zero React hydration warnings in the console.
- [ ] `type="button"` defaults cleanly on `<Button>` without leaking `type="button"` onto `<a>` elements when `asChild` is true.
