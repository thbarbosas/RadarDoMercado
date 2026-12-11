# Graph Report - RadarDoMercado  (2026-12-11)

## Corpus Check
- 12 files · ~92,472 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 2 file(s) not represented in the graph (top: (none) 2)

## Summary
- 138 nodes · 171 edges · 11 communities (9 shown, 2 thin omitted)
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 2 edges (avg confidence: 0.68)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `2e88d3e0`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- newsletter_diaria.py
- pages.yml
- steps
- newsletter_condominios.py
- coleta_reclameaqui.py
- graphify.yml
- README.md
- ra_segmentos_ws.sh
- steps
- coleta-reclameaqui.yml
- steps

## God Nodes (most connected - your core abstractions)
1. `main()` - 7 edges
2. `steps` - 6 edges
3. `steps` - 5 edges
4. `steps` - 5 edges
5. `browser_json()` - 5 edges
6. `chamadas_do_site()` - 5 edges
7. `achar()` - 5 edges
8. `on` - 4 edges
9. `coletar` - 4 edges
10. `permissions` - 4 edges

## Surprising Connections (you probably didn't know these)
- None detected - all connections are within the same source files.

## Import Cycles
- None detected.

## Communities (11 total, 2 thin omitted)

### Community 0 - "newsletter_diaria.py"
Cohesion: 0.14
Nodes (6): extrair(), extrair(), lab(), ler(), secao(), ttl()

### Community 1 - "pages.yml"
Cohesion: 0.15
Nodes (12): concurrency, cancel-in-progress, group, name, on, push, workflow_dispatch, permissions (+4 more)

### Community 2 - "steps"
Cohesion: 0.15
Nodes (13): environment, runs-on, steps, name, url, jobs, deploy, id (+5 more)

### Community 3 - "newsletter_condominios.py"
Cohesion: 0.13
Nodes (5): curto(), iso(), nodate(), curto(), nodate()

### Community 4 - "coleta_reclameaqui.py"
Cohesion: 0.12
Nodes (10): _abrir(), achar(), Bloqueado, browser_json(), chamadas_do_site(), get(), http_json(), indices() (+2 more)

### Community 5 - "graphify.yml"
Cohesion: 0.17
Nodes (11): concurrency, cancel-in-progress, group, name, on, push, workflow_dispatch, permissions (+3 more)

### Community 8 - "steps"
Cohesion: 0.22
Nodes (9): runs-on, steps, jobs, graph, name, run, uses, with (+1 more)

### Community 9 - "coleta-reclameaqui.yml"
Cohesion: 0.14
Nodes (13): concurrency, cancel-in-progress, group, name, on, push, schedule, workflow_dispatch (+5 more)

### Community 10 - "steps"
Cohesion: 0.20
Nodes (10): runs-on, steps, timeout-minutes, jobs, coletar, name, run, uses (+2 more)

## Knowledge Gaps
- **2 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `jobs` connect `steps` to `coleta-reclameaqui.yml`?**
  _High betweenness centrality (0.074) - this node is a cross-community bridge._
- **Should `newsletter_diaria.py` be split into smaller, more focused modules?**
  _Cohesion score 0.1368421052631579 - nodes in this community are weakly interconnected._
- **Should `newsletter_condominios.py` be split into smaller, more focused modules?**
  _Cohesion score 0.13450292397660818 - nodes in this community are weakly interconnected._
- **Should `coleta_reclameaqui.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12318840579710146 - nodes in this community are weakly interconnected._
- **Should `coleta-reclameaqui.yml` be split into smaller, more focused modules?**
  _Cohesion score 0.14285714285714285 - nodes in this community are weakly interconnected._