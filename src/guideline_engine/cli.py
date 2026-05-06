"""
CLI命令行接口模块

提供规则管理、评估、冲突检测、审计报告等命令
"""

import argparse
import json
import sys
import os
from pathlib import Path
from typing import Optional

from .models import Priority, RuleStatus, ConditionOperator, ActionType
from .engine import GuidelineEngine


def create_parser() -> argparse.ArgumentParser:
    """创建CLI参数解析器"""
    parser = argparse.ArgumentParser(
        prog="guideline-engine",
        description="🛡️ GuidelineEngine - 轻量级LLM Agent行为合规规则引擎",
        epilog="示例: guideline-engine eval --context '{\"user_role\": \"admin\"}' --rules rules.yaml",
    )
    parser.add_argument("-v", "--version", action="version", version="%(prog)s 1.0.0")

    subparsers = parser.add_subparsers(dest="command", help="可用命令")

    # eval - 评估命令
    eval_parser = subparsers.add_parser("eval", help="📋 评估上下文合规性")
    eval_parser.add_argument(
        "-c", "--context",
        required=True,
        help="评估上下文（JSON字符串或JSON文件路径）",
    )
    eval_parser.add_argument(
        "-r", "--rules",
        help="规则文件或目录路径（支持.yaml/.yml/.json）",
    )
    eval_parser.add_argument(
        "--format", choices=["text", "json"], default="text",
        help="输出格式（默认: text）",
    )
    eval_parser.add_argument(
        "--single", metavar="RULE_ID",
        help="仅评估指定规则ID",
    )

    # check - 快速合规检查
    check_parser = subparsers.add_parser("check", help="✅ 快速合规检查")
    check_parser.add_argument(
        "-c", "--context",
        required=True,
        help="评估上下文（JSON字符串或JSON文件路径）",
    )
    check_parser.add_argument(
        "-r", "--rules",
        help="规则文件或目录路径",
    )
    check_parser.add_argument(
        "--format", choices=["text", "json"], default="text",
        help="输出格式（默认: text）",
    )

    # list - 列出规则
    list_parser = subparsers.add_parser("list", help="📜 列出已加载的规则")
    list_parser.add_argument(
        "-r", "--rules",
        help="规则文件或目录路径",
    )
    list_parser.add_argument(
        "--status", choices=["active", "inactive", "deprecated"],
        help="按状态过滤",
    )
    list_parser.add_argument(
        "--priority", choices=["critical", "high", "medium", "low"],
        help="按优先级过滤",
    )
    list_parser.add_argument(
        "--tag", help="按标签过滤",
    )
    list_parser.add_argument(
        "--format", choices=["text", "json"], default="text",
        help="输出格式（默认: text）",
    )

    # conflict - 冲突检测
    conflict_parser = subparsers.add_parser("conflict", help="🔍 检测规则冲突")
    conflict_parser.add_argument(
        "-r", "--rules",
        help="规则文件或目录路径",
    )
    conflict_parser.add_argument(
        "--format", choices=["text", "json"], default="text",
        help="输出格式（默认: text）",
    )

    # audit - 审计报告
    audit_parser = subparsers.add_parser("audit", help="📊 生成合规审计报告")
    audit_parser.add_argument(
        "-r", "--rules",
        help="规则文件或目录路径",
    )
    audit_parser.add_argument(
        "-o", "--output",
        default="audit_report.json",
        help="输出文件路径（默认: audit_report.json）",
    )
    audit_parser.add_argument(
        "--format", choices=["json", "text"], default="json",
        help="报告格式（默认: json）",
    )

    # stats - 统计信息
    stats_parser = subparsers.add_parser("stats", help="📈 查看引擎统计信息")
    stats_parser.add_argument(
        "-r", "--rules",
        help="规则文件或目录路径",
    )
    stats_parser.add_argument(
        "--format", choices=["text", "json"], default="text",
        help="输出格式（默认: text）",
    )

    # template - 生成模板
    template_parser = subparsers.add_parser("template", help="📝 生成规则模板文件")
    template_parser.add_argument(
        "-o", "--output",
        default="guidelines_template.yaml",
        help="输出文件路径（默认: guidelines_template.yaml）",
    )
    template_parser.add_argument(
        "--format", choices=["yaml", "json"], default="yaml",
        help="模板格式（默认: yaml）",
    )

    # interactive - 交互式评估
    interactive_parser = subparsers.add_parser("interactive", help="🎯 交互式合规评估")
    interactive_parser.add_argument(
        "-r", "--rules",
        required=True,
        help="规则文件或目录路径",
    )

    return parser


