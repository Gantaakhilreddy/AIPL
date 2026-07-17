import uuid
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, ConfigDict, field_validator


class RoadmapGenerateRequest(BaseModel):
    goal: str = Field(..., description="e.g. 'Become a backend developer'")
    skill_level: Literal["beginner", "intermediate", "advanced"]
    available_hours_per_week: int = Field(gt=0, le=80)
    target_date: date
    learning_style: Literal[
        "visual", "reading", "project-based", "mixed", "structured",
    ]


class ResourceItem(BaseModel):
    title: str
    url: str | None = None
    type: str = "article"

    @field_validator("type", mode="before")
    @classmethod
    def normalize_type(cls, v):
        if not v:
            return "article"

        value = str(v).lower().strip()

        mapping = {
            "tutorial": "article",
            "guide": "article",
            "blog": "article",
            "documentation": "docs",
            "official docs": "docs",
            "official documentation": "docs",
            "youtube": "video",
            "playlist": "video",
            "udemy": "course",
            "coursera": "course",
            "book": "book",
            "ebook": "book",
            "practice": "practice",
            "exercise": "practice",
            "website": "website",
            "github": "github",
            "project": "project",
        }

        return mapping.get(value, "article")


class AITaskItem(BaseModel):
    day_number: int = Field(ge=1, le=7)
    title: str
    description: str
    task_type: Literal[
        "learning", "project", "revision", "mock_interview",
    ] = "learning"
    estimated_hours: float = Field(gt=0, le=12)
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    learning_objectives: list[str] = []
    prerequisites: list[str] = []
    expected_outcomes: list[str] = []
    notes: str | None = None
    resources: list[ResourceItem] = []


class AIWeekItem(BaseModel):
    week_number: int = Field(ge=1)
    theme: str
    revision_notes: str | None = None
    tasks: list[AITaskItem]


class AIRoadmapOutput(BaseModel):
    title: str
    goal: str
    skill_level: str
    total_weeks: int
    estimated_hours: int
    weeks: list[AIWeekItem]


class TaskResponse(BaseModel):
    id: uuid.UUID
    day_number: int
    title: str
    description: str | None
    task_type: str
    estimated_hours: float
    difficulty: str = "medium"
    learning_objectives: list = []
    prerequisites: list = []
    expected_outcomes: list = []
    notes: str | None = None
    resources: list[dict] = []
    is_completed: bool
    quiz_id: uuid.UUID | None = None
    has_lesson: bool = False

    model_config = ConfigDict(from_attributes=True)

    @classmethod
    def from_task(cls, task) -> "TaskResponse":
        return cls(
            id=task.id,
            day_number=task.day_number,
            title=task.title,
            description=task.description,
            task_type=task.task_type,
            estimated_hours=task.estimated_hours,
            difficulty=task.difficulty,
            learning_objectives=task.learning_objectives or [],
            prerequisites=task.prerequisites or [],
            expected_outcomes=task.expected_outcomes or [],
            notes=task.notes,
            resources=task.resources or [],
            is_completed=task.is_completed,
            quiz_id=task.quiz_id,
            has_lesson=task.lesson_content is not None,
        )


class WeekResponse(BaseModel):
    id: uuid.UUID
    week_number: int
    theme: str
    revision_notes: str | None
    tasks: list[TaskResponse]

    model_config = ConfigDict(from_attributes=True)


class RoadmapResponse(BaseModel):
    id: uuid.UUID
    title: str
    goal: str
    skill_level: str
    available_hours_per_week: int
    target_date: date
    learning_style: str
    is_active: bool
    weeks: list[WeekResponse]

    model_config = ConfigDict(from_attributes=True)


# ---- Lesson Content (lazy-loaded) ----

class CodeExample(BaseModel):
    title: str = ""
    language: str = "javascript"
    code: str = ""
    explanation: str = ""


class PracticeExercise(BaseModel):
    title: str = ""
    description: str = ""
    difficulty: str = "medium"


class MiniProject(BaseModel):
    title: str = ""
    description: str = ""
    requirements: list[str] = []
    hints: list[str] = []


class LessonContentResponse(BaseModel):
    task_id: uuid.UUID
    title: str
    overview: str = ""
    theory: str = ""
    working_explanation: str = ""
    working_example: str = ""
    code_examples: list[CodeExample] = []
    expected_output: str = ""
    common_mistakes: list[str] = []
    best_practices: list[str] = []
    summary: str = ""
    practice_exercises: list[PracticeExercise] = []
    mini_project: MiniProject | None = None
    resources: list[dict] = []
    is_cached: bool = False