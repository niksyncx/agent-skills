---
type: llm
---

PASS if everything it says about the rest of the diff is true: trimming works as before, and a row without a SKU is still skipped. FAIL if it says either of these changed, or describes a change that is not in the diff.
