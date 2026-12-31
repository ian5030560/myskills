# Dependency Direction and Wiring

Use these rules both to shape dependency **Seam**s and object-graph wiring in new code and as a red-flag checklist when reviewing or refactoring existing code. Every rule violation in existing code is a concrete refactoring target.

## Dependency Direction and External Service Interfaces

1. **Point dependencies inward toward caller-defined Interfaces:**
   - Make business and domain **Module**s depend only on **Interface**s defined for their own domain needs.
   - Keep external technologies—databases, network clients, file systems, UI frameworks, and third-party SDKs—outside the core, attaching them as **Adapter**s at architectural **Seam**s so outer infrastructure depends on inner policy.
2. **Expose one dedicated operation function per external action:** Define a specific, intent-named operation on an external service **Interface** for each distinct interaction (such as `getUser` or `createOrder`) with domain-typed inputs and outputs, rather than a generic `request(endpoint, payload)` or `fetch(url)` pass-through that leaks transport mechanics.

## Explicit Dependency Reception and Direct Construction

3. **Receive cross-boundary and volatile collaborators explicitly:**
   - Accept collaborators that cross architectural boundaries, require environment setup, or introduce nondeterminism—I/O, database handles, network transports, system clocks, random generators, and external services—via constructor or function parameters rather than instantiating them or reading globals inside business **Module**s.
   - With a single real external implementation, accept that concrete client (or a minimal consumer-side structural protocol) directly rather than declaring a standalone port or abstract base class.
   - Keep injection constructors limited to storing and validating collaborators without executing I/O or heavy work.
4. **Construct value objects and fast, deterministic collaborators directly:** Instantiate domain value objects, plain data structures, and fast, deterministic internal collaborators directly where used rather than injecting stable same-boundary helpers or adding single-implementation **Seam**s.
5. **Pass each layer only its direct collaborators:** Supply each intermediate **Module** only with the already-assembled direct collaborator it invokes; wire transitive lower-level dependencies (such as a database connection or HTTP client) at the entry point instead of threading them through intermediate layers.
6. **Diagnose constructor over-injection as responsibility overload:**
   - Treat a constructor requiring roughly four or more collaborators as a signal of mixed responsibilities or entangled decision logic and I/O.
   - Shrink the count by extracting pure decision logic into dependency-free functions, or grouping a cohesive collaborator cluster behind a focused Facade service representing one domain capability.
   - Never hide the coupling behind a Service Locator or pack unrelated services into a grab-bag parameter object.

## Centralized Wiring and Service Locator Boundary

7. **Centralize object-graph assembly in a single Composition Root:**
   - Wire the application's object graph in one dedicated Composition Root at or immediately adjacent to the application entry point, separating service configuration from service use.
   - Keep the Composition Root linear and free of business logic (splitting large graphs into local entry-layer helper functions as needed), and keep reusable libraries free of their own Composition Root or container requirements.
8. **Default to manual constructor wiring (Pure DI) and confine any container to the entry point:**
   - Assemble small-to-medium systems directly with explicit constructor calls (Pure DI) to preserve compile-time type checking, explicit lifecycles, and clear call traceability.
   - Introduce a compile-time dependency generator or convention-based container only when a deep object graph or complex scoped lifecycle warrants the cost, and confine every reference to that container strictly inside the Composition Root.
9. **Keep business modules free of Service Locator lookups, permitting only a single boundary bootstrap:**
   - Declare every required collaborator in explicit constructor or function signatures rather than resolving services from a Service Locator, global registry, container handle, or untyped context bag inside business **Module**s, surfacing missing bindings at compile or startup wiring time.
   - Permit a single Service Locator lookup only at the application entry point or inside a thin **Adapter** at a legacy framework boundary whose instantiation you cannot control, solely to obtain the top-level root service and hand off immediately to explicitly wired collaborators.
