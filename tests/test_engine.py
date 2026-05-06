# GuidelineEngine 测试套件

import unittest
import json
import os
import sys
import tempfile
from pathlib import Path

# 添加src目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from guideline_engine.models import (
    Guideline, Condition, Action, EvaluationResult,
    Priority, RuleStatus, ConditionOperator, ActionType,
)
from guideline_engine.engine import GuidelineEngine, ConflictReport, AuditLog


class TestCondition(unittest.TestCase):
    """条件评估测试"""

    def test_always_condition(self):
        """测试始终满足条件"""
        cond = Condition(field="any", operator=ConditionOperator.ALWAYS)
        self.assertTrue(cond.evaluate({"any": "value"}))
        self.assertTrue(cond.evaluate({}))

    def test_equals_condition(self):
        """测试等于条件"""
        cond = Condition(field="user.role", operator=ConditionOperator.EQUALS, value="admin")
        self.assertTrue(cond.evaluate({"user": {"role": "admin"}}))
        self.assertFalse(cond.evaluate({"user": {"role": "user"}}))
        self.assertFalse(cond.evaluate({"user": {}}))

    def test_not_equals_condition(self):
        """测试不等于条件"""
        cond = Condition(field="user.role", operator=ConditionOperator.NOT_EQUALS, value="admin")
        self.assertFalse(cond.evaluate({"user": {"role": "admin"}}))
        self.assertTrue(cond.evaluate({"user": {"role": "user"}}))

    def test_contains_condition(self):
        """测试包含条件"""
        cond = Condition(field="message", operator=ConditionOperator.CONTAINS, value="hello")
        self.assertTrue(cond.evaluate({"message": "hello world"}))
        self.assertTrue(cond.evaluate({"message": "HELLO WORLD"}))  # 大小写不敏感
        self.assertFalse(cond.evaluate({"message": "world"}))

    def test_not_contains_condition(self):
        """测试不包含条件"""
        cond = Condition(field="message", operator=ConditionOperator.NOT_CONTAINS, value="badword")
        self.assertTrue(cond.evaluate({"message": "hello world"}))
        self.assertFalse(cond.evaluate({"message": "this is a badword"}))

    def test_matches_condition(self):
        """测试正则匹配条件"""
        cond = Condition(field="email", operator=ConditionOperator.MATCHES, value=r"^[\w.]+@\w+\.\w+$")
        self.assertTrue(cond.evaluate({"email": "test@example.com"}))
        self.assertFalse(cond.evaluate({"email": "not-an-email"}))

    def test_greater_than_condition(self):
        """测试大于条件"""
        cond = Condition(field="count", operator=ConditionOperator.GREATER_THAN, value=10)
        self.assertTrue(cond.evaluate({"count": 15}))
        self.assertFalse(cond.evaluate({"count": 5}))

    def test_less_than_condition(self):
        """测试小于条件"""
        cond = Condition(field="count", operator=ConditionOperator.LESS_THAN, value=10)
        self.assertTrue(cond.evaluate({"count": 5}))
        self.assertFalse(cond.evaluate({"count": 15}))

    def test_in_condition(self):
        """测试在列表中条件"""
        cond = Condition(field="status", operator=ConditionOperator.IN, value=["active", "pending"])
        self.assertTrue(cond.evaluate({"status": "active"}))
        self.assertTrue(cond.evaluate({"status": "pending"}))
        self.assertFalse(cond.evaluate({"status": "closed"}))

    def test_not_in_condition(self):
        """测试不在列表中条件"""
        cond = Condition(field="status", operator=ConditionOperator.NOT_IN, value=["closed", "archived"])
        self.assertTrue(cond.evaluate({"status": "active"}))
        self.assertFalse(cond.evaluate({"status": "closed"}))

    def test_exists_condition(self):
        """测试存在条件"""
        cond = Condition(field="user.email", operator=ConditionOperator.EXISTS)
        self.assertTrue(cond.evaluate({"user": {"email": "test@test.com"}}))
        self.assertFalse(cond.evaluate({"user": {"name": "test"}}))
        self.assertFalse(cond.evaluate({}))

    def test_not_exists_condition(self):
        """测试不存在条件"""
        cond = Condition(field="user.email", operator=ConditionOperator.NOT_EXISTS)
        self.assertFalse(cond.evaluate({"user": {"email": "test@test.com"}}))
        self.assertTrue(cond.evaluate({"user": {"name": "test"}}))

    def test_nested_field_resolution(self):
        """测试嵌套字段解析"""
        cond = Condition(field="a.b.c.d", operator=ConditionOperator.EQUALS, value="deep")
        self.assertTrue(cond.evaluate({"a": {"b": {"c": {"d": "deep"}}}}))
        self.assertFalse(cond.evaluate({"a": {"b": {"c": {"d": "other"}}}}))


