# TypeScript callbacks and generics

The TypeScript 5.7.3 checker resolves re-exports, selected overloads and instantiated
signatures in the caller's program. Declaration, parameter and control-flow IDs
belong to the owning program. Keep repository and project identities separate.

Functions, arrows and immutable aliases can identify a callable. Higher-order
calls retain named and inline argument bindings. A single overload implementation
can map fixed parameter positions. Rest mappings remain uncertain.

A callback parameter invocation keeps `declared_target: null`,
`CALLBACK_PARAMETER_OPEN_WORLD` and `dispatch_complete: false`. Local bindings may
supply candidates even when only one caller was found. Union branches can yield
AMBIGUOUS_CALLBACK, mutable references MUTABLE_CALLBACK and dynamic types DYNAMIC_ANY.

## Inspect and compare

Use the actual caller ID from the selected context.

```sh
kgmaker inspect frontend --root ./frontend --tsconfig tsconfig.json
kgmaker callgraph callees --root ./frontend --symbol "$CALLER_ID"
kgmaker callgraph callees --root ./frontend --symbol "$CALLER_ID" --include-dispatch-candidates
```

Candidate edges use `may_dispatch_to` and DISPATCH_CANDIDATE. They do not prove
runtime dispatch. Invalid references prevent publication. Offline navigation
does not start Node. See [configuration freshness](typescript-freshness.md).

[Earlier technical notes and examples at `84e4afd7`](https://github.com/p-rum/kgmaker/blob/84e4afd7d1da2bf8dcdd37f0e6c17719629c146e/docs/typescript-callbacks.md)
