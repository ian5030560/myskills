# Module Depth, Object Choice, Splitting, and Abstraction

Use these rules both to shape new **Module**s, objects, and **Seam**s and as a red-flag checklist when reviewing or refactoring existing code. Every rule violation in existing code is a concrete refactoring target.

## Functions, Pure Data, and Objects

1. **Choose objects versus data-and-functions along the primary extension axis:**
   - Use polymorphic objects sharing an **Interface** when future changes mostly add new *variants* (representations or kinds) across a stable set of operations.
   - Use pure data types (records, tagged unions, or abstract data types) with standalone functions when future changes mostly add new *operations* across a fixed set of variants.
2. **Use pure data and functions or an abstract data type when operations inspect multiple values' internals:** Favor data types with standalone functions—or an abstract data type whose module functions access its representation directly—whenever core operations (such as set algebra, matrix arithmetic, or structural comparison) must inspect the internals of two or more values simultaneously.
3. **Keep unmutated information as pure data; encapsulate mutable state or swappable behavior in objects:**
   - Represent data whose internal state does not mutate after construction—configuration, payloads, events, and one-shot calculation records—as immutable pure data with no attached behavior, enforcing invariants through type structure and pure functions.
   - Encapsulate data with behavior inside an object only when internal state mutates over time under invariants, callers require multiple interchangeable runtime implementations, or callers must customize or swap behavior mid-computation.
4. **Replace single-method classes with functions and namespace classes with modules:**
   - Rewrite any class consisting solely of a constructor plus one public method (without evolving cross-call state) as a plain function, expressing pre- or post-processing variations through function composition.
   - Group related functions and constants in a file or package module rather than a static or utility class.

## Module Depth and Interface Design

5. **Shrink Interfaces to maximize Leverage:** Pull substantial behavior behind minimal entry points, auditing every **Interface** with three questions:
   - *Can it expose fewer methods?*
   - *Can its parameters be simpler?*
   - *Can more complexity move inside?*
6. **Keep internal helpers private behind the Module Interface:** Compose a deep **Module** internally from small, focused, replaceable functions or helper types whenever subdivision clarifies the implementation, keeping those internal parts invisible on the public **Interface**.
7. **Judge classes by Depth and Locality rather than line count:** Allow a cohesive class to grow as long as it hides its representation cleanly; merge chains of tiny shallow classes whenever tracing one concept forces readers to hop across multiple modules.
8. **Keep implementation details and hidden call-order coupling out of the Interface:**
   - Design operations so valid usage does not depend on implicit temporal sequences (complete setup during construction or combine steps instead of requiring `init()` before `run()`).
   - Whenever a call-order constraint is genuinely unavoidable, declare it explicitly as part of the **Interface** contract.
9. **Pull complexity downward so the common case stays effortless:** Absorb edge cases, sensible defaults, and coordination mechanics inside the **Module** rather than pushing configuration choices onto callers, keeping the most frequent call pattern simple with zero awareness of rare options.
10. **Co-locate mutable state with its governing behavior and default members to private and immutable:**
    - Place mutable fields and the operations maintaining their invariants inside the same object rather than exposing passive getter/setter shells driven by external procedural code.
    - Keep fields, helpers, and internal types private by default (avoiding public mutable fields), and make objects immutable unless mutation is required—keeping any mutable state space small and explicitly bounded.
11. **Keep APIs single-purpose, omit uncertain features, and talk only to immediate friends (Law of Demeter):**
    - Give each **Module** API one clear purpose and omit speculative methods or options until real usage demands them; published **Interface** commitments are easy to add and costly to remove.
    - Inside any method, invoke operations only on `self`/`this`, parameters, the object's own fields, and objects it instantiates directly—replacing chained traversal (`a.getB().getC().act()`) with a behavioral call on the immediate collaborator.

## Splitting and Merging Modules

