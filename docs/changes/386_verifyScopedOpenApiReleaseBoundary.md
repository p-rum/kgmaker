# Verify the scoped HTTP comparison across paired release labels

T047-S09 / T047-AC09. On official #366
`5d68f4cefaaa2238281c865cdf67579e77af2e43`, tree
`7a20a7c4a1ea9318b5559edf0d218d96a93a0d60`, a test-only extension to
the existing typed DOM POST and Javac handler fixture verifies a before
pair at v1 and an after pair at v2. Each local capture resolves an exact
declared HTTP mapping with current interfaces and matching source and
target contract pins. The after capture retains the original
required-property edit.

The public `impact --before-workspace` comparison exits zero with empty
stderr and exactly one `CONTRACT_BOUNDARY_COMPARISON_UNPROVEN` frontier.
It returns a null change and an empty affected set. Both fixture file
rosters, hashes and nanosecond modification times remain unchanged.
The result stays `PARTIAL`, with runtime `NOT_OBSERVED` and deployment
and payload compatibility `UNKNOWN`.

The only code change is in `tests/test_impact_boundaries.py`. The current
cap-free native selection on tree
`bd3c65b1d8ecd2eb1da0d64a3ee157ed442d3a6c` ran with required pinned
Java/Javac 21.0.6, Kotlin 2.1.10 K1, TypeScript 5.7.3 and Node 24.22.3.
Both saved captures contain content-verified production contexts and a
symbol-resolved TypeScript POST at line 2. One native test passed in 97.10
seconds with raw and wrapper exit 0 and zero skips, failures or errors.
JUnit SHA-256 `195560898154d49d546fee0e389b483544b604e77c6fd93ee5781374743024f2`.
The earlier #365 native control used the same exact test blob.

The first whole-suite launcher collected from an incorrect import
directory and returned exit 4 before running tests. Its raw output and
JUnit remain in the verification receipt. The corrected isolated launcher
restored the absolute source cwd before pytest imports. Collect-only
verified all 5,360 baseline cases in their original collection order.
The whole invocation moved only the six predeclared installed-worker
cases earlier to run their temporary venv setup while scratch space was
available. All other cases kept their relative order, all markers held,
and the actual collection order matched the verified preflight exactly.
Collection-order receipt SHA-256
`f275e48626f094538d14dd26fcde9fb986e5c808d114c0a509edf6a65d7370c3`.

The complete ordinary cap-free Cloud suite on the same exact tree
recorded 3,870 passes, 1,489 skips and one expected xfail in 818.26 seconds.
The raw and wrapper exits were zero, with zero failures or errors and
unchanged tracked source fences. Every one of the 5,360 named outcomes
matched the accepted #366 whole suite. The native selector retains its
separate required-worker result. Whole JUnit SHA-256
`6db0a8b442d365eeb639c1459abca05c9dbde28ae89f6f301b6517fc7a7d61ca`
and stdout SHA-256
`4dd6c18634f6fc14b347fb6b697abef90d7cd9a8d0cfc29558f1364c5df685d5`.
Named parity receipt SHA-256
`9378c8ee5ed20128848335c12ff0ae143abab4471074a2c59ceb63191a7a13ac`.

Kafka, Flyway and graph-cycle acceptance retain their separate scopes.
S09 stays `IN_PROGRESS / PARTIAL`.
