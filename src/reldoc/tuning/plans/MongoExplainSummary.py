from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from reldoc.framework.infrastructure.connections.MongoConnection import MongoDocument


class MongoExplainSummary:
    @classmethod
    def of(cls, explain: MongoDocument) -> dict[str, Any]:
        """The figures that matter, from either of the two shapes `explain` answers in."""
        stages = explain.get("stages", [])
        source = stages[0].get("$cursor", {}) if stages else explain
        stats: MongoDocument = source.get("executionStats") or explain.get("executionStats") or {}
        planner: MongoDocument = source.get("queryPlanner") or explain.get("queryPlanner") or {}
        return {
            "returned": stats.get("nReturned"),
            "docs_examined": stats.get("totalDocsExamined"),
            "keys_examined": stats.get("totalKeysExamined"),
            "milliseconds": stats.get("executionTimeMillis"),
            "plan": list(dict.fromkeys(cls._stage_names(planner.get("winningPlan", {}), []))),
            "pipeline": [next(iter(stage)) for stage in stages[1:]],
        }

    @classmethod
    def _stage_names(cls, node: object, names: list[str]) -> list[str]:
        match node:
            case dict():
                if "stage" in node:
                    index = node.get("indexName")
                    names.append(f"{node['stage']}[{index}]" if index else str(node["stage"]))
                for value in node.values():
                    cls._stage_names(value, names)
            case list():
                for value in node:
                    cls._stage_names(value, names)
        return names