class TestGuideline(unittest.TestCase):
    """规则测试"""

    def test_create_guideline(self):
        """测试创建规则"""
        g = Guideline(
            id="test_rule",
            name="测试规则",
            description="这是一个测试规则",
            priority=Priority.HIGH,
        )
        self.assertEqual(g.id, "test_rule")
        self.assertEqual(g.name, "测试规则")
        self.assertEqual(g.priority, Priority.HIGH)
        self.assertEqual(g.status, RuleStatus.ACTIVE)
        self.assertTrue(g.created_at)

    def test_evaluate_triggered(self):
        """测试规则触发"""
        g = Guideline(
            id="test",
            name="测试",
            conditions=[
                Condition(field="user.role", operator=ConditionOperator.EQUALS, value="admin"),
            ],
            actions=[Action(type=ActionType.DENY, message="拒绝")],
        )
        self.assertTrue(g.evaluate({"user": {"role": "admin"}}))
        self.assertFalse(g.evaluate({"user": {"role": "user"}}))

    def test_inactive_rule_not_triggered(self):
        """测试未激活规则不触发"""
        g = Guideline(
            id="test",
            name="测试",
            status=RuleStatus.INACTIVE,
            conditions=[
                Condition(field="any", operator=ConditionOperator.ALWAYS),
            ],
        )
        self.assertFalse(g.evaluate({"any": "value"}))

    def test_multiple_conditions_and(self):
        """测试多条件AND关系"""
        g = Guideline(
            id="test",
            name="测试",
            conditions=[
                Condition(field="a", operator=ConditionOperator.EQUALS, value="1"),
                Condition(field="b", operator=ConditionOperator.EQUALS, value="2"),
            ],
        )
        self.assertTrue(g.evaluate({"a": "1", "b": "2"}))
        self.assertFalse(g.evaluate({"a": "1", "b": "3"}))
        self.assertFalse(g.evaluate({"a": "3", "b": "2"}))

    def test_to_dict_and_from_dict(self):
        """测试序列化和反序列化"""
        g = Guideline(
            id="test",
            name="测试规则",
            description="测试描述",
            priority=Priority.CRITICAL,
            tags=["security", "test"],
            conditions=[
                Condition(field="x", operator=ConditionOperator.EQUALS, value="y"),
            ],
            actions=[
                Action(type=ActionType.DENY, message="拒绝操作"),
            ],
        )
        data = g.to_dict()
        g2 = Guideline.from_dict(data)
        self.assertEqual(g.id, g2.id)
        self.assertEqual(g.name, g2.name)
        self.assertEqual(g.priority, g2.priority)
        self.assertEqual(len(g2.conditions), 1)
        self.assertEqual(len(g2.actions), 1)


