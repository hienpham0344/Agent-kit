---
name: stripe-webhooks-idempotent-billing
description: "Use for idempotent Stripe Checkout and Billing Portal integrations. Verify raw-body webhook HMACs with constructEvent, deduplicate events in Postgres and keep subscription state consistent across retries and out-of-order delivery."
---

# Stripe Webhooks & Idempotent SaaS Billing
## When to Use
- Integrating Stripe Checkout, Customer Billing Portal, or metered/tiered SaaS subscriptions.
- Hardening webhook endpoints against spoofed signatures, duplicate retries, and out-of-order event delivery.
- Designing deterministic entitlement state machines (`trialing`, `active`, `past_due`, `canceled`).
- Preventing double-charges on outbound Stripe API mutations using deterministic idempotency keys.
## Architecture & Core Patterns
1. **Raw Body HMAC Verification First**: `stripe.webhooks.constructEvent(rawBody, signature, webhookSecret)` MUST inspect the exact unparsed UTF-8 byte stream (`await request.text()` or `express.raw()`). Any upstream JSON body-parser middleware breaks HMAC verification.
2. **Idempotent Event Deduplication + Canonical Sync**: Stripe delivers webhooks *at-least-once* and *not guaranteed in order* (`customer.subscription.updated` can arrive before `created`). Deduplicate `event.id` in Postgres inside the same transaction as domain updates, AND fetch canonical subscription state (`stripe.subscriptions.retrieve(subId)`) rather than trusting stale event deltas blindly.
3. **Server-Authoritative Pricing & Metadata**: Map plan slugs (`"pro_monthly"`) to Stripe `price_...` IDs purely server-side—never accept client-supplied prices or amounts. Bind `metadata.tenantId` on both the Checkout Session and `subscription_data.metadata`.
4. **Outbound Idempotency Keys**: Pass deterministic `idempotencyKey` (`checkout:${tenantId}:${planSlug}:${windowBucket}`) on Stripe write calls so network retries never create duplicate customers or charges.
## Implementation Blueprints
### 1. Postgres Deduplication & Subscription State Schema
```sql
CREATE TABLE stripe_webhook_events (
    event_id     TEXT PRIMARY KEY,
    event_type   TEXT NOT NULL,
    processed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE tenant_subscriptions (
    tenant_id              UUID PRIMARY KEY,
    stripe_customer_id     TEXT UNIQUE NOT NULL,
    stripe_subscription_id TEXT UNIQUE,
    status                 TEXT NOT NULL CHECK (
        status IN ('incomplete', 'incomplete_expired', 'trialing', 'active', 'past_due', 'canceled', 'unpaid', 'paused')
    ),
    price_id               TEXT,
    current_period_end     TIMESTAMPTZ,
    cancel_at_period_end   BOOLEAN NOT NULL DEFAULT FALSE,
    updated_at             TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```
