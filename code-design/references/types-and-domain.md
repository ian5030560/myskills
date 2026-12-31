# Type Structure and Domain Modeling

Use these rules both to shape new data types and domain boundaries and as a red-flag checklist when reviewing or refactoring existing code. Every rule violation in existing code is a concrete refactoring target.

## Type Structure and Boundary Parsing

1. **Make illegal states unrepresentable through type shapes:**
   - Encode domain invariants directly in data definitions—using tagged unions, sum types, sealed variant hierarchies, or per-state records where each variant carries only the fields valid in that state—rather than pairing a status tag or boolean flag with conditionally nullable fields.
   - Prefer exhaustive pattern matching without catch-all defaults so newly added variants surface unhandled sites during type checking.
2. **Narrow types wherever `"impossible"` assertions or forced unwraps appear:**
   - Treat `"impossible"` / `"unreachable"` assertions, forced non-null unwraps (`!`, `.unwrap()`, `.Value`), and defensive branches guarding supposedly unreachable states as signals that a type is wider than the real invariant.
   - Tighten the upstream type shape so invalid branches disappear by construction instead of asserting around them.
3. **Parse external data once at the system boundary (`parse, don't validate`):** Transform untrusted or loosely structured inputs (network payloads, CLI arguments, database rows, environment variables) once at the system boundary into narrow, invariant-preserving domain types and return those types, rather than running check-only validations that discard proof of validity and force repeated checks deeper in the call graph.
4. **Enforce runtime parsing at boundaries in compile-time-only type systems:** In languages whose type annotations are erased or checked only statically (such as TypeScript or Python), run explicit runtime parsing and schema enforcement at every external boundary; static annotations protect internal **Module**s only after boundary code verifies the runtime shape.
5. **Guard invariants beyond type shapes with non-bypassable validating constructors:**
   - Enforce rules that algebraic shapes cannot express—numeric ranges, string formats, or cross-field formulas such as `min <= max`—inside a single validating constructor or factory function.
   - Close every bypass path (public raw constructors, unchecked deserialization, mutable fields) so every live instance satisfies its invariant upon construction.
6. **Keep volatile, logic-neutral states as simple data rather than complex types:**
   - Leave a state as a plain field or simple enum when internal domain logic rarely branches on it, transitions occur outside the codebase, or its business rules change frequently.
   - Reserve rich per-state type encodings for states whose distinct transitions and invariants repay the modeling complexity.
7. **Wrap meaningful or constrained primitives in immutable value objects:**
   - Encapsulate raw primitives that carry domain meaning, units, format constraints, or distinct roles (such as `EmailAddress`, `Money`, or `UserId` vs. `OrderId`) in dedicated immutable value objects to prevent silent argument swaps and meaningless operations (such as arithmetic on identifiers).
   - Skip trivial wrappers that callers immediately unwrap everywhere without gaining domain safety.

## Value Objects, Entities, and Domain Services

8. **Distinguish Value Objects from Entities by attribute interchangeability versus persistent identity:**
   - Model a concept as an immutable Value Object (defined by structural equality; give distinct domain roles separate types even when their structure matches) when any two instances with matching attributes are interchangeable.
   - Model a concept as an Entity with an explicit, stable identity only when it must be recognized as the *same* individual across time and attribute changes, keeping it focused on identity and lifecycle transitions.
9. **Model whole-replaceable parts as Value Objects:** Represent sub-components and cohesive attribute clumps that can be replaced as a whole value on change as immutable Value Objects rather than child Entities, placing transformations in standalone pure functions that return new values.
10. **Place cross-concept operations in stateless Domain Services:** Express domain operations, policies, or calculations that belong naturally to no single Entity or Value Object as stateless Domain Service operations (or pure domain functions) rather than distorting an Entity or inventing hollow noun classes.

## Aggregates, Consistency Boundaries, and Ubiquitous Language

11. **Scope each Aggregate strictly to true single-transaction invariants and keep it small:** Draw each Aggregate boundary around only the minimal set of objects governed by a true business invariant that must hold immediately on a single transaction commit—defaulting to a root Entity plus Value Objects—rather than clustering entire association graphs that inflate memory cost and contention.
12. **Choose transactional versus eventual consistency by asking whose job consistency is:**
    - Enforce immediate transactional consistency inside one Aggregate when keeping the affected data consistent is the responsibility of the user or caller executing the current operation.
    - Coordinate updates across separate Aggregates through eventual consistency (domain events or async workflows) when consistency belongs to another actor, policy, or downstream step.
13. **Reference only the Aggregate root and reference across Aggregates by ID only:**
    - Route all external access and commands through the Aggregate root rather than holding or mutating direct references to internal members from outside.
    - Reference other Aggregates strictly by typed identity values (such as `CustomerId` or `OrderId`) rather than direct object references.
14. **Treat stubborn boundary friction as a signal of a missing domain concept:** When Aggregate boundaries, consistency splits, or ownership rules remain awkward across multiple modeling attempts, re-examine the domain rather than forcing technical workarounds—persistent friction signals an implicit domain concept, policy, or event waiting to be named explicitly.
15. **Curate canonical domain concepts in `GLOSSARY.md` free of implementation mechanics:**
    - Define each domain noun and verb once in a shared `GLOSSARY.md`, resolving overloaded words (such as disambiguating `account` into `Customer`, `User`, or `Subscription`) so **Module**s and **Seam**s draw from unambiguous concepts.
    - Describe purely what each concept means in the domain, keeping database schemas, transport formats, and code mechanics out of `GLOSSARY.md`.
16. **Stress-test concept boundaries against concrete scenarios and call out mismatches immediately:**
    - Walk concrete edge-case scenarios across candidate domain boundaries to verify where invariants and ownership truly lie.
    - Call out mismatches immediately whenever code behavior diverges from how domain experts or developers describe the concept.
