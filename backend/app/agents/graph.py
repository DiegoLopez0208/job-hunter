from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

from app.agents.state import JobHunterState
from app.agents.nodes.job_search import job_search_node
from app.agents.nodes.jd_parser import jd_parser_node
from app.agents.nodes.cv_analyzer import cv_analyzer_node
from app.agents.nodes.ats_scorer import ats_scorer_node
from app.agents.nodes.cv_optimizer import cv_optimizer_node
from app.agents.nodes.cover_letter import cover_letter_node
from app.agents.nodes.interview_prep import interview_prep_node
from app.agents.nodes.skill_gap import skill_gap_node
from app.agents.nodes.career_coaching import career_coaching_node

checkpointer = MemorySaver()


def _should_run_coaching(state: JobHunterState) -> str:
    if state.get("include_coaching", False):
        return "skill_gap"
    return "end"


def compile_graph():
    graph = StateGraph(JobHunterState)

    graph.add_node("job_search", job_search_node)
    graph.add_node("jd_parser", jd_parser_node)
    graph.add_node("cv_analyzer", cv_analyzer_node)
    graph.add_node("ats_scorer", ats_scorer_node)
    graph.add_node("cv_optimizer", cv_optimizer_node)
    graph.add_node("cover_letter", cover_letter_node)
    graph.add_node("interview_prep", interview_prep_node)
    graph.add_node("skill_gap", skill_gap_node)
    graph.add_node("career_coaching", career_coaching_node)

    graph.add_edge(START, "job_search")
    graph.add_edge("job_search", "jd_parser")
    graph.add_edge("jd_parser", "cv_analyzer")
    graph.add_edge("cv_analyzer", "ats_scorer")
    graph.add_edge("ats_scorer", "cv_optimizer")
    graph.add_edge("cv_optimizer", "cover_letter")
    graph.add_edge("cover_letter", "interview_prep")

    graph.add_conditional_edges(
        "interview_prep",
        _should_run_coaching,
        {
            "skill_gap": "skill_gap",
            "end": END,
        },
    )
    graph.add_edge("skill_gap", "career_coaching")
    graph.add_edge("career_coaching", END)

    return graph.compile(checkpointer=checkpointer)
