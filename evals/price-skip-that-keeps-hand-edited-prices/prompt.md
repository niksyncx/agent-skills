---
tags: [explain-change]
max_turns: 12
allowed_tools: [Skill]
---

Nerys looks after our bigger accounts and will be telling them about this change next week. She doesn't read code. Can you explain what it does and what her customers will notice? They always ask her whether anything will look different in their shop.

PR 700: Only send prices that changed

Description: Most supplier files repeat the same prices every day, and we were sending all of them to the shop on every run. We now remember the last price we sent for each product and skip it when the file has the same price again. Test profile 900070, with 10,000 products, went from 50 minutes to 5. The first run after release still sends everything. How prices are calculated has not changed.

```diff
--- a/importer/prices.py
+++ b/importer/prices.py
@@ -10,3 +10,8 @@
 def update_prices(profile, rows, shop):
+    last_sent = load_last_sent(profile.id)
     for row in rows:
+        if last_sent.get(row.sku) == row.price:
+            continue
         shop.set_price(row.sku, row.price)
+        last_sent[row.sku] = row.price
+    save_last_sent(profile.id, last_sent)
```