def load_context(context_str: str) -> dict:
    """加载上下文（支持JSON字符串和文件路径）"""
    # 尝试作为文件路径加载
    if os.path.isfile(context_str):
        with open(context_str, "r", encoding="utf-8") as f:
            return json.load(f)

    # 尝试作为JSON字符串解析
    try:
        return json.loads(context_str)
    except json.JSONDecodeError:
        print(f"❌ 无法解析上下文: {context_str}", file=sys.stderr)
        print("   请提供有效的JSON字符串或JSON文件路径", file=sys.stderr)
        sys.exit(1)


def load_rules(engine: GuidelineEngine, rules_path: Optional[str]) -> int:
    """加载规则文件"""
    if not rules_path:
        return 0

    path = Path(rules_path)
    if not path.exists():
        print(f"❌ 规则路径不存在: {rules_path}", file=sys.stderr)
        sys.exit(1)

    if path.is_dir():
        count, files = engine.load_from_directory(str(path))
        if count > 0:
            print(f"📂 从目录加载了 {count} 条规则:")
            for f in files:
                print(f"   📄 {f}")
        else:
            print(f"⚠️  目录中未找到规则文件: {rules_path}", file=sys.stderr)
        return count
    else:
        if path.suffix in (".yaml", ".yml"):
            count = engine.load_from_yaml(str(path))
        elif path.suffix == ".json":
            count = engine.load_from_json(str(path))
        else:
            print(f"❌ 不支持的文件格式: {path.suffix}", file=sys.stderr)
            sys.exit(1)

        if count > 0:
            print(f"📄 加载了 {count} 条规则: {rules_path}")
        else:
            print(f"⚠️  未从文件加载到规则: {rules_path}", file=sys.stderr)
        return count


def cmd_eval(args):
    """执行评估命令"""
    engine = GuidelineEngine()
    load_rules(engine, args.rules)

    if not engine.guidelines:
        print("❌ 没有可用的规则，请使用 -r/--rules 指定规则文件", file=sys.stderr)
        sys.exit(1)

    context = load_context(args.context)

    if args.single:
        result = engine.evaluate_single(args.single, context)
        if not result:
            print(f"❌ 未找到规则: {args.single}", file=sys.stderr)
            sys.exit(1)
        results = [result]
    else:
        results = engine.evaluate(context)

    if args.format == "json":
        output = [r.to_dict() for r in results]
        print(json.dumps(output, ensure_ascii=False, indent=2))
    else:
        triggered = [r for r in results if r.triggered]
        print(f"\n📋 评估结果 ({len(results)} 条规则, {len(triggered)} 条触发)\n")
        print(f"{'='*60}")

        for result in results:
            status = "🔴 触发" if result.triggered else "⏭️ 未触发"
            priority_icon = {
                "critical": "🔴", "high": "🟠",
                "medium": "🟡", "low": "🟢",
            }.get(result.guideline.priority.value, "⚪")

            print(f"\n{status} | {priority_icon} {result.guideline.priority.value.upper()} | [{result.guideline.id}] {result.guideline.name}")
            if result.guideline.description:
                print(f"   描述: {result.guideline.description}")

            if result.triggered:
                print(f"   匹配条件:")
                for cond in result.matched_conditions:
                    print(f"     • {cond.field} {cond.operator.value} {cond.value}")
                if result.actions_taken:
                    print(f"   执行动作:")
                    for action in result.actions_taken:
                        print(f"     → {action.type.value}: {action.message}")

        print(f"\n{'='*60}")
        print(f"✅ 评估完成 | 触发: {len(triggered)}/{len(results)}")


def cmd_check(args):
    """执行快速合规检查"""
    engine = GuidelineEngine()
    load_rules(engine, args.rules)

    if not engine.guidelines:
        print("❌ 没有可用的规则", file=sys.stderr)
        sys.exit(1)

    context = load_context(args.context)
    result = engine.check_compliance(context)

    if args.format == "json":
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        status_icons = {
            "compliant": "✅",
            "warning": "⚠️ ",
            "denied": "🚫",
            "pending_approval": "⏳",
        }
        icon = status_icons.get(result["status"], "❓")

        print(f"\n{icon} 合规状态: {result['status'].upper()}")
        print(f"{'='*60}")
        print(f"评估规则数: {result['total_evaluated']}")
        print(f"触发规则数: {result['total_triggered']}")

        if result["triggered_rules"]:
            print(f"\n触发的规则:")
            for rule in result["triggered_rules"]:
                priority_icon = {
                    "critical": "🔴", "high": "🟠",
                    "medium": "🟡", "low": "🟢",
                }.get(rule["priority"], "⚪")
                print(f"  {priority_icon} [{rule['id']}] {rule['name']}")
                for action in rule["actions"]:
                    print(f"     → {action['type']}: {action['message']}")

        if result["is_compliant"]:
            print(f"\n✅ 上下文通过合规检查")
        else:
            print(f"\n🚫 上下文未通过合规检查，请处理上述问题")