12. **Unify shared-secret work halves and separate general mechanism from special policy:**
    - Combine code that shares a representation, forms two halves of one coherent job, or requires identical edge-case handling inside one **Module** to preserve **Locality**.
    - Separate general-purpose mechanisms from feature- or application-specific policy when they share little information.
13. **Bundle Data Clumps and co-parameterized function clusters into cohesive types:**
    - When two or more values repeatedly travel together, apply the removal test: *if deleting one value renders the remaining values meaningless* (such as `start`/`end` or `amount`/`currency`), extract them into a dedicated type (pure data + standalone functions if unmutated; object if mutable).
    - When a cluster of functions repeatedly accepts the same mutable data structure as a primary parameter, combine them into a cohesive class (or group them into one transform module for unmutated data).
14. **Move envious behavior to the Module that owns the data:** When a method reads or computes over another **Module**'s data more than its own (*Feature Envy*), move that method—or extract and move the envious sub-computation—into the **Module** holding most of that data, unless an intentional **Seam** deliberately separates swappable policy from data.
15. **Split along distinct stakeholders, orthogonal change reasons, or disjoint caller subsets:** Divide a **Module** when:
    - distinct stakeholder groups request independent changes;
    - orthogonal concerns trigger unrelated edits (*Divergent Change*); or
    - distinct caller subsets use non-overlapping subsets of fields and methods.
16. **Re-merge lockstep splits and inline pass-through shells:**
    - Merge two split parts back together whenever reading or editing one still requires reading and editing the other in lockstep.
    - Inline any split-out element that collapses to call forwarding or a trivial wrapper (failing the **Deletion Test**).

## Two-Tier Abstraction, Seams, and Inheritance

17. **Apply Two-Tier Abstraction—general-purpose Interface shapes, strict YAGNI for Seams:**
    - Shape every **Module**'s **Interface** to be *somewhat general-purpose*—decoupled from single-caller quirks or channel-specific names (e.g., `sendNotification(message)` or `deleteRange(text, start, end)` rather than `deleteConfigHeader(text)`) while implementing only current requirements.
    - Enforce strict YAGNI on standalone **Seam**s (`interface`, port, trait, or abstract base class), deleting parameters, hooks, or base classes added for variations that have not occurred.
18. **Define minimal Interfaces on the consumer side:**
    - Declare interfaces in the consuming **Module** or package rather than pre-exporting broad provider-side interfaces (let providers return concrete types unless a type exists solely to satisfy an established interface).
    - Keep each **Interface** minimal—often one or two focused methods—for stronger, easier-to-satisfy abstractions.
19. **Introduce polymorphism only for repeated multi-site switches, and inline wrong abstractions:**
    - Keep a single, localized `switch` or conditional over a type tag as direct branching; refactor to polymorphic dispatch only when the *same* type switch repeats across multiple sites.
    - As soon as a shared function, helper, or base class sprouts caller-specific flags or conditional branches, **inline the abstraction back into each call site**, strip unused branches per caller, and redesign a clean **Interface** only once genuine shared structure is clear.
20. **Favor composition and delegation over inheritance, replacing Refused Bequest with delegation:**
    - Prefer black-box object composition and interface delegation over class inheritance so collaborators stay decoupled from base-class internals.
    - Whenever a subclass uses only a fraction of its superclass's **Interface** or rejects the base contract (*Refused Bequest*), replace inheritance with delegation rather than disabling or working around unused base methods.
21. **Restrict inheritance to strict behavioral subtyping and document self-use or prohibit subclassing:**
    - Inherit only when every subtype instance is behaviorally substitutable for the supertype (*is-a* behavior, never mere code reuse): overridden methods must keep or **weaken preconditions**, keep or **strengthen postconditions**, and preserve all supertype **invariants and history properties** (Design by Contract).
    - When allowing inheritance, document all internal self-use among overridable methods and never invoke overridable methods from constructors; otherwise prohibit subclassing explicitly (`final`, `sealed`, or closed by convention).
