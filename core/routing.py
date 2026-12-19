"""
Deterministic Skill Recommendation and Routing Engine v2.
Integrates multilingual intent recognition (Vietnamese & English), project stack context,
rich frontmatter triggers, dependency/conflict resolution, and explainable decision categories.
"""

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Dict, Tuple, Optional, Set, Any

from core.native import read_native_skills
from core.paths import NATIVE_SKILLS_JSON
from core.registry import SkillRegistry, SkillMetadata
from core.detection import StackDetectionResult, detect_project_stack
from core.intent import (
    extract_intents, has_term as _has_term, IntentExtractionResult, remove_vietnamese_accents, singular_token,
)

DECISION_AUTO_SELECT = "auto_select"
DECISION_RECOMMEND = "recommend"
DECISION_CLARIFICATION = "clarification_required"
DECISION_NO_MATCH = "no_match"

# Framework names alone do not make a feature-specific skill relevant. For
# example, a React dashboard does not need React email or React Native skills.
GENERAL_NAME_TOKENS = {
    "and", "api", "architecture", "audit", "automation", "boot", "builds",
    "cd", "ci", "design", "development", "engineering", "frontend", "guide",
    "js", "pattern", "patterns", "python", "react", "review", "security",
    "skill", "test", "testing", "ui", "ux", "v2", "with", "19",
}
UI_TASK_TERMS = ("giao dien", "dashboard", "responsive", "interface", "layout", "web page", "webpage", "ui")
VI_DESIGN_TERMS = {
    "bang mau": "color", "mau sac": "color", "kieu chu": "typography",
    "bo cuc": "layout", "kha nang truy cap": "accessibility",
}
VI_ACCENT_DISAMBIGUATE = {
    "bang mau": "bảng mẫu",
}
DESC_GATE_STOPWORDS = {
    "and", "for", "from", "into", "python", "review", "skill", "that",
    "the", "this", "use", "using", "when", "with", "workflow", "workflows",
}


@dataclass
class SkillRecommendation:
    skill: SkillMetadata
    score: float
    reasons: List[str] = field(default_factory=list)
    resolved_dependencies: List[str] = field(default_factory=list)
    has_conflicts: bool = False

@dataclass
class RecommendationResult:
    task: str
    intent_analysis: IntentExtractionResult
    project_context: Optional[StackDetectionResult]
    decision: str
    selected_skills: List[SkillMetadata] = field(default_factory=list)
    recommendations: List[SkillRecommendation] = field(default_factory=list)
    conflicts: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task": self.task,
            "decision": self.decision,
            "primary_intent": self.intent_analysis.primary_intent,
            "secondary_intents": self.intent_analysis.secondary_intents,
            "detected_technologies": self.intent_analysis.detected_technologies,
            "project_stack": self.project_context.detected_languages if self.project_context else [],
            "recommendations": [
                {
                    "name": r.skill.name,
                    "category": r.skill.category,
                    "score": round(r.score, 2),
                    "reasons": r.reasons,
                    "dependencies": r.resolved_dependencies,
                    "risk_level": r.skill.risk_level
                }
                for r in self.recommendations
            ],
            "conflicts": self.conflicts,
            "warnings": self.warnings
        }

