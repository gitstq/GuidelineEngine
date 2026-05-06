"""
GuidelineEngine - 轻量级LLM Agent行为合规规则引擎

零外部依赖，纯Python 3.8+实现
支持YAML规则定义、规则冲突检测、合规审计报告生成
"""

from .models import (
    Guideline, Condition, Action, EvaluationResult,
    Priority, RuleStatus, ConditionOperator, ActionType,
)
from .engine import GuidelineEngine, ConflictReport, AuditLog

__version__ = "1.0.0"
__all__ = [
    "GuidelineEngine",
    "Guideline",
    "Condition",
    "Action",
    "EvaluationResult",
    "ConflictReport",
    "AuditLog",
    "Priority",
    "RuleStatus",
    "ConditionOperator",
    "ActionType",
]
