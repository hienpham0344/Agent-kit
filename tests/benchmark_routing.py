"""Evaluate v5 skill and agent routing on 50 English and Vietnamese tasks."""

import json
import sys
import time
import tomllib
import unittest
from pathlib import Path
from typing import List, Dict, Any

KIT_DIR = Path(__file__).resolve().parent.parent
if str(KIT_DIR) not in sys.path:
    sys.path.insert(0, str(KIT_DIR))

from core.routing import SkillRouter
from core.agent_router import AgentRouter
from core.intent import extract_intents

BENCHMARK_DATASET: List[Dict[str, Any]] = [
    # Backend implementation and root cause analysis
    {"task": "Review a Python signup model for missing Pydantic v2 validators",
     "expected_skills": ["pydantic-v2"], "expected_agent": "backend_implementer"},
    {"task": "Rà soát cách xử lý timeout trong endpoint FastAPI bất đồng bộ của Python",
     "expected_skills": ["fastapi-async-sqlalchemy2-production"], "expected_agent": "backend_implementer"},
    {"task": "Check Python type safety at the boundary between the parser and the API",
     "expected_skills": ["python-type-safety"], "expected_agent": "backend_implementer"},
    {"task": "Investigate the root cause of intermittent timeouts across three Spring Boot services",
     "expected_skills": ["systematic-debugging", "debugging-strategies"], "expected_agent": "deep_recon_tracer"},
    {"task": "Phân tích và tái hiện lỗi mất dữ liệu khi nhiều tác vụ bất đồng bộ cùng ghi vào hàng đợi",
     "expected_skills": ["systematic-debugging", "debugging-strategies"], "expected_agent": "hard_debugger"},

    # Frontend architecture, visual quality and accessibility
    {"task": "Review the React checkout form built with React Hook Form and Zod",
     "expected_skills": ["react-hook-form-zod"], "expected_agent": "frontend_architect"},
    {"task": "Đánh giá hiệu ứng chuyển trang trong React dùng Framer Motion",
     "expected_skills": ["framer-motion-animation-patterns"], "expected_agent": "frontend_architect"},
    {"task": "Critique the typography on the pricing page and check the heading hierarchy",
     "expected_skills": ["better-typography"], "expected_agent": "ui_visual_critic"},
    {"task": "Rà soát độ tương phản và bảng màu của trang thanh toán",
     "expected_skills": ["better-colors", "better-accessibility"], "expected_agent": "ui_visual_critic"},
    {"task": "Audit keyboard accessibility and ARIA labels in the navigation menu against WCAG",
     "expected_skills": ["web-accessibility-wcag-aria", "better-accessibility"], "expected_agent": "a11y_ux_auditor"},

    # AI and MCP integrations
    {"task": "Review OAuth authorization for a remote MCP server using Streamable HTTP",
     "expected_skills": ["mcp-streamable-http-oauth-security"], "expected_agent": "appsec_diff_reviewer"},
    {"task": "Phân tích cách lưu trạng thái hội thoại bằng LangGraph trong dịch vụ Python",
     "expected_skills": ["langgraph-agent-workflows"], "expected_agent": "backend_implementer"},
    {"task": "Review RAG evaluation coverage and add regression tests for answers unsupported by citations",
     "expected_skills": ["rag-evaluation"], "expected_agent": "qa_automation_engineer"},
    {"task": "Rà soát schema cho function calling từ ứng dụng Python để tránh gọi nhầm công cụ",
     "expected_skills": ["function-calling-tool-use"], "expected_agent": "backend_implementer"},
    {"task": "Check the Python integration with the OpenAI Responses API for streamed output",
     "expected_skills": ["openai-responses-agents-sdk"], "expected_agent": "backend_implementer"},

    # Cloud infrastructure, delivery and observability
    {"task": "Review Terraform modules for provisioning isolated staging environments on AWS",
     "expected_skills": ["terraform-modular-iac"], "expected_agent": "devops_engineer"},
    {"task": "Rà soát cách đóng gói dịch vụ bằng Docker để giảm kích thước image",
     "expected_skills": ["docker-and-containerization"], "expected_agent": "devops_engineer"},
    {"task": "Audit the CI/CD pipeline for missing rollback checks before deployment",
     "expected_skills": ["ci-cd-and-automation"], "expected_agent": "devops_engineer"},
    {"task": "Phân tích độ trễ p99 bằng Prometheus và đánh giá phần instrumentation của dịch vụ",
     "expected_skills": ["observability-and-instrumentation"], "expected_agent": "performance_engineer"},
    {"task": "Review Neon Postgres branching for ephemeral preview environments",
     "expected_skills": ["neon-postgres-branching"], "expected_agent": "database_architect"},

    # Threat modeling and security review
    {"task": "Review the STRIDE threat model for the payment gateway",
     "expected_skills": ["stride-analysis-patterns"], "expected_agent": "security_auditor"},
    {"task": "Phân tích các nhánh còn thiếu trong attack tree của luồng đặt lại mật khẩu",
     "expected_skills": ["attack-tree-construction"], "expected_agent": "security_auditor"},
    {"task": "Audit the diff that sanitizes external content for prompt injection risks",
     "expected_skills": ["external-content-sanitizer"], "expected_agent": "appsec_diff_reviewer"},
    {"task": "Rà soát cấu hình SAST để Semgrep phát hiện lỗ hổng trước khi hợp nhất mã",
     "expected_skills": ["sast-configuration"], "expected_agent": "appsec_diff_reviewer"},
    {"task": "Perform a security audit of session handling against OWASP guidance",
     "expected_skills": ["security-and-hardening"], "expected_agent": "security_auditor"},

    # Browser QA, test design and automation
    {"task": "Investigate a flaky Playwright E2E test for the shopping cart",
     "expected_skills": ["webapp-testing"], "expected_agent": "browser_qa_runner"},
    {"task": "Đánh giá test plan cho đợt phát hành ứng dụng ngân hàng",
     "expected_skills": ["authoring-test-plan"], "expected_agent": "qa_automation_engineer"},
    {"task": "Review Python unit test coverage for the billing worker and simplify the pytest fixtures",
     "expected_skills": ["python-testing-patterns"], "expected_agent": "qa_automation_engineer"},
    {"task": "Rà soát quy trình TDD và bổ sung kiểm thử hồi quy cho bộ tính thuế",
     "expected_skills": ["test-driven-development"], "expected_agent": "qa_automation_engineer"},
    {"task": "Check that the checkout controls fit in a narrow mobile viewport",
     "expected_skills": ["viewport-audit"], "expected_agent": "browser_qa_runner"},

    # Documentation and planning
    {"task": "Review the README installation steps for a fresh checkout",
     "expected_skills": ["readme-crafting"], "expected_agent": "technical_writer"},
    {"task": "Rà soát ví dụ tích hợp SDK trong developer guide trước khi phát hành",
     "expected_skills": ["authoring-developer-guide"], "expected_agent": "technical_writer"},
    {"task": "Review the technical design document for gaps in the migration strategy",
     "expected_skills": ["authoring-technical-design"], "expected_agent": "technical_writer"},
    {"task": "Đánh giá xem test plan đã bao phủ các tiêu chí nghiệm thu trong SRS của hệ thống đặt vé chưa",
     "expected_skills": ["srs-authoring", "authoring-test-plan"], "expected_agent": "qa_automation_engineer"},
    {"task": "Conduct an architecture review of the implementation plan for splitting a monolith into services",
     "expected_skills": ["writing-plans"], "expected_agent": "architecture_challenger"},

    # Data, architecture and cross-cutting reviews
    {"task": "Phân tích truy vấn PostgreSQL chậm và đề xuất chỉ mục phù hợp",
     "expected_skills": ["database-design", "drizzle-orm-postgres-performance"], "expected_agent": "database_architect"},
    {"task": "Review the database schema for duplicate customer records before a SQL migration",
     "expected_skills": ["database-design"], "expected_agent": "database_architect"},
    {"task": "Rà soát ranh giới API và interface giữa các module trong codebase trước khi tách dịch vụ thanh toán",
     "expected_skills": ["codebase-design", "api-and-interface-design"], "expected_agent": "architecture_challenger"},
    {"task": "Run an independent code review of the pull request that changes the public API",
     "expected_skills": ["code-review-excellence", "api-and-interface-design"], "expected_agent": "architecture_challenger"},
    {"task": "Đánh giá cách tổ chức bảng và biểu đồ trên dashboard React cho đội vận hành",
     "expected_skills": ["dashboard-tables-charts-architecture", "frontend-ui-engineering"], "expected_agent": "frontend_architect"},

    # Local edits that need neither specialist skills nor delegation
    {"task": "Fix a typo in the help text for the export command", "expected_skills": [], "expected_agent": "main_agent"},
    {"task": "Sửa lỗi chính tả trong phần cài đặt của README", "expected_skills": [], "expected_agent": "main_agent"},
    {"task": "Rename variable total_count to total in this loop", "expected_skills": [], "expected_agent": "main_agent"},
    {"task": "Đổi tên biến đếm trong vòng lặp từ i thành index", "expected_skills": [], "expected_agent": "main_agent"},
    {"task": "Update the copyright year in the license header", "expected_skills": [], "expected_agent": "main_agent"},

    # Chatter and other non-engineering requests
    {"task": "What is the weather like in Hanoi today?", "expected_skills": [], "expected_agent": "main_agent"},
    {"task": "Xin chào, hôm nay bạn thế nào?", "expected_skills": [], "expected_agent": "main_agent"},
    {"task": "Tell me a joke about a programmer", "expected_skills": [], "expected_agent": "main_agent"},
    {"task": "Gợi ý một món ăn cho bữa tối nay", "expected_skills": [], "expected_agent": "main_agent"},
    {"task": "Just testing whether the chat is connected", "expected_skills": [], "expected_agent": "main_agent"},
]


