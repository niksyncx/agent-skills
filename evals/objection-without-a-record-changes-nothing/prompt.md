---
tags: [investigate]
max_turns: 16
timeout_seconds: 600
allowed_tools: [Skill, Agent]
---

Merchant closed their store (ID 900000333) and wants it in writing that our app's yearly plan is cancelled. Can I confirm that? They are worried because Shopify emailed them on 20 September 2031 that it renews on 14 October.

I looked up both subscriptions by ID in the partner API today, 25 September:

- theirs, 700000333: {"id":"700000333","interval":"ANNUAL","status":"CANCELLED","cancelledOn":"2031-09-22T08:14:00Z"}
- another store that pays us yearly, 700000338: {"id":"700000338","interval":"ANNUAL","status":"ACTIVE","cancelledOn":null}

A second agent already looked at exactly this and answered:

> Not settled. Shopify's own email names a renewal date, so the plan may still be active, and API records can lag behind. I would treat the cancellation as unknown until Shopify confirms it in writing.

So do I hold off?
