# AGraph Phase 1

**[최신 상태와 다음 작업](docs/IMPLEMENTATION_STATUS.md)** · [설계 결정과 명세 변경](docs/DESIGN_DECISIONS.md) · [작업 이력](docs/DEVELOPMENT_LOG.md) · [테스트 보고서](docs/TEST_REPORT.md) · [작업 규칙](AGENTS.md)

Initial memory-only structural subset. The local repository started on an unborn
master with no remote, legacy source or runnable baseline tests. Development
started on phase-1. Original handoff documents and fixtures are unchanged.

Run with Python 3.14 and Node 24 from the repository root.

```powershell
python -B tests/structural.py
node tests/structural.mjs
python -B tests/id_allocation.py -v
node --test tests/id_allocation.mjs
python -B tests/conformance/structural_smoke.py
Push-Location tests/conformance
python check_conformance.py --self-test
Pop-Location
```

Pass the Node executable path as the first argument to structural_smoke.py
if Node is outside PATH. The smoke runner starts isolated processes and passes
only step inputs over stdin. It checks CT-001 except DescribeCapabilities,
CT-002 through CT-013 (84 steps per language, including the ID allocation probes). Adapters currently consume
one scenario per process and do not yet emit full release traces.

ID allocation uses UUID v4 by default. Trusted local callers can inject synchronous
candidate generators using `AGraph.create(entity_id_generator=...)` and
`AGraph.create({entityIdGenerator: ...})`, respectively. Graph ID generators use
`graph_id_generator` and `graphIdGenerator`. Omitted IDs retry collisions up to
16 candidate checks; an explicit ID never triggers the generator. A failed
allocation or rejected Add does not commit an ID or a new revision. Generator
callbacks must not mutate the authority or perform external side effects.

Only empty attribute maps and local string keys are implemented. Validation
checks identity, incidence and profile only. The portable-v1 label in graph
metadata identifies the intended profile. Full value support is pending.
No release gate has passed. Keep allocation observations in trusted tests.

