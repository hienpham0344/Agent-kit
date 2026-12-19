---
name: vitest-react-testing-library
description: "Use to test React component behavior with Vitest and React Testing Library. Drive interactions with userEvent.setup(), query by accessible role and mock success and error responses at the network boundary with MSW v2 HttpResponse."
---

# Behavioral Component Testing with Vitest, RTL & MSW v2

## Overview
Production frontend testing standard combining **Vitest**, **React Testing Library (RTL)**, **`@testing-library/user-event` v14**, and **Mock Service Worker (MSW) v2**. Enforces black-box testing against user-observable DOM semantics and real `fetch` transport interception rather than brittle internal hook mocks, snapshot dumps, or `data-testid` selectors.

## Architecture & Core Rules
- **Query Priority (Accessibility-First)**:
  1. `getByRole('button', { name: /save changes/i })` — verifies both render output and accessible ARIA semantics simultaneously.
  2. `getByLabelText(...)` — for form controls (`input`, `textarea`, `select`).
  3. `getByPlaceholderText` / `getByText` — for non-interactive copy and alerts.
  4. `getByTestId` — absolute last resort for canvas/SVG internals lacking semantic roles.
- **Realistic Interactions (`userEvent.setup()`)**: Instantiate `const user = userEvent.setup()` **before** `render(<Component />)` and `await user.click(...)` / `await user.type(...)`. Never use `fireEvent.change` or `fireEvent.click` for standard pointer/keyboard workflows because `fireEvent` skips focus, hover, `keydown`/`keyup`, and disabled-element checks.
- **Mock the Network Boundary (MSW v2), Not `fetch` or `useQuery`**: Intercept HTTP calls at the Node `undici`/`fetch` layer via `msw/node` (`setupServer`, `http`, `HttpResponse`). Configure `onUnhandledRequest: 'error'` so unexpected network calls fail loudly in CI.
- **Async Synchronization**: Use `await screen.findByRole(...)` for elements appearing asynchronously, `queryByRole(...)` *only* when asserting non-existence (`expect(screen.queryByRole(...)).not.toBeInTheDocument()`), and fresh `QueryClient({ defaultOptions: { queries: { retry: false } } })` per test.

## Production Implementation Blueprints

### 1. Vitest + MSW v2 Strict Lifecycle Setup
```ts
// test/msw-server.ts
import { http, HttpResponse } from 'msw';
import { setupServer } from 'msw/node';

export const defaultHandlers = [
  http.get('/api/profile', () =>
    HttpResponse.json({ id: 'usr_1', email: 'ada@example.com', plan: 'pro' }),
  ),
];

export const server = setupServer(...defaultHandlers);
```

```ts
// test/setup-tests.ts
import '@testing-library/jest-dom/vitest';
import { cleanup } from '@testing-library/react';
import { afterAll, afterEach, beforeAll } from 'vitest';
import { server } from './msw-server';

beforeAll(() => server.listen({ onUnhandledRequest: 'error' }));
afterEach(() => {
  cleanup();
  server.resetHandlers();
});
afterAll(() => server.close());
```

### 2. Fresh Per-Test Provider Render Helper
```tsx
// test/render-with-providers.tsx
import * as React from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, type RenderOptions } from '@testing-library/react';
import userEvent from '@testing-library/user-event';

export function setupTest(ui: React.ReactElement, options?: RenderOptions) {
  const user = userEvent.setup();
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false, gcTime: 0 },
      mutations: { retry: false },
    },
  });

  const Wrapper = ({ children }: { children: React.ReactNode }) => (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );

  return {
    user,
    queryClient,
    ...render(ui, { wrapper: Wrapper, ...options }),
  };
}
```

### 3. Behavioral Happy-Path & Error-Override Integration Test
```tsx
// components/billing/invite-member-form.test.tsx
import { screen } from '@testing-library/react';
import { http, HttpResponse } from 'msw';
import { describe, expect, it } from 'vitest';
import { server } from '@/test/msw-server';
import { setupTest } from '@/test/render-with-providers';
import { InviteMemberForm } from './invite-member-form';

describe('InviteMemberForm', () => {
  it('validates input, submits payload, and announces confirmation', async () => {
    let capturedPayload: unknown = null;
    server.use(
      http.post('/api/members/invite', async ({ request }) => {
        capturedPayload = await request.json();
        return HttpResponse.json({ inviteId: 'inv_42' }, { status: 201 });
      }),
    );

    const { user } = setupTest(<InviteMemberForm />);

    await user.type(screen.getByLabelText(/teammate email/i), 'grace@example.com');
    await user.click(screen.getByRole('button', { name: /send invite/i }));

    expect(await screen.findByRole('status')).toHaveTextContent(/invitation sent to grace@example\.com/i);
    expect(capturedPayload).toEqual({ email: 'grace@example.com' });
  });

  it('surfaces accessible alert when API rejects duplicate member (409)', async () => {
    server.use(
      http.post('/api/members/invite', () =>
        HttpResponse.json({ message: 'Member already belongs to workspace.' }, { status: 409 }),
      ),
    );

    const { user } = setupTest(<InviteMemberForm />);

    await user.type(screen.getByLabelText(/teammate email/i), 'ada@example.com');
    await user.click(screen.getByRole('button', { name: /send invite/i }));

    const alert = await screen.findByRole('alert');
    expect(alert).toHaveTextContent(/member already belongs to workspace/i);
    expect(screen.getByLabelText(/teammate email/i)).toHaveAttribute('aria-invalid', 'true');
  });
});
```

## Anti-Patterns & Failure Modes
| Anti-Pattern | Failure Mode | Production Fix |
| :--- | :--- | :--- |
| Sharing one `QueryClient` across tests or leaving `retry: 3` enabled | Cached responses leak between tests and `500` error tests time out waiting on exponential backoff retries. | Create a fresh `QueryClient({ queries: { retry: false } })` inside `setupTest` for every test case. |
| Using `expect(await screen.findByText(...)).not.toBeInTheDocument()` | `findBy*` throws immediately after waiting `1000ms` if the element never mounts, crashing before `.not` runs. | Assert immediate absence with `queryBy*`, or await disappearance via `waitForElementToBeRemoved`. |
| Placing multiple side-effect assertions or `user.click()` calls inside `waitFor()` | `waitFor` executes its callback repeatedly on a polling interval, clicking the button multiple times! | Perform actions *outside* `waitFor`, and prefer `await screen.findByRole(...)` for single-element waits. |
| Mocking `vi.mock('@tanstack/react-query')` | Skips serialization, loading transitions, key invalidation, and `AbortSignal` wiring — tests pass while production breaks. | Keep real hooks/components mounted and mock HTTP endpoints via MSW v2 `server.use(...)`. |

## Verification Checklist
- [ ] `server.listen({ onUnhandledRequest: 'error' })` and `afterEach(() => server.resetHandlers())` guard the entire suite.
- [ ] Every user interaction uses `const user = userEvent.setup()` with `await user.*(...)`.
- [ ] Form assertions query controls via `getByRole` / `getByLabelText` and verify `role="alert"` + `aria-invalid` on errors.
- [ ] Zero arbitrary `setTimeout` / `sleep(500)` delays exist in test files (`findBy*` / `waitFor` synchronize deterministically).