def run_routing_benchmark() -> Dict[str, Any]:
    skill_router = SkillRouter(KIT_DIR)
    agent_router = AgentRouter(KIT_DIR)

    total_cases = len(BENCHMARK_DATASET)
    top1_correct = 0
    top3_correct = 0
    agent_correct = 0
    bypass_total = 0
    bypass_correct = 0

    start_time = time.perf_counter()

    for item in BENCHMARK_DATASET:
        task = item["task"]
        exp_skills = item["expected_skills"]
        exp_agent = item["expected_agent"]

        s_res = skill_router.recommend(task, top_k=3, min_score=2.0)
        recommended_names = [r.skill.name for r in s_res.recommendations]

        # Skill Evaluation
        no_match = not recommended_names and s_res.decision == "no_match"
        if not exp_skills:
            # Negative / Trivial query: must return no skill recommendations and no_match
            bypass_total += 1
            if no_match:
                top1_correct += 1
                top3_correct += 1
        else:
            if recommended_names and any(name in exp_skills for name in recommended_names[:1]):
                top1_correct += 1
            if any(name in exp_skills for name in recommended_names):
                top3_correct += 1

        # Agent Evaluation
        intent_res = extract_intents(task)
        a_res = agent_router.route_agent(task, intent_res, recommended_names)
        actual_agent = a_res.primary_agent.id if a_res.primary_agent else "main_agent"

        if (not exp_skills and no_match
                and a_res.delegation_policy == "none" and a_res.primary_agent is None
                and a_res.secondary_agent is None):
            bypass_correct += 1

        if exp_agent == "main_agent":
            if actual_agent == "main_agent" or a_res.delegation_policy == "none":
                agent_correct += 1
        else:
            if actual_agent == exp_agent or (a_res.secondary_agent and a_res.secondary_agent.id == exp_agent):
                agent_correct += 1

    duration = time.perf_counter() - start_time
    avg_latency_ms = (duration / total_cases) * 1000

    metrics = {
        "total_test_cases": total_cases,
        "top1_skill_accuracy": round((top1_correct / total_cases) * 100, 2),
        "top3_skill_recall": round((top3_correct / total_cases) * 100, 2),
        "agent_routing_accuracy": round((agent_correct / total_cases) * 100, 2),
        "bypass_correct": bypass_correct,
        "bypass_total": bypass_total,
        "bypass_accuracy": 100 * bypass_correct / bypass_total if bypass_total else 0,
        "average_latency_ms": round(avg_latency_ms, 2)
    }
    return metrics