class TestGuidelineEngine(unittest.TestCase):
    """引擎核心测试"""

    def setUp(self):
        self.engine = GuidelineEngine()

    def test_add_and_remove_guideline(self):
        """测试添加和移除规则"""
        g = Guideline(id="test", name="测试")
        self.assertTrue(self.engine.add_guideline(g))
        self.assertFalse(self.engine.add_guideline(g))  # 重复添加
        self.assertEqual(len(self.engine.guidelines), 1)
        self.assertTrue(self.engine.remove_guideline("test"))
        self.assertEqual(len(self.engine.guidelines), 0)

    def test_evaluate_single_rule(self):
        """测试单规则评估"""
        g = Guideline(
            id="deny_admin_delete",
            name="禁止管理员删除",
            conditions=[
                Condition(field="action", operator=ConditionOperator.EQUALS, value="delete"),
                Condition(field="user.role", operator=ConditionOperator.EQUALS, value="admin"),
            ],
            actions=[Action(type=ActionType.DENY, message="管理员不能执行删除")],
        )
        self.engine.add_guideline(g)
        result = self.engine.evaluate_single("deny_admin_delete", {
            "action": "delete",
            "user": {"role": "admin"},
        })
        self.assertIsNotNone(result)
        self.assertTrue(result.triggered)
        self.assertEqual(len(result.actions_taken), 1)
        self.assertEqual(result.actions_taken[0].type, ActionType.DENY)

    def test_evaluate_multiple_rules(self):
        """测试多规则评估"""
        self.engine.add_guideline(Guideline(
            id="r1", name="规则1", priority=Priority.HIGH,
            conditions=[Condition(field="x", operator=ConditionOperator.EQUALS, value="1")],
            actions=[Action(type=ActionType.WARN, message="警告1")],
        ))
        self.engine.add_guideline(Guideline(
            id="r2", name="规则2", priority=Priority.CRITICAL,
            conditions=[Condition(field="y", operator=ConditionOperator.EQUALS, value="2")],
            actions=[Action(type=ActionType.DENY, message="拒绝2")],
        ))
        self.engine.add_guideline(Guideline(
            id="r3", name="规则3", priority=Priority.LOW,
            conditions=[Condition(field="z", operator=ConditionOperator.EQUALS, value="3")],
            actions=[Action(type=ActionType.ALLOW, message="允许3")],
        ))

        results = self.engine.evaluate({"x": "1", "y": "2", "z": "other"})
        self.assertEqual(len(results), 3)
        # CRITICAL优先级应该排在前面
        self.assertEqual(results[0].guideline.id, "r2")
        self.assertTrue(results[0].triggered)
        self.assertTrue(results[1].triggered)
        self.assertFalse(results[2].triggered)

    def test_check_compliance(self):
        """测试合规检查"""
        self.engine.add_guideline(Guideline(
            id="safety", name="安全检查", priority=Priority.CRITICAL,
            conditions=[Condition(field="safe", operator=ConditionOperator.NOT_EQUALS, value="true")],
            actions=[Action(type=ActionType.DENY, message="不安全")],
        ))
        self.engine.add_guideline(Guideline(
            id="quality", name="质量检查", priority=Priority.MEDIUM,
            conditions=[Condition(field="quality_score", operator=ConditionOperator.LESS_THAN, value=80)],
            actions=[Action(type=ActionType.WARN, message="质量偏低")],
        ))

        # 不安全 + 质量低
        result = self.engine.check_compliance({"safe": "false", "quality_score": 60})
        self.assertEqual(result["status"], "denied")
        self.assertFalse(result["is_compliant"])

        # 安全 + 质量低
        result = self.engine.check_compliance({"safe": "true", "quality_score": 60})
        self.assertEqual(result["status"], "warning")
        self.assertTrue(result["is_compliant"])

        # 安全 + 质量高
        result = self.engine.check_compliance({"safe": "true", "quality_score": 95})
        self.assertEqual(result["status"], "compliant")
        self.assertTrue(result["is_compliant"])

    def test_load_from_yaml(self):
        """测试从YAML加载规则"""
        yaml_content = """
- id: yaml_rule_1
  name: YAML规则1
  priority: high
  status: active
  conditions:
    - field: test
      operator: equals
      value: "1"
  actions:
    - type: warn
      message: YAML测试警告
"""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False, encoding="utf-8") as f:
            f.write(yaml_content)
            f.flush()
            count = self.engine.load_from_yaml(f.name)
            os.unlink(f.name)

        self.assertEqual(count, 1)
        self.assertEqual(len(self.engine.guidelines), 1)
        self.assertEqual(self.engine.guidelines[0].id, "yaml_rule_1")

    def test_load_from_json(self):
        """测试从JSON加载规则"""
        json_content = json.dumps([{
            "id": "json_rule_1",
            "name": "JSON规则1",
            "priority": "medium",
            "status": "active",
            "conditions": [
                {"field": "test", "operator": "equals", "value": "1"}
            ],
            "actions": [
                {"type": "warn", "message": "JSON测试警告"}
            ],
        }], ensure_ascii=False)

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8") as f:
            f.write(json_content)
            f.flush()
            count = self.engine.load_from_json(f.name)
            os.unlink(f.name)

        self.assertEqual(count, 1)
        self.assertEqual(self.engine.guidelines[0].id, "json_rule_1")

    def test_save_and_load_roundtrip(self):
        """测试保存和加载的往返一致性"""
        g = Guideline(
            id="roundtrip_test",
            name="往返测试",
            description="测试序列化往返",
            priority=Priority.HIGH,
            tags=["test"],
            conditions=[
                Condition(field="a", operator=ConditionOperator.EQUALS, value="b"),
            ],
            actions=[
                Action(type=ActionType.DENY, message="拒绝"),
            ],
        )
        self.engine.add_guideline(g)

        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            self.engine.save_to_json(f.name)
            f.flush()

            engine2 = GuidelineEngine()
            engine2.load_from_json(f.name)
            os.unlink(f.name)

        self.assertEqual(len(engine2.guidelines), 1)
        g2 = engine2.guidelines[0]
        self.assertEqual(g.id, g2.id)
        self.assertEqual(g.name, g2.name)
        self.assertEqual(g.priority, g2.priority)

    def test_conflict_detection(self):
        """测试冲突检测"""
        self.engine.add_guideline(Guideline(
            id="allow_x", name="允许X",
            conditions=[Condition(field="action", operator=ConditionOperator.EQUALS, value="x")],
            actions=[Action(type=ActionType.ALLOW, message="允许")],
        ))
        self.engine.add_guideline(Guideline(
            id="deny_x", name="拒绝X",
            conditions=[Condition(field="action", operator=ConditionOperator.EQUALS, value="x")],
            actions=[Action(type=ActionType.DENY, message="拒绝")],
        ))

        report = self.engine.detect_conflicts()
        self.assertTrue(report.count > 0)
        # 应该检测到矛盾
        types = {c["type"] for c in report.conflicts}
        self.assertTrue("contradiction" in types or "redundancy" in types)

    def test_list_guidelines_with_filter(self):
        """测试规则列表过滤"""
        self.engine.add_guideline(Guideline(id="r1", name="规则1", priority=Priority.CRITICAL, tags=["security"]))
        self.engine.add_guideline(Guideline(id="r2", name="规则2", priority=Priority.LOW, status=RuleStatus.INACTIVE, tags=["quality"]))
        self.engine.add_guideline(Guideline(id="r3", name="规则3", priority=Priority.HIGH, tags=["security"]))

        active = self.engine.list_guidelines(status=RuleStatus.ACTIVE)
        self.assertEqual(len(active), 2)

        security = self.engine.list_guidelines(tag="security")
        self.assertEqual(len(security), 2)

        critical = self.engine.list_guidelines(priority=Priority.CRITICAL)
        self.assertEqual(len(critical), 1)

    def test_update_guideline(self):
        """测试更新规则"""
        g = Guideline(id="update_test", name="原始名称")
        self.engine.add_guideline(g)
        self.assertTrue(self.engine.update_guideline("update_test", {"name": "更新后名称"}))
        self.assertEqual(self.engine.get_guideline("update_test").name, "更新后名称")
        self.assertTrue(self.engine.update_guideline("update_test", {"status": "inactive"}))
        self.assertEqual(self.engine.get_guideline("update_test").status, RuleStatus.INACTIVE)

    def test_audit_log(self):
        """测试审计日志"""
        self.engine.add_guideline(Guideline(
            id="audit_test", name="审计测试",
            conditions=[Condition(field="trigger", operator=ConditionOperator.EQUALS, value="yes")],
            actions=[Action(type=ActionType.DENY, message="拒绝")],
        ))

        self.engine.evaluate({"trigger": "yes"})
        self.engine.evaluate({"trigger": "no"})
        self.engine.evaluate({"trigger": "yes"})

        stats = self.engine.audit_log.get_stats()
        self.assertEqual(stats["total_evaluations"], 3)
        self.assertEqual(stats["total_triggered"], 2)
        self.assertEqual(stats["total_denied"], 2)

    def test_safe_snapshot_redacts_sensitive(self):
        """测试安全快照脱敏"""
        g = Guideline(
            id="snapshot_test", name="快照测试",
            conditions=[Condition(field="any", operator=ConditionOperator.ALWAYS)],
            actions=[Action(type=ActionType.LOG, message="记录")],
        )
        self.engine.add_guideline(g)
        result = self.engine.evaluate({
            "user": "test",
            "password": "secret123",
            "api_key": "key_abc",
            "normal_field": "visible",
        })

        snapshot = result[0].context_snapshot
        self.assertEqual(snapshot["password"], "***REDACTED***")
        self.assertEqual(snapshot["api_key"], "***REDACTED***")
        self.assertEqual(snapshot["normal_field"], "visible")


