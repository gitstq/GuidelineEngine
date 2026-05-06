"""
规则引擎核心模块

负责规则加载、评估、冲突检测和合规审计
"""

import json
import os
import re
import yaml
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
from pathlib import Path

from .models import (
    Guideline, Condition, Action, EvaluationResult,
    Priority, RuleStatus, ConditionOperator, ActionType,
)


class ConflictType:
    """冲突类型常量"""
    CONTRADICTION = "contradiction"        # 矛盾：一个允许一个拒绝
    REDUNDANCY = "redundancy"              # 冗余：完全相同的规则
    SUBSUMPTION = "subsumption"            # 包含：一个规则的条件是另一个的子集
    PRIORITY_INVERSION = "priority_inversion"  # 优先级倒置：低优先级规则可能覆盖高优先级


class ConflictReport:
    """冲突检测结果"""

    def __init__(self):
        self.conflicts: List[Dict[str, Any]] = []

    def add_conflict(self, conflict_type: str, rule1: Guideline,
                     rule2: Guideline, description: str, severity: str = "warning"):
        self.conflicts.append({
            "type": conflict_type,
            "rule1_id": rule1.id,
            "rule1_name": rule1.name,
            "rule2_id": rule2.id,
            "rule2_name": rule2.name,
            "description": description,
            "severity": severity,
            "detected_at": datetime.now().isoformat(),
        })

    @property
    def has_critical(self) -> bool:
        return any(c["severity"] == "critical" for c in self.conflicts)

    @property
    def count(self) -> int:
        return len(self.conflicts)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_conflicts": self.count,
            "has_critical": self.has_critical,
            "conflicts": self.conflicts,
        }

    def to_text(self) -> str:
        """生成文本格式的冲突报告"""
        if not self.conflicts:
            return "✅ 未检测到规则冲突"

        lines = [f"⚠️  检测到 {self.count} 个规则冲突:\n"]
        for i, c in enumerate(self.conflicts, 1):
            severity_icon = "🔴" if c["severity"] == "critical" else "🟡"
            lines.append(f"  {severity_icon} 冲突 #{i}: {c['description']}")
            lines.append(f"     类型: {c['type']}")
            lines.append(f"     规则1: [{c['rule1_id']}] {c['rule1_name']}")
            lines.append(f"     规则2: [{c['rule2_id']}] {c['rule2_name']}")
            lines.append(f"     严重程度: {c['severity']}")
            lines.append("")

        return "\n".join(lines)


class AuditLog:
    """合规审计日志"""

    def __init__(self, max_entries: int = 10000):
        self.entries: List[Dict[str, Any]] = []
        self.max_entries = max_entries
        self._stats = {
            "total_evaluations": 0,
            "total_triggered": 0,
            "total_denied": 0,
            "total_warned": 0,
            "total_allowed": 0,
        }

    def log(self, result: EvaluationResult):
        """记录评估结果"""
        self._stats["total_evaluations"] += 1
        if result.triggered:
            self._stats["total_triggered"] += 1
            for action in result.actions_taken:
                if action.type == ActionType.DENY:
                    self._stats["total_denied"] += 1
                elif action.type == ActionType.WARN:
                    self._stats["total_warned"] += 1
                elif action.type == ActionType.ALLOW:
                    self._stats["total_allowed"] += 1

        entry = result.to_dict()
        self.entries.append(entry)

        # 保持日志大小
        if len(self.entries) > self.max_entries:
            self.entries = self.entries[-self.max_entries:]

    def get_stats(self) -> Dict[str, Any]:
        return {
            **self._stats,
            "trigger_rate": (
                self._stats["total_triggered"] / self._stats["total_evaluations"] * 100
                if self._stats["total_evaluations"] > 0 else 0
            ),
            "log_entries": len(self.entries),
        }

    def get_recent(self, limit: int = 20) -> List[Dict[str, Any]]:
        """获取最近的日志条目"""
        return self.entries[-limit:]

    def filter_by_rule(self, rule_id: str) -> List[Dict[str, Any]]:
        """按规则ID过滤日志"""
        return [e for e in self.entries if e["guideline_id"] == rule_id]

    def filter_by_action(self, action_type: str) -> List[Dict[str, Any]]:
        """按动作类型过滤日志"""
        return [
            e for e in self.entries
            if any(a["type"] == action_type for a in e["actions_taken"])
        ]

    def clear(self):
        """清空日志"""
        self.entries.clear()
        self._stats = {
            "total_evaluations": 0,
            "total_triggered": 0,
            "total_denied": 0,
            "total_warned": 0,
            "total_allowed": 0,
        }

    def export_json(self, filepath: str):
        """导出日志为JSON"""
        data = {
            "stats": self.get_stats(),
            "entries": self.entries,
            "exported_at": datetime.now().isoformat(),
        }
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def export_text(self, filepath: str):
        """导出日志为文本"""
        lines = [
            f"📋 合规审计日志报告",
            f"导出时间: {datetime.now().isoformat()}",
            f"{'='*60}",
            "",
            f"📊 统计概览:",
            f"  总评估次数: {self._stats['total_evaluations']}",
            f"  触发次数: {self._stats['total_triggered']}",
            f"  允许次数: {self._stats['total_allowed']}",
            f"  警告次数: {self._stats['total_warned']}",
            f"  拒绝次数: {self._stats['total_denied']}",
            f"  触发率: {self.get_stats()['trigger_rate']:.1f}%",
            "",
            f"📝 最近日志:",
            f"{'-'*60}",
        ]

        for entry in self.get_recent(50):
            status = "✅ 触发" if entry["triggered"] else "⏭️ 未触发"
            lines.append(f"  [{entry['timestamp']}] {status} | 规则: {entry['guideline_name']}")
            if entry["triggered"] and entry["actions_taken"]:
                for action in entry["actions_taken"]:
                    lines.append(f"    → {action['type']}: {action['message']}")

        with open(filepath, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))


