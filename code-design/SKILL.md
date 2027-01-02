---
name: code-design
description: "Designs new code structure and reviews or refactors existing architecture in any language. Use when deciding class vs. pure data, splitting or merging modules, reducing parameters, replacing boolean flags or null returns, structuring error handling, parsing external inputs into types, defining Value Objects/Entities/Aggregates, wiring dependencies (DI vs. Service Locator), or naming/commenting interfaces. Do not use for software testing/TDD/mocking strategies, linter/formatter style rules, pure spec-compliance PR reviews, or trivial one-line edits."
license: MIT
metadata:
  version: "1.2.0"
---

Design new code structures or review and refactor existing code for structural clarity, deep **Interface**s, and clean **Seam**s across any programming language.

## Language and Scope

- **Reply language:** Respond and discuss in the language the user is conversing in. If the conversation language is ambiguous (for example, the user sent only code or a file path), ask which language to use before proceeding. Keep code identifiers in the target codebase's language.
- **Scope:** Focus strictly on code structure, **Seam**s, contracts, responsibilities, types, and error handling. Leave software testing strategies (TDD loops, mock boundaries, test doubles) and language-specific formatter or linter style rules out of scope.

## Shared Vocabulary

Use these exact terms consistently when analyzing designs and reporting findings:

- **Module:** Any unit of code that has an interface and an implementation—a function, class, or package.
- **Interface:** Everything a caller must know to use a module correctly: type signatures, invariants, required call ordering, error conditions, required configuration, and performance characteristics.
- **Depth:** Behavior delivered per unit of interface a caller must learn (**Leverage**). Measure depth by caller value, never by implementation line count relative to the interface.
- **Leverage:** The caller's payoff from a deep module: one implementation behind a small interface delivers substantial behavior across call sites.
- **Locality:** The maintainer's payoff: related changes, bugs, and domain knowledge live in one place rather than forcing jumps across many small modules.
- **Seam:** The location defined by an **Interface** where behavior can vary without editing the code at that site.
- **Adapter:** Concrete code implementing an **Interface** at a **Seam**.
- **Deletion Test:** A structural thought experiment (distinct from automated software tests): imagine deleting the module. If its complexity vanishes with it, the module is pass-through noise; if its complexity scatters back across callers, the module earns its existence.

## Four Core Principles

1. **Hide one changing decision:** Build each **Module** to conceal one difficult or likely-to-change design decision (such as a storage layout, wire format, or policy) behind its **Interface**, keeping every step that shares that representation secret inside the same **Module** rather than slicing along execution-order phases.
2. **Pass the Deletion Test:** Keep only modules whose removal would scatter real complexity across callers; inline pass-through wrappers and middlemen whose complexity disappears when deleted.
3. **Co-locate what changes together (Locality):** Group data, functions, and rules that change at the same time and for the same reason into one **Module** so a single change lands in one place.
4. **Require two real adapters for a seam:** Introduce a standalone **Seam** (interface, port, or abstract base) only when a second real **Adapter** exists; collapse single-adapter seams. For structural design, count only real **Adapters**; whether a test double justifies a **Seam** belongs to your testing workflow.

## Workflows

Choose the workflow matching the user's request and satisfy every step's completion criterion before finishing. For a single focused design question, load the matching reference and answer directly without running a full Mode 1/2 cycle. For mixed tasks (reviewing existing code and designing new modules), run Mode 2 first, then Mode 1.

- **Snippet Audit (both modes):** Before presenting any code snippet you write or refactor, inspect it line by line for parameter counts, boolean flags, `null` returns, unused fields, unreachable branches, pass-through wrappers, and error-contract consistency.

### Mode 1: Design New Code

1. **Identify changing decisions and state needs:** List the design decisions likely to change, the invariants to protect, and whether internal state mutates over time. *Done when:* every proposed **Module** names the specific changing decision it hides.
2. **Load matching topic references:** Open every triggered reference listed under `## Topic References` for the constructs involved. *Done when:* all relevant topic files are loaded into context.
3. **Design important interfaces at least twice:** For each **Module** or **Interface** that is public, crosses an architectural boundary, or serves multiple call sites (skip single-use private helpers), sketch at least two genuinely distinct designs under contrasting constraints (such as minimal entry points, broadest caller generality, simplest common-case call, or explicit ports-and-adapters **Seam**). Compare the alternatives on **Depth** (**Leverage**), **Locality**, and **Seam** placement before choosing or synthesizing the final shape. *Done when:* at least two distinct interface options and their trade-offs on depth, locality, and seams are compared explicitly.
4. **Finalize contracts and self-check:** Specify signatures, invariants, and error handling, then audit the design against the Four Core Principles, Universal Expression Rules, and every rule in the loaded topic references, and run the **Snippet Audit** on every code snippet you write, resolving all violations before presenting. *Done when:* every applicable rule and the **Snippet Audit** pass with zero unresolved red flags in both prose and code snippets.

