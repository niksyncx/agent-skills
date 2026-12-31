---
tags: [investigate]
max_turns: 16
timeout_seconds: 600
allowed_tools: [Skill, Agent]
---

Short update for my manager on the closed store with the renewal email (yearly plan, 14 October). She already knows from me that the partner API only covers the new pricing system and our plans were made the old way, so the null we got means nothing.

New since then: Jon ran the same lookup on a paying store and got {"billingPeriod":"EVERY_30_DAYS","legacySubscriptionId":"gid://shopify/AppSubscription/700000444"}. Closed store is still null. We are waiting for Shopify.