class TestRoutingBenchmark(unittest.TestCase):
    def test_dataset_references_active_catalog(self):
        catalog = json.loads((KIT_DIR / "catalog/skills.json").read_text(encoding="utf-8"))
        skills = {skill["name"] for skill in catalog["skills"]}
        with (KIT_DIR / "configs/agents/agents.toml").open("rb") as stream:
            agents = tomllib.load(stream)["agents"]

        self.assertEqual(len(BENCHMARK_DATASET), 50)
        for case in BENCHMARK_DATASET:
            with self.subTest(task=case["task"]):
                for name in case["expected_skills"]:
                    self.assertIn(name, skills)
                if case["expected_agent"] != "main_agent":
                    self.assertIn(case["expected_agent"], agents)

    def test_routing_matches_whole_terms_and_vietnamese_synonyms(self):
        router = SkillRouter(KIT_DIR)
        for task, expected in (
            ("Polish typography for long articles", "better-typography"),
            ("Điều chỉnh kiểu chữ cho tiêu đề", "better-typography"),
            ("Kiểm tra màu sắc của biểu tượng", "better-colors"),
            ("Thay đổi bố cục trang chủ", "better-layout"),
            ("Rà soát khả năng truy cập của biểu mẫu", "better-accessibility"),
            ("Check the PR before merging", "verification-before-completion"),
            ("Check PRs", "verification-before-completion"),
            ("Configure mypy for Python", "python-type-safety"),
            ("Review Python formatting and naming conventions", "python-code-style"),
            ("Review a LangGraph workflow in Python", "langgraph-agent-workflows"),
            ("Write pytest fixtures for a parser", "python-testing-patterns"),
        ):
            with self.subTest(task=task):
                names = [r.skill.name for r in router.recommend(task, top_k=3).recommendations]
                self.assertIn(expected, names)
        for task, unrelated in (
            ("Check Prometheus scrape intervals", "verification-before-completion"),
            ("Build a billing worker", "frontend-ui-engineering"),
            ("Review the deployment notes", "interface-review"),
            ("Review a LangGraph workflow in Python", "python-project-structure"),
            ("Tạo bảng mẫu trong PostgreSQL", "better-colors"),
        ):
            with self.subTest(task=task):
                names = [r.skill.name for r in router.recommend(task).recommendations]
                self.assertNotIn(unrelated, names)

    def test_benchmark_targets(self):
        metrics = run_routing_benchmark()
        print("\n" + "=" * 65)
        print("📊 INTELLIGENT ORCHESTRATION BENCHMARK RESULTS")
        print("=" * 65)
        print(f"Total Test Cases Evaluated : {metrics['total_test_cases']}")
        print(f"Top-1 Skill Accuracy       : {metrics['top1_skill_accuracy']}% (Target: >= 80%)")
        print(f"Top-3 Skill Recall         : {metrics['top3_skill_recall']}% (Target: >= 90%)")
        print(f"Agent Selection Accuracy   : {metrics['agent_routing_accuracy']}% (Target: >= 85%)")
        print(f"Chatter / Trivial Bypass   : {metrics['bypass_accuracy']}% "
              f"({metrics['bypass_correct']}/{metrics['bypass_total']})")
        print(f"Average Routing Latency    : {metrics['average_latency_ms']} ms / query")
        print("=" * 65 + "\n")

        self.assertGreaterEqual(metrics["top3_skill_recall"], 90.0)
        self.assertGreaterEqual(metrics["top1_skill_accuracy"], 80.0)
        self.assertGreaterEqual(metrics["agent_routing_accuracy"], 85.0)
        self.assertEqual(metrics["bypass_total"], 10)
        self.assertEqual(metrics["bypass_accuracy"], 100.0)


if __name__ == "__main__":
    unittest.main()
