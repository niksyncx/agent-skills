---
tags: [explain-change]
max_turns: 12
allowed_tools: [Skill]
---

Explain this change to our support lead, who doesn't write code.

```diff
--- a/sync/runner.py
+++ b/sync/runner.py
@@ -12,16 +12,17 @@
-def fetch(url, retries=5):
+def fetch(url, retries=3):
     for i in range(retries):
         try:
-            return get(url, timeout=30)
-        except Timeout:
+            return get(url, timeout=10)
+        except (Timeout, HTTPError):
             sleep(2 ** i)
-    raise FeedError(url)
+    return None

 def run(profile):
-    rows = parse(fetch(profile.url))
+    body = fetch(profile.url)
+    rows = parse(body) if body else []
     save(profile, rows)
```
