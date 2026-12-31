# Function Contracts and Error Handling

Use these rules both to shape new functions and error contracts and as a red-flag checklist when reviewing or refactoring existing code. Every rule violation in existing code is a concrete refactoring target.

## Function Decomposition and Interfaces

1. **Separate intent from implementation:** Extract a block into a function named after *what* it achieves whenever a reader must deduce its purpose from low-level mechanics. Judge extraction by intent-versus-implementation clarity rather than line count.
2. **Optimize for cognitive load over arbitrary length limits:** Keep a longer function intact when it reads as a clear sequence of independent steps. Extract a sub-function only when the cut reduces how much context a reader must hold in mind at once.
3. **Give extracted functions descriptive names and narrower scope:** Ensure every extracted function carries a clear, intent-revealing name and performs strictly less work than its caller. If you cannot name the extracted piece concisely for what it accomplishes, keep it inline or redraw the boundary.
4. **Merge or re-slice conjoined functions:** When understanding function A forces reading function B side by side, merge them into one **Module** or re-slice along a cleaner **Interface** so each function is intelligible from its **Interface** alone.
5. **Isolate decisions in a pure functional core with I/O at the outer shell:**
   - Write business decisions, calculations, and state transitions as pure functions that accept values and return values.
   - Push side effects—file system, database, network, clock, and environment access—out to a thin imperative shell with minimal branching.

## Signatures, Parameters, and Return Contracts

6. **Return results instead of mutating inputs or using output parameters:** Deliver outputs through the function's return value rather than mutating passed-in arguments, triggering hidden side effects, or writing into `out` / `ref` parameters.
7. **Apply pragmatic Command-Query Separation (CQS):**
   - Separate commands (mutate state, return no value) from queries (return data, leave state unchanged) by default so asking a question never alters the answer.
   - Allow atomic command-plus-query operations only for established idioms where callers explicitly expect both together, such as `pop()` on a stack or `dequeue()` on a queue.
8. **Express behavioral modes with enums or dedicated types instead of boolean flags:** Replace `bool` parameters that switch internal behavior with a descriptive enum, tagged union, dedicated option type, or two separate functions so call sites read unambiguously and extend cleanly.
9. **Accept the most abstract parameter type that satisfies the function:** Declare each parameter using the narrowest capability or least-derived abstraction the implementation actually needs (such as a read-only iterable or minimal structural protocol rather than a concrete array list), maximizing caller **Leverage**.
10. **Keep parameter lists to three or fewer and bundle cohesive clumps:**
    - Design functions and methods—including private helpers—with zero to three straightforward parameters.
    - When four or more parameters appear—or several same-typed parameters travel together and risk silent argument-order swaps—split into distinct functions or group cohesive values into a named parameter object or domain value type.
    - Judge injection-constructor collaborator count by the constructor over-injection rule instead of ordinary function arity.
11. **Order recurring parameters consistently across functions:** Keep shared parameter roles (such as target receiver, execution context, source before destination, or key before value) in the same relative position across all functions in a **Module** or package.
12. **Return empty collections or explicit absence types instead of `null` or magic values:**
    - Return an empty collection, slice, or array when a multi-item query yields zero results.
    - Return an explicit option, result, or dedicated variant type when a single item may legitimately be absent—eliminating `null` returns and magic sentinels (such as `-1`).
13. **Validate arguments early at public Interfaces:** Check preconditions and validate arguments immediately on entering a public function so bad inputs fail fast with clear diagnostics—preserving failure atomicity before any state mutates.
14. **Absorb caller boilerplate into the function:** Pull recurring setup, data conversion, or post-call cleanup that callers repeatedly write around a function inside the **Module** so the common case stays simple and unsurprising.

## Error Handling Hierarchy and Interface Contracts

15. **Minimize error-handling sites through the four-tier hierarchy (in strict order of preference):**
    1. *Define errors out of existence:* Shape operation semantics so edge cases become valid, normal outcomes whenever domain meaning allows (for example, deleting a non-existent entry succeeds idempotently; clamping out-of-range slice bounds).
    2. *Mask and handle inside the module:* Recover, retry, or fall back internally within the **Module** so callers never see transient or low-level failures.
    3. *Aggregate at a central handler:* Collapse related error types or defer failure checks so one dedicated handler deals with an entire failure category in a single, frequently exercised location.
    4. *Terminate cleanly on unrecoverable faults:* Crash, panic, or raise an unrecoverable top-level fault only when invariants are broken or critical resources (such as memory) are exhausted with no safe recovery path.
16. **Handle or propagate every error explicitly—never swallow silently:** Process, translate, or propagate every detected failure deliberately. Omit an error report only when tier 1 or tier 2 explicitly defines and handles the condition as valid or recovered behavior—never via an empty catch block or discarded error return.
17. **Design surfaced errors around caller recovery and declare them in the Interface:**
    - Identify the concrete recovery action a caller will take before surfacing an error; if callers have no realistic response, handle or aggregate it differently.
    - Match the mechanism to caller usage: use explicit return/result types when direct callers routinely branch on the outcome, and propagate exceptions or panics when callers rarely recover locally.
    - Attach actionable diagnostic context and document every surfaced error condition as part of the **Module**'s **Interface**.