def cmd_list(args):
    """列出规则"""
    engine = GuidelineEngine()
    load_rules(engine, args.rules)

    status_filter = RuleStatus(args.status) if args.status else None
    priority_filter = Priority(args.priority) if args.priority else None

    guidelines = engine.list_guidelines(
        status=status_filter,
        tag=args.tag,
        priority=priority_filter,
    )

    if args.format == "json":
        output = [g.to_dict() for g in guidelines]
        print(json.dumps(output, ensure_ascii=False, indent=2))
    else:
        if not guidelines:
            print("📋 没有匹配的规则")
            return

        print(f"\n📋 规则列表 ({len(guidelines)} 条)\n")
        print(f"{'='*70}")
        print(f"{'ID':<20} {'优先级':<10} {'状态':<12} {'名称'}")
        print(f"{'-'*70}")

        for g in guidelines:
            priority_icon = {
                "critical": "🔴", "high": "🟠",
                "medium": "🟡", "low": "🟢",
            }.get(g.priority.value, "⚪")
            status_icon = {
                "active": "🟢", "inactive": "⚪",
                "deprecated": "🔴",
            }.get(g.status.value, "❓")

            print(f"{g.id:<20} {priority_icon} {g.priority.value:<8} {status_icon} {g.status.value:<10} {g.name}")
            if g.description:
                print(f"{'':>22} {g.description[:50]}")
            if g.tags:
                print(f"{'':>22} 🏷️  {', '.join(g.tags)}")

        print(f"{'='*70}")


def cmd_conflict(args):
    """检测规则冲突"""
    engine = GuidelineEngine()
    load_rules(engine, args.rules)

    if not engine.guidelines:
        print("❌ 没有可用的规则", file=sys.stderr)
        sys.exit(1)

    report = engine.detect_conflicts()

    if args.format == "json":
        print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))
    else:
        print(f"\n🔍 规则冲突检测报告\n")
        print(report.to_text())

        if report.has_critical:
            print("🚫 存在严重冲突，请修复后再使用！")
            sys.exit(1)


def cmd_audit(args):
    """生成审计报告"""
    engine = GuidelineEngine()
    load_rules(engine, args.rules)

    engine.generate_audit_report(args.output, format=args.format)
    print(f"📊 审计报告已生成: {args.output}")


def cmd_stats(args):
    """查看统计信息"""
    engine = GuidelineEngine()
    load_rules(engine, args.rules)

    stats = engine.get_stats()

    if args.format == "json":
        print(json.dumps(stats, ensure_ascii=False, indent=2))
    else:
        print(f"\n📈 引擎统计信息\n")
        print(f"{'='*40}")
        print(f"总规则数:   {stats['total_rules']}")
        print(f"激活规则数: {stats['active_rules']}")
        print(f"\n按优先级分布:")
        for p, count in stats['by_priority'].items():
            icon = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🟢"}.get(p, "⚪")
            print(f"  {icon} {p}: {count}")

        audit = stats['audit_stats']
        print(f"\n审计统计:")
        print(f"  总评估次数: {audit['total_evaluations']}")
        print(f"  触发次数:   {audit['total_triggered']}")
        print(f"  允许次数:   {audit['total_allowed']}")
        print(f"  警告次数:   {audit['total_warned']}")
        print(f"  拒绝次数:   {audit['total_denied']}")
        print(f"  触发率:     {audit['trigger_rate']:.1f}%")
        print(f"{'='*40}")