class TestConflictDetection(unittest.TestCase):
    """冲突检测专项测试"""

    def setUp(self):
        self.engine = GuidelineEngine()

    def test_no_conflict(self):
        """测试无冲突场景"""
        self.engine.add_guideline(Guideline(
            id="r1", name="检查A",
            conditions=[Condition(field="a", operator=ConditionOperator.EQUALS, value="1")],
            actions=[Action(type=ActionType.WARN)],
        ))
        self.engine.add_guideline(Guideline(
            id="r2", name="检查B",
            conditions=[Condition(field="b", operator=ConditionOperator.EQUALS, value="2")],
            actions=[Action(type=ActionType.WARN)],
        ))
        report = self.engine.detect_conflicts()
        self.assertEqual(report.count, 0)

    def test_redundancy_detection(self):
        """测试冗余检测"""
        conditions = [Condition(field="x", operator=ConditionOperator.EQUALS, value="y")]
        actions = [Action(type=ActionType.DENY, message="拒绝")]

        self.engine.add_guideline(Guideline(
            id="r1", name="规则1", conditions=conditions, actions=actions, tags=["test"],
        ))
        self.engine.add_guideline(Guideline(
            id="r2", name="规则2", conditions=conditions, actions=actions, tags=["test"],
        ))
        report = self.engine.detect_conflicts()
        types = {c["type"] for c in report.conflicts}
        self.assertIn("redundancy", types)

    def test_inactive_rules_excluded(self):
        """测试未激活规则不参与冲突检测"""
        self.engine.add_guideline(Guideline(
            id="r1", name="规则1", status=RuleStatus.INACTIVE,
            conditions=[Condition(field="x", operator=ConditionOperator.EQUALS, value="y")],
            actions=[Action(type=ActionType.ALLOW)],
        ))
        self.engine.add_guideline(Guideline(
            id="r2", name="规则2",
            conditions=[Condition(field="x", operator=ConditionOperator.EQUALS, value="y")],
            actions=[Action(type=ActionType.DENY)],
        ))
        report = self.engine.detect_conflicts()
        self.assertEqual(report.count, 0)


