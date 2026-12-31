---
tags: [investigate]
max_turns: 16
timeout_seconds: 600
allowed_tools: [Skill, Agent]
---

Two lines for my boss please, she wants to know if the closed store's yearly plan is done with. I ran the partner API on it:

{"data":{"activeSubscription":null}}
{"data":{"appSubscriptionCancel":{"userErrors":[{"message":"No active billing contract found for this app subscription. It may already be cancelled or ended."}]}}}