class SkillRouter:
    def __init__(self, kit_dir: Path):
        self.kit_dir = kit_dir.resolve()
        self.registry = SkillRegistry(self.kit_dir)
        self.registry.load_catalog()

    def recommend(
        self,
        task: str,
        target_dir: Optional[Path] = None,
        top_k: int = 5,
        min_score: float = 2.0
    ) -> RecommendationResult:
        stack_ctx = detect_project_stack(target_dir) if target_dir else None
        intent_res = extract_intents(task)
        task_lower = intent_res.normalized_text
        # 0. Check for casual chatter / negative queries / trivial queries
        chatter_markers = ["hello", "xin chao", "joke", "weather", "essay", "just testing", "thoi tiet"]
        trivial_markers = ["typo", "chinh ta", "rename variable", "doi ten bien", "copyright", "comment"]

        is_chatter = any(_has_term(task_lower, m) for m in chatter_markers)
        is_trivial = any(_has_term(task_lower, m) for m in trivial_markers)

        if is_chatter:
            return RecommendationResult(
                task=task,
                intent_analysis=intent_res,
                project_context=stack_ctx,
                decision=DECISION_NO_MATCH,
                selected_skills=[],
                recommendations=[],
                conflicts=[],
                warnings=["Query appears to be general conversation or non-technical. No skills activated."]
            )

        if is_trivial:
            return RecommendationResult(
                task=task,
                intent_analysis=intent_res,
                project_context=stack_ctx,
                decision=DECISION_NO_MATCH,
                selected_skills=[],
                recommendations=[],
                conflicts=[],
                warnings=["Trivial / localized edit. Executed directly without loading specialized skills."]
            )

        task_raw_lower = task.lower()
        task_words = intent_res.tokens | {
            token
            for phrase, token in VI_DESIGN_TERMS.items()
            if _has_term(task_lower, phrase)
            and not (phrase in VI_ACCENT_DISAMBIGUATE and _has_term(task_raw_lower, VI_ACCENT_DISAMBIGUATE[phrase]))
        }
        query_name = "-".join(task_lower.replace("-", " ").split())
        stemmed_task_words = {singular_token(w) for w in task_words}
        ui_task = any(_has_term(task_lower, term) for term in UI_TASK_TERMS)
        scored: List[Tuple[float, SkillMetadata, List[str]]] = []

        all_intents = [intent_res.primary_intent] + intent_res.secondary_intents
        database_performance_task = (
            "database" in all_intents
            and any(term in task_lower for term in ("cham", "slow", "toi uu", "optimize", "profil"))
        )
        ci_task = "devops" in all_intents and any(_has_term(task_lower, term) for term in ("ci", "cd", "pipeline"))
        blockchain_task = "blockchain" in intent_res.detected_technologies

        active_skills_dir = target_dir / ".agents" / "skills" if target_dir else None
        active_names = None
        if target_dir and (target_dir / NATIVE_SKILLS_JSON).is_file():
            try:
                active_names = {s.name for s in read_native_skills(target_dir) if (s / "SKILL.md").is_file()}
            except (ValueError, OSError):
                active_names = set()
        elif active_skills_dir and active_skills_dir.is_dir():
            active_names = {
                entry.name for entry in active_skills_dir.iterdir()
                if entry.is_dir() and (entry / "SKILL.md").is_file()
            }

        for skill in self.registry.list_all():
            if active_names is not None and skill.name not in active_names:
                continue
            score = 0.0
            reasons = []

            # 1. Exact Name / Aliases Matching
            slug = skill.name.lower()
            exact_name = query_name == slug
            # A standalone slug fragment can include generic words such as "react".
            # In full task descriptions those words still require a relevance signal.
            name_fragment = bool(query_name) and f"-{query_name}-" in f"-{slug}-"
            skill_tokens = set(re.findall(r"\b[a-zA-Z0-9_]{2,}\b", slug))
            # A shared plural and its stem count as a single match.
            name_overlap = {w for w in skill_tokens if singular_token(w) in stemmed_task_words}
            specific_overlap = name_overlap - GENERAL_NAME_TOKENS
            broad_intent_match = (
                ("debugging" in all_intents and skill.name in ("systematic-debugging", "debugging-strategies"))
                or (
                    {"python", "testing"} <= skill_tokens
                    and "python" in intent_res.detected_technologies
                    and ("testing" in all_intents or "pytest" in task_words or "tests" in task_words)
                )
                or (ui_task and skill.name == "frontend-ui-engineering")
                or (
                    database_performance_task
                    and skill.name in ("database-query-profiling", "database-design", "drizzle-orm-postgres-performance")
                )
                or (ci_task and skill.name == "ci-cd-and-automation")
                or (blockchain_task and "blockchain" in skill.tags)
            )
            desc_words = set(re.findall(r"\b[a-zA-Z0-9_]{3,}\b", skill.description.lower()))
            desc_overlap = task_words.intersection(desc_words)
            aliases = [a for a in skill.aliases if _has_term(task_lower, remove_vietnamese_accents(a))]
            triggers = [t for t in skill.triggers if _has_term(task_lower, remove_vietnamese_accents(t))]
            specific_desc_hit = bool(name_overlap and (desc_overlap - GENERAL_NAME_TOKENS - DESC_GATE_STOPWORDS))
            if not (name_fragment or specific_overlap or broad_intent_match or aliases or triggers or specific_desc_hit):
                continue

            if exact_name:
                score += 50.0
                reasons.append("Exact skill name")

            if name_overlap:
                score += len(name_overlap) * 5.0
                reasons.append(f"Name matched: {', '.join(name_overlap)}")

            if ui_task and skill.name == "frontend-ui-engineering":
                score += 9.0
                reasons.append("Task requests user interface implementation")

            if database_performance_task:
                if skill.name == "database-query-profiling":
                    score += 14.0
                    reasons.append("Task requests database query profiling")
                elif skill.name in ("database-design", "drizzle-orm-postgres-performance"):
                    score += 10.0
                    reasons.append("Task requests database schema/query optimization")

            if ci_task and skill.name == "ci-cd-and-automation":
                score += 9.0
                reasons.append("Task requests CI/CD configuration")

            for al in aliases:
                score += 6.0
                reasons.append(f"Alias matched: {al}")

            # 2. Rich Frontmatter Triggers Matching
            for tr in triggers:
                score += 7.0
                reasons.append(f"Trigger matched: '{tr}'")

            # 3. Multilingual Intent Matching
            if "debugging" in all_intents:
                if skill.name in ("systematic-debugging", "debugging-strategies"):
                    weight = 8.0 if intent_res.primary_intent == "debugging" else 4.0
                    score += weight
                    reasons.append("Task requests debugging/troubleshooting")
                elif "sre" in skill.category or "observability" in skill.category:
                    score += 3.0

            if "testing" in all_intents:
                if "testing" in skill.category or "test" in skill.name:
                    weight = 6.0 if intent_res.primary_intent == "testing" else 3.0
                    score += weight
                    reasons.append("Task requests testing/verification")

            if "security" in all_intents:
                if "security" in skill.category or any(k in skill.name for k in ("auth", "jwt", "owasp", "vault")):
                    weight = 7.0 if intent_res.primary_intent == "security" else 4.0
                    score += weight
                    reasons.append("Task requests authentication / security")

            # 4. Detected Technologies from Multilingual Engine
            for tech in intent_res.detected_technologies:
                if tech in skill.tags or tech in skill.languages or tech in skill.frameworks or tech in skill.name:
                    score += 5.0
                    reasons.append(f"Technology match ({tech})")

            # 5. Project Stack Context Alignment
            if stack_ctx:
                for lang in stack_ctx.detected_languages:
                    if lang in skill.languages or lang in skill.tags:
                        score += 3.5
                        reasons.append(f"Aligned with project language ({lang})")
                for fw in stack_ctx.frameworks:
                    if fw in skill.frameworks or fw in skill.tags:
                        score += 4.5
                        reasons.append(f"Aligned with project framework ({fw})")

            # 6. Description Substring Overlap
            if desc_overlap:
                score += len(desc_overlap) * 1.5
                reasons.append(f"Description matches: {', '.join(list(desc_overlap)[:3])}")

            # Stack alignment can rank a relevant skill, but cannot make an
            # otherwise unrelated skill eligible by itself.
            task_relevant = any(not reason.startswith("Aligned with project") for reason in reasons)
            if score >= min_score and task_relevant:
                scored.append((score, skill, reasons))

        # Sort descending by score
        scored.sort(key=lambda x: x[0], reverse=True)

        top_candidates = scored[:top_k]

        # Resolve dependencies & detect conflicts
        recommendations: List[SkillRecommendation] = []
        conflicts: List[str] = []
        warnings: List[str] = []

        top_skill_names = {item[1].name for item in top_candidates}

        for score, skill, reasons in top_candidates:
            # Resolve dependencies
            resolved_deps = []
            for dep in skill.dependencies:
                dep_meta = self.registry.get_skill(dep)
                if dep_meta:
                    resolved_deps.append(dep)
                else:
                    warnings.append(f"Skill '{skill.name}' declares missing dependency '{dep}'")

            # Check conflicts
            has_conflict = False
            for conf in skill.conflicts:
                if conf in top_skill_names:
                    has_conflict = True
                    conflicts.append(f"Conflict detected between '{skill.name}' and '{conf}'")

            recommendations.append(SkillRecommendation(
                skill=skill,
                score=score,
                reasons=reasons,
                resolved_dependencies=resolved_deps,
                has_conflicts=has_conflict
            ))

        # Determine decision policy
        if not recommendations:
            decision = DECISION_NO_MATCH
        elif recommendations[0].score >= 12.0:
            decision = DECISION_AUTO_SELECT
        elif recommendations[0].score >= 5.0:
            decision = DECISION_RECOMMEND
        else:
            decision = DECISION_CLARIFICATION

        selected = [r.skill for r in recommendations if r.score >= 8.0][:2]

        return RecommendationResult(
            task=task,
            intent_analysis=intent_res,
            project_context=stack_ctx,
            decision=decision,
            selected_skills=selected,
            recommendations=recommendations,
            conflicts=conflicts,
            warnings=warnings
        )
