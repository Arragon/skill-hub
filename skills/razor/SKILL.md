---
name: razor
description: "Review an existing plan or implementation for unnecessary complexity. Trace decisions to confirmed requirements and converge on the simplest sufficient solution."
metadata:
  version: "1.3.0"
---

# Converge on a sufficient solution

Review the requested scope. Work from the original need, the latest confirmed decisions and the minimum observable success condition. Preserve explicit requirements even if a simpler product would be easier to build.

1. **Trace the premise.** Separate user decisions, independently observed facts and inferred needs. An AI suggestion quoted in a plan is still a suggestion until adopted or independently justified. If an unsupported premise drives a chain of new requirements, challenge it first.
2. **Test necessity.** For each costly feature, abstraction, process or dependency, identify what would actually fail without it. Check current callers, indirect uses, contracts, compatibility, stored data and recovery paths before recommending removal. No known caller is weak evidence when coverage is incomplete.
3. **Compare total cost.** Weigh keeping, simplifying, removing and restoring the mechanism. Count future maintenance and actual migration cost. Ignore sunk effort. Preserve safeguards for correctness, security, accessibility, data integrity, rollback and measured constraints. A confirmed later requirement may justify a cheap seam today.
4. **Decide.** Keep what is already sufficient. When evidence is missing, favor a reversible check or deferral. Ask only if the missing fact would change the decision and cannot be obtained from available evidence.

For engineering decisions read [engineering checks](references/engineering.md). For product scope read [product checks](references/product.md). Use both only when the decision crosses those boundaries.

## Report the changes that matter

Use these labels for formal reviews. For a focused question use plain language.

| Action | Required justification |
| --- | --- |
| KEEP | Name the requirement or protection that would fail. |
| SIMPLIFY | Identify the smaller mechanism and what it preserves. |
| VALIDATE | Specify the missing evidence and the cheapest discriminating check. |
| DEFER | Give the trigger for revisiting it and the cost of waiting. |
| REMOVE | Show why it adds no required value and how callers or data remain safe. |

Finish with the smallest sufficient plan and a way to check it still meets the goal. A review does not authorize deletion. If implementation is also requested, respect the authorized scope and verify preserved behavior. Stop when further cuts would reduce reliability or add uncertainty.
