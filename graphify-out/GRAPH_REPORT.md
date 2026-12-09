# Graph Report - radardomercado  (2026-12-08)

## Corpus Check
- 7 files · ~67,236 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 2 file(s) not represented in the graph (top: (none) 2)

## Summary
- 89 nodes · 106 edges · 9 communities (6 shown, 3 thin omitted)
- Extraction: 100% EXTRACTED · 0% INFERRED · 0% AMBIGUOUS
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `89a2821f`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- newsletter_diaria.py
- pages.yml
- steps
- newsletter_condominios.py
- graphify.yml
- README.md
- ra_segmentos_ws.sh
- steps

## God Nodes (most connected - your core abstractions)
1. `steps` - 6 edges
2. `steps` - 5 edges
3. `permissions` - 4 edges
4. `deploy` - 4 edges
5. `extrair()` - 4 edges
6. `ler()` - 4 edges
7. `on` - 3 edges
8. `push` - 3 edges
9. `concurrency` - 3 edges
10. `graph` - 3 edges

## Surprising Connections (you probably didn't know these)
- None detected - all connections are within the same source files.

## Import Cycles
- None detected.

## Communities (9 total, 3 thin omitted)

### Community 0 - "newsletter_diaria.py"
Cohesion: 0.15
Nodes (6): extrair(), extrair(), lab(), ler(), secao(), ttl()

### Community 1 - "pages.yml"
Cohesion: 0.15
Nodes (12): concurrency, cancel-in-progress, group, name, on, push, workflow_dispatch, permissions (+4 more)

### Community 2 - "steps"
Cohesion: 0.15
Nodes (13): environment, runs-on, steps, name, url, jobs, deploy, id (+5 more)

### Community 3 - "newsletter_condominios.py"
Cohesion: 0.19
Nodes (5): curto(), iso(), nodate(), curto(), nodate()

### Community 5 - "graphify.yml"
Cohesion: 0.17
Nodes (11): concurrency, cancel-in-progress, group, name, on, push, workflow_dispatch, permissions (+3 more)

### Community 8 - "steps"
Cohesion: 0.22
Nodes (9): runs-on, steps, jobs, graph, name, run, uses, with (+1 more)

## Knowledge Gaps
- **3 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `jobs` connect `steps` to `pages.yml`?**
  _High betweenness centrality (0.041) - this node is a cross-community bridge._