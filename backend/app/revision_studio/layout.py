"""Layout selection for a Revision Studio topic (docs/REVISION_STUDIO.md).

Pure and deterministic: the relationships inside one topic decide the shape of its board. No
database, no model call. The first matching rule wins, in this order:

1. contrast  - a CONTRASTS_WITH link whose two ends each have other related concepts
2. cycle     - a directed cycle of at least 3 concepts over PREREQUISITE_OF, DEPENDS_ON or USES
3. tree      - at least 60% of links are IS_A, PART_OF or EXAMPLE_OF and they form one rooted tree
4. flow      - PREREQUISITE_OF / DEPENDS_ON form a DAG whose longest path has at least 3 concepts
5. web       - one concept holds at least half of the links (a hub)
6. cluster   - anything else
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Hashable, Iterable, Sequence
from dataclasses import dataclass

CYCLE_TYPES = frozenset({"PREREQUISITE_OF", "DEPENDS_ON", "USES"})
FLOW_TYPES = frozenset({"PREREQUISITE_OF", "DEPENDS_ON"})
TREE_TYPES = frozenset({"IS_A", "PART_OF", "EXAMPLE_OF"})
TREE_SHARE = 0.6
MIN_CYCLE = 3
MIN_FLOW_PATH = 3
MIN_WEB_LINKS = 3  # a single link would make both of its ends a "hub"


@dataclass(frozen=True)
class Link:
    source: Hashable
    target: Hashable
    relationship_type: str


@dataclass(frozen=True)
class LayoutChoice:
    layout: str
    reason: str


def _unique(links: Iterable[Link], members: set[Hashable]) -> list[Link]:
    """Links between two members, once each, without self links."""
    seen: set[tuple[Hashable, Hashable, str]] = set()
    out: list[Link] = []
    for link in links:
        if link.source == link.target or link.source not in members or link.target not in members:
            continue
        key = (link.source, link.target, link.relationship_type)
        if key not in seen:
            seen.add(key)
            out.append(link)
    return out


def _neighbours(links: Sequence[Link]) -> dict[Hashable, set[Hashable]]:
    near: dict[Hashable, set[Hashable]] = defaultdict(set)
    for link in links:
        near[link.source].add(link.target)
        near[link.target].add(link.source)
    return near


def _contrast(links: Sequence[Link]) -> tuple[Hashable, Hashable] | None:
    near = _neighbours(links)
    for link in links:
        if link.relationship_type != "CONTRASTS_WITH":
            continue
        a, b = link.source, link.target
        if near[a] - {b} and near[b] - {a}:
            return a, b
    return None


def find_cycle(edges: Sequence[tuple[Hashable, Hashable]], min_length: int) -> list[Hashable]:
    """A simple directed cycle of at least `min_length` nodes, or []. Topics hold at most 8
    concepts, so a plain depth-first search is cheap."""
    out: dict[Hashable, list[Hashable]] = defaultdict(list)
    for a, b in edges:
        out[a].append(b)
    nodes = sorted(out, key=str)

    def walk(start: Hashable, node: Hashable, path: list[Hashable]) -> list[Hashable]:
        for nxt in sorted(out.get(node, []), key=str):
            if nxt == start and len(path) >= min_length:
                return list(path)
            if nxt not in path and str(nxt) > str(start):  # each cycle is found from its minimum
                found = walk(start, nxt, [*path, nxt])
                if found:
                    return found
        return []

    for start in nodes:
        found = walk(start, start, [start])
        if found:
            return found
    return []


def flow_order(links: Sequence[Link]) -> list[tuple[Hashable, Hashable]]:
    """Learning-order edges (earlier -> later): `A PREREQUISITE_OF B` puts A before B and
    `A DEPENDS_ON B` puts B before A."""
    edges = []
    for link in links:
        if link.relationship_type == "PREREQUISITE_OF":
            edges.append((link.source, link.target))
        elif link.relationship_type == "DEPENDS_ON":
            edges.append((link.target, link.source))
    return edges


def longest_path(edges: Sequence[tuple[Hashable, Hashable]]) -> int | None:
    """Number of concepts on the longest path, or None when the edges contain a cycle."""
    out: dict[Hashable, list[Hashable]] = defaultdict(list)
    indegree: dict[Hashable, int] = defaultdict(int)
    nodes: set[Hashable] = set()
    for a, b in set(edges):
        out[a].append(b)
        indegree[b] += 1
        nodes.update((a, b))
    depth = dict.fromkeys(nodes, 1)
    ready = sorted((n for n in nodes if indegree[n] == 0), key=str)
    visited = 0
    while ready:
        node = ready.pop()
        visited += 1
        for nxt in out.get(node, []):
            depth[nxt] = max(depth[nxt], depth[node] + 1)
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                ready.append(nxt)
    if visited != len(nodes):
        return None
    return max(depth.values(), default=0)


def tree_parents(links: Sequence[Link]) -> dict[Hashable, Hashable] | None:
    """child -> parent for the hierarchy links when they form ONE rooted tree, else None.
    `A IS_A B`, `A PART_OF B` and `A EXAMPLE_OF B` all make B the parent of A."""
    parent: dict[Hashable, Hashable] = {}
    nodes: set[Hashable] = set()
    for link in links:
        if link.relationship_type not in TREE_TYPES:
            continue
        if parent.get(link.source, link.target) != link.target:
            return None  # two different parents
        parent[link.source] = link.target
        nodes.update((link.source, link.target))
    roots = nodes - set(parent)
    if len(roots) != 1:
        return None
    root = next(iter(roots))
    for node in nodes:
        seen: set[Hashable] = set()
        while node != root:
            if node in seen:
                return None  # a loop, not a tree
            seen.add(node)
            node = parent[node]
    return parent


def choose_layout(concepts: Iterable[Hashable], links: Iterable[Link]) -> LayoutChoice:
    """Pick the board shape for one topic and say why."""
    members = set(concepts)
    rel = _unique(links, members)

    pair = _contrast(rel)
    if pair is not None:
        return LayoutChoice("contrast", "Two opposing ideas, each with related concepts")

    cycle = find_cycle(
        [(link.source, link.target) for link in rel if link.relationship_type in CYCLE_TYPES],
        MIN_CYCLE,
    )
    if cycle:
        return LayoutChoice("cycle", f"Directed cycle of {len(cycle)} concepts")

    hierarchy = [link for link in rel if link.relationship_type in TREE_TYPES]
    if rel and len(hierarchy) / len(rel) >= TREE_SHARE and tree_parents(rel) is not None:
        return LayoutChoice(
            "tree", f"{len(hierarchy)} of {len(rel)} links are kind-of, part-of or example-of"
        )

    path = longest_path(flow_order(rel))
    if path is not None and path >= MIN_FLOW_PATH:
        return LayoutChoice("flow", f"Learning order runs through {path} concepts")

    if len(rel) >= MIN_WEB_LINKS:
        degree: dict[Hashable, int] = defaultdict(int)
        for link in rel:
            degree[link.source] += 1
            degree[link.target] += 1
        top = max(degree.values())
        if top * 2 >= len(rel):
            return LayoutChoice("web", f"One concept holds {top} of {len(rel)} links")

    return LayoutChoice("cluster", "Related concepts without a single clear shape")