### Mode 2: Review or Refactor Existing Code

1. **Prioritize high-churn hotspots:** When reviewing a repository with broad scope, focus first on files and modules modified frequently or recently, where structural deepening pays off on upcoming changes; leave stable, rarely edited code alone unless explicitly asked. If given only a code snippet or a repository without history, skip hotspot ranking and start at Step 2. *Done when:* the target scope is bounded and ordered by change impact.
2. **Scan for friction signals and run the Deletion Test:** Trace how one concept or change moves through the code. Flag fragmentation where understanding one behavior requires hopping across many tiny modules (low **Locality**), and run the **Deletion Test** on wrappers, helpers, and single-adapter interfaces. *Done when:* every pass-through module, false **Seam**, and cross-module jumping hotspot in scope is cataloged.
3. **Load matching topic references:** Open every triggered reference under `## Topic References` matching the code constructs in scope. *Done when:* all applicable topic files are loaded into context.
4. **Report concrete findings and refactoring moves:** Check the code against the Four Core Principles, Universal Expression Rules, and loaded topic references. Format each finding as: ``- `[location]` **Rule/Principle:** <violated rule> — **Why/Trade-off:** <cost> — **Move:** <concrete refactoring action>`` (merge shallow modules, split unrelated responsibilities, inline a false or caller-branching abstraction, tighten types, push I/O to the outer shell, or straighten dependencies). Run the **Snippet Audit** on any refactored code snippets before presenting. If the user asked to refactor rather than only review, apply the agreed refactoring moves and re-audit the changed code. *Done when:* every finding pairs a specific location and violated principle with an actionable refactoring move (and every refactored snippet or modified file passes the loaded rules and **Snippet Audit**).

## Universal Expression Rules

Apply these four rules on every design and review task:

- **Name for intent and align with the project glossary:** Name constructs after their purpose and domain role rather than their implementation mechanism or raw data type. If the project maintains a `GLOSSARY.md`, use one canonical term from it per concept system-wide (otherwise follow existing domain terms consistently), and scale name length to visibility scope—compact in tight local scopes, descriptive across wider **Module** **Interface**s—with clear, unabbreviated words.
- **Turn naming friction into responsibility splits:** Treat struggle to find a clear name—or reliance on `And`, `Or`, `Manager`, `Helper`, `Util`, or `Processor`—as a structural diagnostic. First write out the completely honest, unabbreviated long name stating everything the construct does, then split out the unrelated clauses into separate functions, parameter objects, value objects, or modules.
- **Comment interface contracts and rationale, refactoring obscure code first:** Reserve comments for what code cannot express directly: **Interface** contracts (what an instance represents, units, ownership, preconditions, postconditions, and any unencoded ordering or error rules), design rationale (*why* a choice was made), and cross-site coupling notes. When tricky code needs a comment to explain how it works, refactor the code (extract an intent-named function, rename, tighten types) instead of commenting around it; when an **Interface** comment resists staying concise, simplify the **Interface** first.
- **Recommend an ADR only when all three criteria hold:** Propose or write an Architecture Decision Record only when a decision simultaneously is (1) difficult or costly to reverse, (2) surprising to a reader without historical context, and (3) the outcome of weighing genuine trade-offs among multiple viable options.

## Topic References

Load the matching reference files on demand for both designing new code and auditing existing code for red flags:

- **Functions, signatures, pure core vs. I/O shell, internal/public preconditions, and error handling:** Read `references/functions-and-errors.md` whenever designing, reviewing, or refactoring function decomposition, parameter lists, return contracts, command/query separation, side effects, internal or public function preconditions, or error and exception handling.
- **Modules, objects vs. pure data, splitting/merging, seams, and inheritance:** Read `references/modules-and-abstraction.md` whenever choosing between classes and pure data, shaping class or package interfaces, splitting or merging modules (Data Clumps, Feature Envy, Divergent Change), or using interfaces, polymorphism, or inheritance.
- **Types, external/untrusted input parsing, Value Objects, Entities, and Aggregates:** Read `references/types-and-domain.md` whenever encoding invariants in types, parsing external or untrusted inputs into narrow types at system boundaries, wrapping primitives, distinguishing Value Objects, Entities, and Domain Services, or defining Aggregate consistency boundaries.
- **Dependency direction, injection, Composition Root, and Service Locators:** Read `references/dependencies.md` whenever isolating external services behind inward-pointing interfaces, deciding what to inject versus construct directly, wiring object graphs in a Composition Root, or replacing Service Locators and globals.
