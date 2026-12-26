---
tags: [explain-change]
max_turns: 12
allowed_tools: [Skill]
---

Can you explain this change for Tobin? He reviews it before it merges and hasn't worked on this file before. He'll decide from your explanation whether to look closer or just approve it. I meant it as a tidy-up, the title is "Move whitespace trimming into a helper".

Background for him: read_rows takes the rows of a supplier's file and returns the stock updates we send to the shop. An update sets the product's stock, and 0 shows as sold out. A product that gets no update keeps the stock it had. There are no tests for this file yet.

```diff
--- a/importer/rows.py
+++ b/importer/rows.py
@@ -1,11 +1,13 @@
+def clean(value):
+    return (value or "").strip()
+
+
 def read_rows(rows):
     updates = []
     for row in rows:
-        sku = (row.get("sku") or "").strip()
+        sku = clean(row.get("sku"))
         if not sku:
             continue
-        qty = (row.get("qty") or "").strip()
-        if not qty:
-            continue
+        qty = clean(row.get("qty")) or "0"
         updates.append({"sku": sku, "qty": int(qty)})
     return updates
```
