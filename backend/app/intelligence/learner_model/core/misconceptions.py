"""Groups confusable concepts into clusters (connected groups of alike, jointly-missed concepts).

Built on the pairs found by `interference`: two pairs that share a concept join into one cluster.
Pure standard library."""

from __future__ import annotations

import hashlib
from collections.abc import Sequence
from dataclasses import dataclass

from app.intelligence.learner_model.core.interference import ConfusablePair


@dataclass(frozen=True)
class Params:
    max_clusters: int = 3  # clusters shown at once
    max_concepts: int = 5  # concepts kept per cluster (highest total score first)


@dataclass(frozen=True)
class Cluster:
    concept_ids: tuple[str, ...]  # sorted
    pairs: int
    score: float

    @property
    def key(self) -> str:
        return cluster_key(self.concept_ids)


def cluster_key(concept_ids: Sequence[str]) -> str:
    """Stable id of a group of concepts, whatever order they come in."""
    return hashlib.sha256("|".join(sorted(concept_ids)).encode()).hexdigest()


def cluster_pairs(pairs: Sequence[ConfusablePair], params: Params | None = None) -> list[Cluster]:
    params = params or Params()
    parent: dict[str, str] = {}

    def find(x: str) -> str:
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for p in pairs:
        parent[find(p.a)] = find(p.b)
    members: dict[str, dict[str, float]] = {}
    count: dict[str, int] = {}
    score: dict[str, float] = {}
    for p in pairs:
        root = find(p.a)
        m = members.setdefault(root, {})
        m[p.a] = m.get(p.a, 0.0) + p.score
        m[p.b] = m.get(p.b, 0.0) + p.score
        count[root] = count.get(root, 0) + 1
        score[root] = score.get(root, 0.0) + p.score
    out = []
    for root, m in members.items():
        top = sorted(m, key=lambda c: (-m[c], c))[: params.max_concepts]
        out.append(Cluster(tuple(sorted(top)), count[root], score[root]))
    out.sort(key=lambda c: (-c.score, c.concept_ids))
    return out[: params.max_clusters]