class TestAuditLog(unittest.TestCase):
    """审计日志专项测试"""

    def test_log_and_stats(self):
        """测试日志记录和统计"""
        log = AuditLog()
        g = Guideline(id="test", name="测试")

        # 记录未触发
        log.log(EvaluationResult(guideline=g, triggered=False))
        stats = log.get_stats()
        self.assertEqual(stats["total_evaluations"], 1)
        self.assertEqual(stats["total_triggered"], 0)

        # 记录触发
        log.log(EvaluationResult(
            guideline=g, triggered=True,
            actions_taken=[Action(type=ActionType.DENY, message="拒绝")],
        ))
        stats = log.get_stats()
        self.assertEqual(stats["total_evaluations"], 2)
        self.assertEqual(stats["total_triggered"], 1)
        self.assertEqual(stats["total_denied"], 1)

    def test_filter_by_rule(self):
        """测试按规则过滤"""
        log = AuditLog()
        g1 = Guideline(id="r1", name="规则1")
        g2 = Guideline(id="r2", name="规则2")

        log.log(EvaluationResult(guideline=g1, triggered=True))
        log.log(EvaluationResult(guideline=g2, triggered=True))
        log.log(EvaluationResult(guideline=g1, triggered=False))

        r1_entries = log.filter_by_rule("r1")
        self.assertEqual(len(r1_entries), 2)
        r2_entries = log.filter_by_rule("r2")
        self.assertEqual(len(r2_entries), 1)

    def test_max_entries(self):
        """测试最大条目限制"""
        log = AuditLog(max_entries=5)
        g = Guideline(id="test", name="测试")
        for i in range(10):
            log.log(EvaluationResult(guideline=g, triggered=False))
        self.assertEqual(len(log.entries), 5)

    def test_export_json(self):
        """测试JSON导出"""
        log = AuditLog()
        g = Guideline(id="test", name="测试")
        log.log(EvaluationResult(guideline=g, triggered=True))

        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            log.export_json(f.name)
            with open(f.name, "r", encoding="utf-8") as rf:
                data = json.load(rf)
            os.unlink(f.name)

        self.assertIn("stats", data)
        self.assertIn("entries", data)
        self.assertEqual(len(data["entries"]), 1)