class GuidelineEngine:
    """规则引擎核心类"""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.guidelines: List[Guideline] = []
        self.audit_log = AuditLog()
        self.config = config or {}
        self._rule_index: Dict[str, Guideline] = {}

    def add_guideline(self, guideline: Guideline) -> bool:
        """添加规则"""
        if guideline.id in self._rule_index:
            return False
        self.guidelines.append(guideline)
        self._rule_index[guideline.id] = guideline
        return True

    def remove_guideline(self, rule_id: str) -> bool:
        """移除规则"""
        if rule_id not in self._rule_index:
            return False
        guideline = self._rule_index.pop(rule_id)
        self.guidelines.remove(guideline)
        return True

    def get_guideline(self, rule_id: str) -> Optional[Guideline]:
        """获取规则"""
        return self._rule_index.get(rule_id)

    def update_guideline(self, rule_id: str, updates: Dict[str, Any]) -> bool:
        """更新规则"""
        guideline = self.get_guideline(rule_id)
        if not guideline:
            return False

        if "name" in updates:
            guideline.name = updates["name"]
        if "description" in updates:
            guideline.description = updates["description"]
        if "priority" in updates:
            guideline.priority = Priority(updates["priority"])
        if "status" in updates:
            guideline.status = RuleStatus(updates["status"])
        if "tags" in updates:
            guideline.tags = updates["tags"]
        if "metadata" in updates:
            guideline.metadata = updates["metadata"]
        guideline.updated_at = datetime.now().isoformat()
        return True

    def load_from_yaml(self, filepath: str) -> int:
        """从YAML文件加载规则"""
        with open(filepath, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)

        if not data:
            return 0

        # 支持单规则和规则列表两种格式
        rules_data = data if isinstance(data, list) else [data]

        count = 0
        for rule_data in rules_data:
            guideline = Guideline.from_dict(rule_data)
            if self.add_guideline(guideline):
                count += 1

        return count

    def load_from_json(self, filepath: str) -> int:
        """从JSON文件加载规则"""
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)

        rules_data = data if isinstance(data, list) else [data]

        count = 0
        for rule_data in rules_data:
            guideline = Guideline.from_dict(rule_data)
            if self.add_guideline(guideline):
                count += 1

        return count

    def load_from_directory(self, directory: str) -> Tuple[int, List[str]]:
        """从目录批量加载规则（支持.yaml/.yml/.json）"""
        count = 0
        loaded_files = []
        dir_path = Path(directory)

        if not dir_path.exists():
            return 0, []

        for filepath in sorted(dir_path.iterdir()):
            if filepath.suffix in (".yaml", ".yml"):
                n = self.load_from_yaml(str(filepath))
                if n > 0:
                    count += n
                    loaded_files.append(str(filepath))
            elif filepath.suffix == ".json":
                n = self.load_from_json(str(filepath))
                if n > 0:
                    count += n
                    loaded_files.append(str(filepath))

        return count, loaded_files

    def save_to_yaml(self, filepath: str, guidelines: Optional[List[Guideline]] = None):
        """保存规则到YAML文件"""
        rules = guidelines or self.guidelines
        data = [g.to_dict() for g in rules]
        with open(filepath, "w", encoding="utf-8") as f:
            yaml.dump(data, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

    def save_to_json(self, filepath: str, guidelines: Optional[List[Guideline]] = None):
        """保存规则到JSON文件"""
        rules = guidelines or self.guidelines
        data = [g.to_dict() for g in rules]
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def evaluate(self, context: Dict[str, Any]) -> List[EvaluationResult]:
        """
        评估所有规则

        Args:
            context: 评估上下文，包含所有需要检查的字段

        Returns:
            按优先级排序的评估结果列表
        """
        results = []

        # 按优先级排序：critical > high > medium > low
        priority_order = {
            Priority.CRITICAL: 0,
            Priority.HIGH: 1,
            Priority.MEDIUM: 2,
            Priority.LOW: 3,
        }
        sorted_guidelines = sorted(
            self.guidelines,
            key=lambda g: priority_order.get(g.priority, 99)
        )

        for guideline in sorted_guidelines:
            triggered = guideline.evaluate(context)
            matched_conditions = []
            actions_taken = []

            if triggered:
                matched_conditions = [
                    c for c in guideline.conditions if c.evaluate(context)
                ]
                actions_taken = guideline.actions

            result = EvaluationResult(
                guideline=guideline,
                triggered=triggered,
                matched_conditions=matched_conditions,
                actions_taken=actions_taken,
                timestamp=datetime.now().isoformat(),
                context_snapshot=self._safe_snapshot(context),
            )
            results.append(result)
            self.audit_log.log(result)

        return results

    def evaluate_single(self, rule_id: str, context: Dict[str, Any]) -> Optional[EvaluationResult]:
        """评估单个规则"""
        guideline = self.get_guideline(rule_id)
        if not guideline:
            return None

        triggered = guideline.evaluate(context)
        matched_conditions = []
        actions_taken = []

        if triggered:
            matched_conditions = [c for c in guideline.conditions if c.evaluate(context)]
            actions_taken = guideline.actions

        result = EvaluationResult(
            guideline=guideline,
            triggered=triggered,
            matched_conditions=matched_conditions,
            actions_taken=actions_taken,
            timestamp=datetime.now().isoformat(),
            context_snapshot=self._safe_snapshot(context),
        )
        self.audit_log.log(result)
        return result

    def check_compliance(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        合规检查（便捷方法）

        返回包含合规判定、触发的规则、建议动作的综合结果
        """
        results = self.evaluate(context)
        triggered = [r for r in results if r.triggered]

        # 检查是否有拒绝动作
        denied = any(
            a.type == ActionType.DENY
            for r in triggered
            for a in r.actions_taken
        )
        warned = any(
            a.type == ActionType.WARN
            for r in triggered
            for a in r.actions_taken
        )
        requires_approval = any(
            a.type == ActionType.REQUIRE_APPROVAL
            for r in triggered
            for a in r.actions_taken
        )

        if denied:
            compliance_status = "denied"
        elif requires_approval:
            compliance_status = "pending_approval"
        elif warned:
            compliance_status = "warning"
        else:
            compliance_status = "compliant"

        return {
            "status": compliance_status,
            "is_compliant": compliance_status in ("compliant", "warning"),
            "triggered_rules": [
                {
                    "id": r.guideline.id,
                    "name": r.guideline.name,
                    "priority": r.guideline.priority.value,
                    "actions": [a.to_dict() for a in r.actions_taken],
                }
                for r in triggered
            ],
            "total_evaluated": len(results),
            "total_triggered": len(triggered),
            "timestamp": datetime.now().isoformat(),
        }

    def detect_conflicts(self) -> ConflictReport:
        """
        检测规则冲突

        检查项：
        1. 矛盾规则：相同条件下一个允许一个拒绝
        2. 冗余规则：完全相同的条件和动作
        3. 包含关系：一个规则的条件是另一个的子集
        4. 优先级倒置：低优先级的关键规则
        """
        report = ConflictReport()
        active_rules = [g for g in self.guidelines if g.status == RuleStatus.ACTIVE]

        for i in range(len(active_rules)):
            for j in range(i + 1, len(active_rules)):
                r1 = active_rules[i]
                r2 = active_rules[j]
                self._check_pair_conflict(r1, r2, report)

        return report

    def _check_pair_conflict(self, r1: Guideline, r2: Guideline, report: ConflictReport):
        """检查两个规则之间的冲突"""
        # 检查冗余
        if self._rules_are_identical(r1, r2):
            report.add_conflict(
                ConflictType.REDUNDANCY, r1, r2,
                f"规则 '{r1.name}' 和 '{r2.name}' 功能完全相同",
                severity="warning",
            )
            return

        # 检查矛盾（相同条件，相反动作）
        if self._rules_have_contradiction(r1, r2):
            report.add_conflict(
                ConflictType.CONTRADICTION, r1, r2,
                f"规则 '{r1.name}' 和 '{r2.name}' 在相似条件下给出矛盾的动作指令",
                severity="critical",
            )
            return

        # 检查包含关系
        if self._rule_subsumes(r1, r2):
            report.add_conflict(
                ConflictType.SUBSUMPTION, r1, r2,
                f"规则 '{r2.name}' 的条件是 '{r1.name}' 的子集，可能被覆盖",
                severity="warning",
            )
        elif self._rule_subsumes(r2, r1):
            report.add_conflict(
                ConflictType.SUBSUMPTION, r2, r1,
                f"规则 '{r1.name}' 的条件是 '{r2.name}' 的子集，可能被覆盖",
                severity="warning",
            )

        # 检查优先级倒置
        if self._has_priority_inversion(r1, r2):
            report.add_conflict(
                ConflictType.PRIORITY_INVERSION, r1, r2,
                f"低优先级规则 '{r2.name}' 可能影响高优先级规则 '{r1.name}' 的执行",
                severity="warning",
            )

    def _rules_are_identical(self, r1: Guideline, r2: Guideline) -> bool:
        """检查两个规则是否完全相同"""
        if set(r1.tags) != set(r2.tags):
            return False
        if len(r1.conditions) != len(r2.conditions):
            return False
        if len(r1.actions) != len(r2.actions):
            return False

        for c1, c2 in zip(r1.conditions, r2.conditions):
            if (c1.field != c2.field or c1.operator != c2.operator or
                    c1.value != c2.value):
                return False

        for a1, a2 in zip(r1.actions, r2.actions):
            if a1.type != a2.type:
                return False

        return True

    def _rules_have_contradiction(self, r1: Guideline, r2: Guideline) -> bool:
        """检查两个规则是否有矛盾"""
        # 检查是否有相似的条件字段
        fields1 = {c.field for c in r1.conditions}
        fields2 = {c.field for c in r2.conditions}
        common_fields = fields1 & fields2

        if not common_fields:
            return False

        # 检查动作是否矛盾
        action_types1 = {a.type for a in r1.actions}
        action_types2 = {a.type for a in r2.actions}

        contradictions = {
            (ActionType.ALLOW, ActionType.DENY),
            (ActionType.DENY, ActionType.ALLOW),
        }

        for at1, at2 in contradictions:
            if at1 in action_types1 and at2 in action_types2:
                # 检查共同条件的值是否可能重叠
                for c1 in r1.conditions:
                    if c1.field in common_fields:
                        for c2 in r2.conditions:
                            if c2.field == c1.field:
                                if self._conditions_overlap(c1, c2):
                                    return True
        return False

    def _conditions_overlap(self, c1: Condition, c2: Condition) -> bool:
        """检查两个条件是否有重叠的可能"""
        if c1.operator == ConditionOperator.ALWAYS or c2.operator == ConditionOperator.ALWAYS:
            return True
        if c1.value is None or c2.value is None:
            return True
        # 简单启发式：相同字段的不同值范围可能有重叠
        return True

    def _rule_subsumes(self, broader: Guideline, narrower: Guideline) -> bool:
        """检查一个规则是否包含另一个（更宽泛的条件）"""
        if len(broader.conditions) >= len(narrower.conditions):
            return False

        broader_fields = {c.field for c in broader.conditions}
        narrower_fields = {c.field for c in narrower.conditions}

        # 更宽泛的规则条件字段应该是更窄规则的子集
        if not broader_fields.issubset(narrower_fields):
            return False

        # 检查动作类型是否相似
        broader_actions = {a.type for a in broader.actions}
        narrower_actions = {a.type for a in narrower.actions}

        if not broader_actions or not narrower_actions:
            return False

        return bool(broader_actions & narrower_actions)

    def _has_priority_inversion(self, r1: Guideline, r2: Guideline) -> bool:
        """检查优先级倒置"""
        priority_rank = {
            Priority.CRITICAL: 0,
            Priority.HIGH: 1,
            Priority.MEDIUM: 2,
            Priority.LOW: 3,
        }
        return priority_rank.get(r1.priority, 99) < priority_rank.get(r2.priority, 99)

    def list_guidelines(self, status: Optional[RuleStatus] = None,
                        tag: Optional[str] = None,
                        priority: Optional[Priority] = None) -> List[Guideline]:
        """列出规则（支持过滤）"""
        result = self.guidelines
        if status:
            result = [g for g in result if g.status == status]
        if tag:
            result = [g for g in result if tag in g.tags]
        if priority:
            result = [g for g in result if g.priority == priority]
        return result

    def get_stats(self) -> Dict[str, Any]:
        """获取引擎统计信息"""
        active = [g for g in self.guidelines if g.status == RuleStatus.ACTIVE]
        by_priority = {}
        for p in Priority:
            by_priority[p.value] = len([g for g in active if g.priority == p])

        return {
            "total_rules": len(self.guidelines),
            "active_rules": len(active),
            "by_priority": by_priority,
            "audit_stats": self.audit_log.get_stats(),
        }

    def generate_audit_report(self, output_path: str, format: str = "json"):
        """生成合规审计报告"""
        report_data = {
            "engine_stats": self.get_stats(),
            "conflict_report": self.detect_conflicts().to_dict(),
            "audit_log": self.audit_log.get_stats(),
            "recent_evaluations": self.audit_log.get_recent(50),
            "generated_at": datetime.now().isoformat(),
        }

        if format == "json":
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(report_data, f, ensure_ascii=False, indent=2)
        elif format == "text":
            lines = [
                "📋 GuidelineEngine 合规审计报告",
                f"生成时间: {datetime.now().isoformat()}",
                f"{'='*60}",
                "",
                "📊 引擎统计:",
                f"  总规则数: {report_data['engine_stats']['total_rules']}",
                f"  激活规则数: {report_data['engine_stats']['active_rules']}",
                f"  按优先级分布: {report_data['engine_stats']['by_priority']}",
                "",
                "🔍 冲突检测:",
            ]
            conflict_report = report_data["conflict_report"]
            if conflict_report["total_conflicts"] == 0:
                lines.append("  ✅ 未检测到规则冲突")
            else:
                lines.append(f"  ⚠️  共检测到 {conflict_report['total_conflicts']} 个冲突")
                for c in conflict_report["conflicts"]:
                    lines.append(f"    - [{c['type']}] {c['description']}")

            lines.extend([
                "",
                "📈 审计统计:",
                f"  总评估次数: {report_data['audit_log']['total_evaluations']}",
                f"  触发次数: {report_data['audit_log']['total_triggered']}",
                f"  触发率: {report_data['audit_log']['trigger_rate']:.1f}%",
            ])

            with open(output_path, "w", encoding="utf-8") as f:
                f.write("\n".join(lines))

    def _safe_snapshot(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """安全地截取上下文快照（避免记录敏感信息）"""
        snapshot = {}
        sensitive_keys = {"password", "token", "secret", "api_key", "credit_card"}

        for key, value in context.items():
            key_lower = key.lower()
            if any(s in key_lower for s in sensitive_keys):
                snapshot[key] = "***REDACTED***"
            elif isinstance(value, (str, int, float, bool)):
                snapshot[key] = value
            elif isinstance(value, dict):
                snapshot[key] = f"<dict:{len(value)} keys>"
            elif isinstance(value, list):
                snapshot[key] = f"<list:{len(value)} items>"
            else:
                snapshot[key] = str(type(value).__name__)

        return snapshot
