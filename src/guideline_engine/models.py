"""
规则模型定义模块

定义Guideline（行为准则）、Condition（条件）、Action（动作）等核心数据结构
"""

import re
import json
from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import List, Optional, Dict, Any
from datetime import datetime


class Priority(Enum):
    """规则优先级"""
    CRITICAL = "critical"  # 关键 - 必须遵守，违反即阻止
    HIGH = "high"          # 高 - 强烈建议遵守
    MEDIUM = "medium"      # 中 - 一般性指导
    LOW = "low"            # 低 - 最佳实践建议


class RuleStatus(Enum):
    """规则状态"""
    ACTIVE = "active"      # 激活
    INACTIVE = "inactive"  # 未激活
    DEPRECATED = "deprecated"  # 已废弃


class ConditionOperator(Enum):
    """条件运算符"""
    EQUALS = "equals"
    NOT_EQUALS = "not_equals"
    CONTAINS = "contains"
    NOT_CONTAINS = "not_contains"
    MATCHES = "matches"          # 正则匹配
    GREATER_THAN = "greater_than"
    LESS_THAN = "less_than"
    IN = "in"
    NOT_IN = "not_in"
    EXISTS = "exists"
    NOT_EXISTS = "not_exists"
    ALWAYS = "always"            # 始终满足


class ActionType(Enum):
    """动作类型"""
    ALLOW = "allow"              # 允许
    DENY = "deny"                # 拒绝
    WARN = "warn"                # 警告
    LOG = "log"                  # 记录日志
    MODIFY = "modify"            # 修改（如替换敏感词）
    REQUIRE_APPROVAL = "require_approval"  # 需要审批
    RATE_LIMIT = "rate_limit"    # 速率限制


@dataclass
class Condition:
    """规则条件"""
    field: str                           # 目标字段（如 "user.role", "message.content"）
    operator: ConditionOperator          # 运算符
    value: Any = None                    # 比较值
    description: str = ""                # 条件描述（支持中文）

    def evaluate(self, context: Dict[str, Any]) -> bool:
        """评估条件是否满足"""
        if self.operator == ConditionOperator.ALWAYS:
            return True

        actual_value = self._resolve_field(context)

        if self.operator == ConditionOperator.EXISTS:
            return actual_value is not None
        if self.operator == ConditionOperator.NOT_EXISTS:
            return actual_value is None

        if actual_value is None:
            return False

        try:
            if self.operator == ConditionOperator.EQUALS:
                return str(actual_value) == str(self.value)
            elif self.operator == ConditionOperator.NOT_EQUALS:
                return str(actual_value) != str(self.value)
            elif self.operator == ConditionOperator.CONTAINS:
                return str(self.value).lower() in str(actual_value).lower()
            elif self.operator == ConditionOperator.NOT_CONTAINS:
                return str(self.value).lower() not in str(actual_value).lower()
            elif self.operator == ConditionOperator.MATCHES:
                return bool(re.search(str(self.value), str(actual_value)))
            elif self.operator == ConditionOperator.GREATER_THAN:
                return float(actual_value) > float(self.value)
            elif self.operator == ConditionOperator.LESS_THAN:
                return float(actual_value) < float(self.value)
            elif self.operator == ConditionOperator.IN:
                return str(actual_value) in [str(v) for v in self.value]
            elif self.operator == ConditionOperator.NOT_IN:
                return str(actual_value) not in [str(v) for v in self.value]
        except (ValueError, TypeError):
            return False

        return False

    def _resolve_field(self, context: Dict[str, Any]) -> Any:
        """解析嵌套字段路径，如 'user.role' -> context['user']['role']"""
        parts = self.field.split(".")
        current = context
        for part in parts:
            if isinstance(current, dict) and part in current:
                current = current[part]
            else:
                return None
        return current

    def to_dict(self) -> Dict[str, Any]:
        return {
            "field": self.field,
            "operator": self.operator.value,
            "value": self.value,
            "description": self.description,
        }


@dataclass
class Action:
    """规则动作"""
    type: ActionType                     # 动作类型
    message: str = ""                    # 动作消息（如拒绝原因）
    parameters: Dict[str, Any] = field(default_factory=dict)  # 动作参数

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.type.value,
            "message": self.message,
            "parameters": self.parameters,
        }


@dataclass
class Guideline:
    """行为准则（核心规则单元）"""
    id: str                              # 规则唯一标识
    name: str                            # 规则名称
    description: str = ""                # 规则描述（支持中文）
    priority: Priority = Priority.MEDIUM  # 优先级
    status: RuleStatus = RuleStatus.ACTIVE  # 状态
    conditions: List[Condition] = field(default_factory=list)  # 触发条件（AND关系）
    actions: List[Action] = field(default_factory=list)        # 触发动作
    tags: List[str] = field(default_factory=list)              # 标签
    created_at: str = ""
    updated_at: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)     # 元数据

    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.now().isoformat()
        if not self.updated_at:
            self.updated_at = self.created_at

    def evaluate(self, context: Dict[str, Any]) -> bool:
        """评估规则是否被触发（所有条件必须同时满足）"""
        if self.status != RuleStatus.ACTIVE:
            return False
        if not self.conditions:
            return False
        return all(cond.evaluate(context) for cond in self.conditions)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "priority": self.priority.value,
            "status": self.status.value,
            "conditions": [c.to_dict() for c in self.conditions],
            "actions": [a.to_dict() for a in self.actions],
            "tags": self.tags,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Guideline":
        """从字典创建规则"""
        conditions = []
        for c in data.get("conditions", []):
            conditions.append(Condition(
                field=c["field"],
                operator=ConditionOperator(c["operator"]),
                value=c.get("value"),
                description=c.get("description", ""),
            ))

        actions = []
        for a in data.get("actions", []):
            actions.append(Action(
                type=ActionType(a["type"]),
                message=a.get("message", ""),
                parameters=a.get("parameters", {}),
            ))

        return cls(
            id=data["id"],
            name=data["name"],
            description=data.get("description", ""),
            priority=Priority(data.get("priority", "medium")),
            status=RuleStatus(data.get("status", "active")),
            conditions=conditions,
            actions=actions,
            tags=data.get("tags", []),
            created_at=data.get("created_at", ""),
            updated_at=data.get("updated_at", ""),
            metadata=data.get("metadata", {}),
        )


@dataclass
class EvaluationResult:
    """规则评估结果"""
    guideline: Guideline
    triggered: bool
    matched_conditions: List[Condition] = field(default_factory=list)
    actions_taken: List[Action] = field(default_factory=list)
    timestamp: str = ""
    context_snapshot: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now().isoformat()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "guideline_id": self.guideline.id,
            "guideline_name": self.guideline.name,
            "triggered": self.triggered,
            "matched_conditions": [c.to_dict() for c in self.matched_conditions],
            "actions_taken": [a.to_dict() for a in self.actions_taken],
            "timestamp": self.timestamp,
            "context_snapshot": self.context_snapshot,
        }