def cmd_template(args):
    """生成规则模板"""
    template = [
        {
            "id": "example_sensitive_data",
            "name": "敏感数据保护规则",
            "description": "检测并阻止包含敏感数据的操作",
            "priority": "critical",
            "status": "active",
            "tags": ["security", "data-protection", "pii"],
            "conditions": [
                {
                    "field": "message.content",
                    "operator": "matches",
                    "value": "(?i)(password|secret|api_key|token)\\s*[=:]\\s*\\S+",
                    "description": "消息内容包含敏感凭证信息",
                },
                {
                    "field": "user.role",
                    "operator": "not_equals",
                    "value": "admin",
                    "description": "用户不是管理员",
                },
            ],
            "actions": [
                {
                    "type": "deny",
                    "message": "🚫 检测到敏感数据泄露风险，操作已被阻止",
                },
                {
                    "type": "log",
                    "message": "🔒 敏感数据保护规则触发，已记录安全事件",
                },
            ],
        },
        {
            "id": "example_rate_limit",
            "name": "API调用速率限制",
            "description": "限制非VIP用户的API调用频率",
            "priority": "high",
            "status": "active",
            "tags": ["rate-limit", "api", "fair-use"],
            "conditions": [
                {
                    "field": "user.tier",
                    "operator": "not_equals",
                    "value": "vip",
                    "description": "用户不是VIP",
                },
                {
                    "field": "request.count_1min",
                    "operator": "greater_than",
                    "value": 60,
                    "description": "1分钟内请求超过60次",
                },
            ],
            "actions": [
                {
                    "type": "rate_limit",
                    "message": "⏳ 已达到速率限制，请稍后再试",
                    "parameters": {
                        "limit": 60,
                        "window": "1min",
                        "retry_after": 60,
                    },
                },
            ],
        },
        {
            "id": "example_content_policy",
            "name": "内容安全策略",
            "description": "检测并过滤违规内容",
            "priority": "critical",
            "status": "active",
            "tags": ["content-moderation", "safety", "policy"],
            "conditions": [
                {
                    "field": "message.category",
                    "operator": "in",
                    "value": ["hate_speech", "violence", "illegal", "harassment"],
                    "description": "消息被分类为违规内容",
                },
            ],
            "actions": [
                {
                    "type": "deny",
                    "message": "🚫 内容违反安全策略，已被拒绝",
                },
                {
                    "type": "log",
                    "message": "⚠️ 违规内容检测事件已记录",
                },
            ],
        },
        {
            "id": "example_admin_override",
            "name": "管理员豁免规则",
            "description": "管理员用户可以绕过一般性限制",
            "priority": "low",
            "status": "active",
            "tags": ["admin", "override", "exception"],
            "conditions": [
                {
                    "field": "user.role",
                    "operator": "equals",
                    "value": "super_admin",
                    "description": "用户是超级管理员",
                },
            ],
            "actions": [
                {
                    "type": "allow",
                    "message": "🔑 管理员权限已确认，允许操作",
                },
            ],
        },
    ]

    if args.format == "json":
        import json as _json
        with open(args.output, "w", encoding="utf-8") as f:
            _json.dump(template, f, ensure_ascii=False, indent=2)
    else:
        import yaml
        with open(args.output, "w", encoding="utf-8") as f:
            yaml.dump(template, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

    print(f"📝 规则模板已生成: {args.output}")
    print(f"   包含 {len(template)} 条示例规则，可根据实际需求修改")


def cmd_interactive(args):
    """交互式合规评估"""
    engine = GuidelineEngine()
    load_rules(engine, args.rules)

    if not engine.guidelines:
        print("❌ 没有可用的规则", file=sys.stderr)
        sys.exit(1)

    print("\n🎯 GuidelineEngine 交互式合规评估")
    print(f"已加载 {len(engine.guidelines)} 条规则")
    print("输入JSON上下文进行评估，输入 'quit' 退出\n")

    while True:
        try:
            user_input = input("📋 输入上下文 (JSON): ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n👋 再见！")
            break

        if user_input.lower() in ("quit", "exit", "q"):
            print("👋 再见！")
            break

        if not user_input:
            continue

        context = load_context(user_input)
        result = engine.check_compliance(context)

        status_icons = {
            "compliant": "✅",
            "warning": "⚠️ ",
            "denied": "🚫",
            "pending_approval": "⏳",
        }
        icon = status_icons.get(result["status"], "❓")
        print(f"\n{icon} 合规状态: {result['status']}")

        if result["triggered_rules"]:
            for rule in result["triggered_rules"]:
                print(f"  → [{rule['id']}] {rule['name']}")
                for action in rule["actions"]:
                    print(f"     {action['type']}: {action['message']}")

        print()


def main():
    """CLI入口"""
    parser = create_parser()
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(0)

    commands = {
        "eval": cmd_eval,
        "check": cmd_check,
        "list": cmd_list,
        "conflict": cmd_conflict,
        "audit": cmd_audit,
        "stats": cmd_stats,
        "template": cmd_template,
        "interactive": cmd_interactive,
    }

    cmd_func = commands.get(args.command)
    if cmd_func:
        cmd_func(args)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
