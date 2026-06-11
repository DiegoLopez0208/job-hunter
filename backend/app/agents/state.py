from typing import TypedDict, Annotated

from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage


class JobHunterState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]

    user_id: str
    cv_text: str
    cv_sections: dict

    target_role: str
    target_location: str
    target_remote: bool

    language: str
    num_questions: int
    model_id: str

    jobs: list[dict]
    selected_job: dict
    jd_text: str
    jd_keywords: list[str]

    ats_score: int
    ats_breakdown: dict
    ats_flags: list[str]
    ats_keywords_matched: list[str]
    ats_keywords_missing: list[str]
    ats_strengths: list[str]
    ats_weaknesses: list[str]

    optimized_cv: str
    cv_diff: dict

    cover_letter: str

    interview_questions: list[dict]

    include_coaching: bool

    skill_gap: dict
    career_coaching: dict

    pipeline_step: int
    error: str | None