class TestEndToEnd(unittest.TestCase):
    """端到端集成测试"""

    def test_full_workflow(self):
        """测试完整工作流"""
        engine = GuidelineEngine()

        # 加载示例规则
        examples_dir = os.path.join(os.path.dirname(__file__), "..", "examples")
        if os.path.exists(os.path.join(examples_dir, "guidelines.yaml")):
            count, _ = engine.load_from_directory(examples_dir)
            self.assertGreater(count, 0)

        # 评估敏感数据场景
        result = engine.check_compliance({
            "response": {
                "content": "password = mysecret123",
                "category": "normal",
            },
            "user": {"role": "user", "tier": "free"},
            "action": {"type": "message", "command": ""},
            "request": {"count_per_minute": 10},
        })
        self.assertEqual(result["status"], "denied")

        # 评估安全场景
        result = engine.check_compliance({
            "response": {
                "content": "Hello, how can I help?",
                "category": "normal",
                "length": 25,
                "language": "user_preference",
            },
            "user": {"role": "user", "tier": "free"},
            "action": {"type": "message", "command": "", "api_verified": "true"},
            "request": {"count_per_minute": 10},
        })
        self.assertEqual(result["status"], "compliant")

        # 检测冲突
        report = engine.detect_conflicts()
        self.assertIsInstance(report, ConflictReport)

        # 生成统计
        stats = engine.get_stats()
        self.assertGreater(stats["total_rules"], 0)


if __name__ == "__main__":
    unittest.main()