### 2. Checkout Session, Billing Portal & Idempotent Webhook Handler (TypeScript)
```typescript
import Stripe from "stripe";
import type { Pool } from "pg";
const stripe = new Stripe(process.env.STRIPE_SECRET_KEY!, {
  apiVersion: "2025-02-24.acacia",
  maxNetworkRetries: 2,
});
const PRICE_CATALOG: Record<"pro_monthly" | "pro_annual", string> = {
  pro_monthly: process.env.STRIPE_PRICE_PRO_MONTHLY!,
  pro_annual: process.env.STRIPE_PRICE_PRO_ANNUAL!,
};
export async function createCheckoutUrl(params: {
  tenantId: string;
  customerId: string;
  plan: "pro_monthly" | "pro_annual";
  attemptId: string;
  appBaseUrl: string;
}): Promise<string> {
  const session = await stripe.checkout.sessions.create(
    {
      mode: "subscription",
      customer: params.customerId,
      client_reference_id: params.tenantId,
      line_items: [{ price: PRICE_CATALOG[params.plan], quantity: 1 }],
      subscription_data: { metadata: { tenantId: params.tenantId } },
      metadata: { tenantId: params.tenantId },
      allow_promotion_codes: true,
      success_url: `${params.appBaseUrl}/billing/success?session_id={CHECKOUT_SESSION_ID}`,
      cancel_url: `${params.appBaseUrl}/billing`,
    },
    { idempotencyKey: `checkout:${params.tenantId}:${params.plan}:${params.attemptId}` }
  );
  if (!session.url) throw new Error("Stripe Checkout session missing redirect URL");
  return session.url;
}
export async function createBillingPortalUrl(customerId: string, returnUrl: string): Promise<string> {
  const portal = await stripe.billingPortal.sessions.create({
    customer: customerId,
    return_url: returnUrl,
  });
  return portal.url;
}
export function hasActiveEntitlement(row: {
  status: string;
  current_period_end: Date | null;
}): boolean {
  if (row.status === "active" || row.status === "trialing") return true;
  // Optional dunning grace period while Smart Retries run on `past_due`
  if (row.status === "past_due" && row.current_period_end && row.current_period_end > new Date()) {
    return true;
  }
  return false;
}
export async function handleStripeWebhook(req: Request, pool: Pool): Promise<Response> {
  const signature = req.headers.get("stripe-signature");
  if (!signature) return new Response("Missing stripe-signature", { status: 400 });
  // CRITICAL: Read raw text stream before any JSON deserialization
  const rawBody = await req.text();
  let event: Stripe.Event;
  try {
    event = stripe.webhooks.constructEvent(rawBody, signature, process.env.STRIPE_WEBHOOK_SECRET!);
  } catch (err) {
    return new Response(`Invalid webhook signature: ${(err as Error).message}`, { status: 400 });
  }
  const client = await pool.connect();
  try {
    await client.query("BEGIN");
    const dedup = await client.query(
      `INSERT INTO stripe_webhook_events (event_id, event_type)
       VALUES ($1, $2) ON CONFLICT (event_id) DO NOTHING RETURNING event_id`,
      [event.id, event.type]
    );
    if (dedup.rowCount === 0) {
      await client.query("COMMIT");
      return Response.json({ received: true, duplicate: true });
    }
    if (
      event.type === "checkout.session.completed" ||
      event.type === "customer.subscription.created" ||
      event.type === "customer.subscription.updated" ||
      event.type === "customer.subscription.deleted"
    ) {
      const subId =
        event.type === "checkout.session.completed"
          ? String((event.data.object as Stripe.Checkout.Session).subscription ?? "")
          : (event.data.object as Stripe.Subscription).id;
      if (subId) {
        // Fetch canonical latest subscription from Stripe to defeat out-of-order arrivals
        const sub = await stripe.subscriptions.retrieve(subId);
        const tenantId = sub.metadata.tenantId;
        if (tenantId) {
          await client.query(
            `INSERT INTO tenant_subscriptions
               (tenant_id, stripe_customer_id, stripe_subscription_id, status, price_id, current_period_end, cancel_at_period_end, updated_at)
             VALUES ($1, $2, $3, $4, $5, to_timestamp($6), $7, NOW())
             ON CONFLICT (tenant_id) DO UPDATE SET
               stripe_subscription_id = EXCLUDED.stripe_subscription_id,
               status = EXCLUDED.status,
               price_id = EXCLUDED.price_id,
               current_period_end = EXCLUDED.current_period_end,
               cancel_at_period_end = EXCLUDED.cancel_at_period_end,
               updated_at = NOW()`,
            [
              tenantId,
              String(sub.customer),
              sub.id,
              sub.status,
              sub.items.data[0]?.price.id ?? null,
              sub.current_period_end,
              sub.cancel_at_period_end,
            ]
          );
        }
      }
    }
    await client.query("COMMIT");
    return Response.json({ received: true });
  } catch (err) {
    await client.query("ROLLBACK");
    return new Response("Webhook processing failed", { status: 500 });
  } finally {
    client.release();
  }
}
```
## Anti-Patterns to Avoid
- **Calling `await req.json()` then `JSON.stringify(body)` for `constructEvent`**: Key order and whitespace differ from the signed payload, failing HMAC checks 100% of the time.
- **Granting access purely on `?session_id=` browser redirect**: Users can close their tab before redirect or tamper with query params. Provision access from verified webhooks (or server-verified `checkout.sessions.retrieve` backed by the same idempotent sync function).
- **Revoking access immediately when `cancel_at_period_end = true`**: Paid users cancelling mid-cycle retain `status = "active"` until `current_period_end` expires and `customer.subscription.deleted` fires.
- **Creating a new Stripe Customer on every checkout click**: Always look up or upsert `stripe_customer_id` per tenant first to avoid orphaned duplicate customer records.
## Verification Commands
```bash
stripe listen --forward-to localhost:3000/api/webhooks/stripe
stripe trigger checkout.session.completed
stripe trigger customer.subscription.updated
stripe events resend evt_test_idempotency_check
```
