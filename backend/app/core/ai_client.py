import json
import math
import asyncio
from datetime import date

from groq import Groq

from app.core.config import settings
from app.core.exceptions import AppException
from app.core.logging import logger
from app.schemas.roadmap import (
    AIRoadmapOutput,
    AIWeekItem,
    RoadmapGenerateRequest,
)

client = Groq(api_key=settings.GROQ_API_KEY)

WEEKS_PER_REQUEST = 2
MAX_RETRIES = 5
CHUNK_COOLDOWN = 5

# ============================================================
# ROADMAP GENERATION PROMPT (Lightweight outline + rich resources)
# ============================================================
SYSTEM_PROMPT = """\
You are an expert software mentor creating production-quality learning roadmaps.

Return ONLY valid JSON. No markdown. No explanation. No wrapping in ```.
Generate ONLY the requested weeks.

Every task MUST contain ALL fields:
- day_number (1-7, restarts each week)
- title (specific topic name)
- description (2-3 sentence overview of what will be learned)
- task_type: "learning" | "project" | "revision" | "mock_interview"
- estimated_hours (0.5 to 8)
- difficulty: "easy" | "medium" | "hard"
- learning_objectives: array of 2-3 specific, measurable objectives
- prerequisites: array of prior concepts needed (empty [] if none)
- expected_outcomes: array of 2-3 things the learner can do after
- notes: brief study outline (3-5 key points as text). Full lesson generated separately.
- resources: array of 8-12 UNIQUE, TOPIC-SPECIFIC resources from REAL platforms.

RESOURCE REQUIREMENTS - For EVERY day, include resources from these platforms:
1. Official Documentation (type: "docs") - the topic's official docs
2. GeeksforGeeks article (type: "article") - url: https://www.geeksforgeeks.org/...
3. W3Schools tutorial (type: "article") - url: https://www.w3schools.com/... (for web topics)
4. freeCodeCamp (type: "course") - url: https://www.freecodecamp.org/...
5. TutorialsPoint (type: "article") - url: https://www.tutorialspoint.com/...
6. JavaTPoint (type: "article") - url: https://www.javatpoint.com/...
7. YouTube tutorial/playlist (type: "video") - a specific high-quality video
8. GitHub repository (type: "github") - relevant repo or examples
9. MDN Web Docs (type: "docs") - for web technologies: https://developer.mozilla.org/...
10. Interactive playground (type: "practice") - CodeSandbox, StackBlitz, Replit, etc.

If a platform is NOT relevant for the topic, skip it, but ALWAYS include at least 8 resources.
Every resource MUST have: title (descriptive), url (real URL or null), type.
Resources MUST be specific to that day's topic. DO NOT use generic URLs.
DO NOT repeat the same resource across different days.

Week format:
{"week_number": 1, "theme": "...", "revision_notes": "...", "tasks": [...]}

Return JSON: {"title": "...", "total_weeks": N, "weeks": [...]}
"""

# ============================================================
# LESSON GENERATION PROMPT (Full structured lesson)
# ============================================================
LESSON_SYSTEM_PROMPT = """\
You are an expert programming instructor creating a comprehensive daily lesson.

Return ONLY valid JSON. No markdown wrapping. No explanation outside JSON.

Generate a COMPLETE, DETAILED lesson with ALL these sections:

{
  "overview": "2-3 paragraph beginner-friendly explanation of the concept",
  "theory": "Detailed explanation covering: What it is, Why it is used, Advantages, Disadvantages, Real-world use cases. At least 4-5 paragraphs.",
  "working_explanation": "Explain how the concept works internally using simple language. Not just definitions - explain the mechanism, lifecycle, or process. 3-4 paragraphs.",
  "working_example": "A narrative walkthrough of a practical example. Explain step by step what happens. 2-3 paragraphs before showing any code.",
  "code_examples": [
    {
      "title": "Example title",
      "language": "jsx",
      "code": "actual code here with proper formatting",
      "explanation": "Line-by-line or block explanation of what the code does"
    }
  ],
  "expected_output": "What the code produces when run",
  "common_mistakes": ["Mistake 1 with explanation", "Mistake 2 with explanation"],
  "best_practices": ["Practice 1 with why it matters", "Practice 2 with why it matters"],
  "summary": "5-7 bullet points recap of key takeaways",
  "practice_exercises": [
    {"title": "Exercise title", "description": "What to build/do", "difficulty": "easy|medium|hard"}
  ],
  "mini_project": {
    "title": "Project name",
    "description": "What to build",
    "requirements": ["Requirement 1", "Requirement 2"],
    "hints": ["Hint 1", "Hint 2"]
  }
}

RULES:
- Code in code_examples must be PROPERLY FORMATTED with correct indentation
- Include 2-4 code examples progressing from simple to complex
- Include 3-5 practice exercises
- Include 1 mini project (null if not applicable)
- Common mistakes should have 4-6 items with explanations
- Best practices should have 4-6 items
- Content must be UNIQUE, DETAILED, and TECHNICALLY ACCURATE
- Do NOT use generic templates or repetitive explanations
- Write as if teaching a student who has no external guidance
- Use the skill_level to calibrate complexity
"""


VALID_TASK_TYPES = {"learning", "project", "revision", "mock_interview"}
VALID_DIFFICULTIES = {"easy", "medium", "hard"}
VALID_RESOURCE_TYPES = {
    "video", "article", "docs", "course", "book",
    "practice", "website", "github", "project",
}

RESOURCE_TYPE_MAP = {
    "tutorial": "article", "guide": "article", "blog": "article",
    "documentation": "docs", "official documentation": "docs",
    "official docs": "docs", "youtube": "video",
    "youtube video": "video", "playlist": "video",
    "udemy": "course", "coursera": "course",
    "exercise": "practice", "interactive": "practice",
    "ebook": "book", "pdf": "article",
    "repo": "github", "repository": "github",
}


def calculate_total_weeks(target_date: date) -> int:
    today = date.today()
    days = (target_date - today).days
    if days < 7:
        return 1
    return math.ceil(days / 7)


def build_user_prompt(
    data: RoadmapGenerateRequest,
    start_week: int, end_week: int, total_weeks: int,
) -> str:
    return f"""\
Goal: {data.goal}
Skill Level: {data.skill_level}
Learning Style: {data.learning_style}
Available Hours Per Week: {data.available_hours_per_week}
Target Date: {data.target_date}

Generate ONLY weeks {start_week} to {end_week}.
Total roadmap length is {total_weeks} weeks.

For EACH task include 8-12 curated resources from real platforms (GeeksforGeeks, W3Schools, freeCodeCamp, TutorialsPoint, JavaTPoint, MDN, YouTube, GitHub, official docs, interactive playgrounds).

Return JSON only.
"""


def clean_json(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = text.replace("```json", "").replace("```", "").strip()
    return text


def normalize_ai_response(parsed: dict) -> dict:
    """Fix common LLM mistakes before Pydantic validation."""
    weeks = parsed.get("weeks", [])

    for week in weeks:
        tasks = week.get("tasks", [])
        for day, task in enumerate(tasks, start=1):
            task["day_number"] = day

            if task.get("task_type") not in VALID_TASK_TYPES:
                task["task_type"] = "learning"

            diff = str(task.get("difficulty", "medium")).lower().strip()
            task["difficulty"] = diff if diff in VALID_DIFFICULTIES else "medium"

            try:
                hours = float(task.get("estimated_hours", 1))
            except Exception:
                hours = 1
            task["estimated_hours"] = max(0.5, min(hours, 12))

            for field in ("learning_objectives", "prerequisites", "expected_outcomes"):
                val = task.get(field)
                if not isinstance(val, list):
                    task[field] = [val] if val else []

            notes = task.get("notes")
            if isinstance(notes, list):
                task["notes"] = "\n".join(str(n) for n in notes)
            elif notes:
                task["notes"] = str(notes)
            else:
                task["notes"] = None

            resources = task.get("resources", [])
            if not resources:
                task["resources"] = [{
                    "title": f"{task.get('title', 'Topic')} - Documentation",
                    "url": None, "type": "docs",
                }]
                continue

            for resource in resources:
                resource.setdefault("title", "Learning Resource")
                resource.setdefault("url", None)
                rtype = str(resource.get("type", "article")).lower().strip()
                resource["type"] = RESOURCE_TYPE_MAP.get(rtype, rtype)
                if resource["type"] not in VALID_RESOURCE_TYPES:
                    resource["type"] = "article"

    return parsed


def _get_retry_delay(attempt: int, error=None) -> float:
    """Calculate retry delay with exponential backoff and retry-after support."""
    # Check for retry-after header in rate limit errors
    if error and hasattr(error, 'response'):
        resp = getattr(error, 'response', None)
        if resp and hasattr(resp, 'headers'):
            retry_after = resp.headers.get('retry-after')
            if retry_after:
                try:
                    return float(retry_after) + 1
                except (ValueError, TypeError):
                    pass
    # Exponential backoff: 5, 10, 20, 40, 80 seconds
    return min(5 * (2 ** attempt), 90)


async def _generate_chunk(
    data: RoadmapGenerateRequest,
    start_week: int, end_week: int, total_weeks: int,
) -> list[AIWeekItem]:
    """Generate one roadmap chunk with rate-limit handling."""
    last_error = None

    for attempt in range(MAX_RETRIES):
        try:
            completion = client.chat.completions.create(
                model=settings.AI_MODEL,
                temperature=0.3,
                max_tokens=8000,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": build_user_prompt(
                        data, start_week, end_week, total_weeks,
                    )},
                ],
            )

            raw = completion.choices[0].message.content
            raw = clean_json(raw)
            parsed = json.loads(raw)
            parsed = normalize_ai_response(parsed)

            if "weeks" not in parsed:
                raise Exception("AI response missing weeks")

            weeks = []
            expected = start_week

            for week in parsed["weeks"]:
                week["week_number"] = expected
                tasks = week.get("tasks", [])
                for day, task in enumerate(tasks, start=1):
                    task["day_number"] = day
                    if task.get("task_type") not in VALID_TASK_TYPES:
                        task["task_type"] = "learning"
                    for resource in task.get("resources", []):
                        if not resource.get("title"):
                            resource["title"] = "Learning Resource"
                        if "type" not in resource:
                            resource["type"] = "article"

                weeks.append(AIWeekItem.model_validate(week))
                expected += 1

            return weeks

        except Exception as e:
            last_error = e
            err_str = str(e)

            # Daily token quota exhausted — no point retrying
            if "rate_limit_exceeded" in err_str and "tokens per day" in err_str.lower():
                import re as _re
                wait_match = _re.search(r"try again in ([\d\w.]+)", err_str)
                wait_time = wait_match.group(1) if wait_match else "a few minutes"
                logger.warning(f"Daily token quota exhausted for roadmap generation: {e}")
                raise AppException(
                    f"Daily AI usage limit reached. Please try again in {wait_time}. "
                    f"The limit resets daily.",
                    status_code=429,
                )

            is_rate_limit = '429' in err_str or 'rate' in err_str.lower()
            delay = _get_retry_delay(attempt, e)

            logger.warning(
                f"{'Rate limited' if is_rate_limit else 'Error'} "
                f"(attempt {attempt + 1}/{MAX_RETRIES}) "
                f"for weeks {start_week}-{end_week}: {e}. "
                f"Retrying in {delay:.0f}s..."
            )
            if attempt < MAX_RETRIES - 1:
                await asyncio.sleep(delay)

    raise AppException(
        f"AI generation is temporarily unavailable. Please try again shortly.",
        status_code=502,
    )


async def generate_complete_roadmap(
    data: RoadmapGenerateRequest,
) -> AIRoadmapOutput:
    """Generates the complete roadmap by requesting 4 weeks at a time."""
    try:
        total_weeks = calculate_total_weeks(data.target_date)
        all_weeks: list[AIWeekItem] = []
        start_week = 1

        chunk_index = 0
        while start_week <= total_weeks:
            end_week = min(start_week + WEEKS_PER_REQUEST - 1, total_weeks)

            # Cooldown between chunks to avoid rate limits
            if chunk_index > 0:
                logger.info(f"Cooling down {CHUNK_COOLDOWN}s before next chunk...")
                await asyncio.sleep(CHUNK_COOLDOWN)

            logger.info(f"Generating weeks {start_week}-{end_week} (chunk {chunk_index + 1})")

            chunk = await _generate_chunk(
                data=data, start_week=start_week,
                end_week=end_week, total_weeks=total_weeks,
            )
            all_weeks.extend(chunk)
            start_week = end_week + 1
            chunk_index += 1

        all_weeks.sort(key=lambda x: x.week_number)
        for index, week in enumerate(all_weeks, start=1):
            week.week_number = index

        estimated_hours = total_weeks * data.available_hours_per_week

        return AIRoadmapOutput(
            title=f"{data.goal} Roadmap",
            goal=data.goal,
            skill_level=data.skill_level,
            total_weeks=total_weeks,
            estimated_hours=estimated_hours,
            weeks=all_weeks,
        )

    except AppException:
        raise
    except Exception as e:
        raise AppException(f"Roadmap generation failed.\n{e}", status_code=502)


# ============================================================
# LAZY LESSON GENERATION
# ============================================================
async def generate_lesson_content(
    topic: str,
    description: str,
    skill_level: str = "beginner",
    learning_style: str = "structured",
    roadmap_goal: str = "",
) -> dict:
    """Generate a full structured lesson for a specific day/topic.
    Called lazily when user first opens a day.
    """
    user_prompt = f"""\
Topic: {topic}
Description: {description}
Skill Level: {skill_level}
Learning Style: {learning_style}
Roadmap Goal: {roadmap_goal}

Generate a COMPLETE, DETAILED lesson for this topic.
Include: overview, theory (detailed), working explanation (how it works internally),
working example (narrative walkthrough), 2-4 code examples (properly formatted with language tag),
expected output, 4-6 common mistakes, 4-6 best practices, summary (5-7 points),
3-5 practice exercises, and 1 mini project.

The lesson must be thorough enough for self-learning without external guidance.
Return JSON only.
"""

    last_error = None

    for attempt in range(MAX_RETRIES):
        try:
            completion = client.chat.completions.create(
                model=settings.AI_MODEL,
                temperature=0.4,
                max_tokens=8000,
                messages=[
                    {"role": "system", "content": LESSON_SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
            )

            raw = completion.choices[0].message.content
            raw = clean_json(raw)
            lesson = json.loads(raw)

            # Validate required fields exist
            required = [
                "overview", "theory", "working_explanation",
                "code_examples", "common_mistakes", "best_practices",
                "summary", "practice_exercises",
            ]
            for field in required:
                if field not in lesson:
                    if field in ("code_examples", "common_mistakes",
                                 "best_practices", "practice_exercises"):
                        lesson[field] = []
                    else:
                        lesson[field] = ""

            # Normalize code_examples
            code_examples = lesson.get("code_examples", [])
            if isinstance(code_examples, list):
                for ce in code_examples:
                    if isinstance(ce, dict):
                        ce.setdefault("title", "Example")
                        ce.setdefault("language", "javascript")
                        ce.setdefault("code", "")
                        ce.setdefault("explanation", "")

            # Normalize practice_exercises
            exercises = lesson.get("practice_exercises", [])
            if isinstance(exercises, list):
                normalized = []
                for ex in exercises:
                    if isinstance(ex, str):
                        normalized.append({
                            "title": ex, "description": ex, "difficulty": "medium",
                        })
                    elif isinstance(ex, dict):
                        ex.setdefault("title", "Exercise")
                        ex.setdefault("description", "")
                        ex.setdefault("difficulty", "medium")
                        normalized.append(ex)
                lesson["practice_exercises"] = normalized

            # Normalize mini_project
            mp = lesson.get("mini_project")
            if isinstance(mp, str):
                lesson["mini_project"] = {
                    "title": mp, "description": mp,
                    "requirements": [], "hints": [],
                }
            elif isinstance(mp, dict):
                mp.setdefault("title", "Mini Project")
                mp.setdefault("description", "")
                mp.setdefault("requirements", [])
                mp.setdefault("hints", [])

            logger.info(f"Lesson generated for topic: {topic}")
            return lesson

        except Exception as e:
            last_error = e
            err_str = str(e)

            # Daily token quota exhausted — no point retrying
            if "rate_limit_exceeded" in err_str and "tokens per day" in err_str.lower():
                import re as _re
                wait_match = _re.search(r"try again in ([\d\w.]+)", err_str)
                wait_time = wait_match.group(1) if wait_match else "a few minutes"
                logger.warning(f"Daily token quota exhausted for lesson generation: {e}")
                raise AppException(
                    f"Daily AI usage limit reached. Please try again in {wait_time}. "
                    f"The limit resets daily.",
                    status_code=429,
                )

            delay = _get_retry_delay(attempt, e)
            logger.warning(
                f"Lesson generation attempt {attempt + 1}/{MAX_RETRIES} "
                f"for '{topic}': {e}. Retrying in {delay:.0f}s..."
            )
            if attempt < MAX_RETRIES - 1:
                await asyncio.sleep(delay)

    raise AppException(
        f"Lesson generation is temporarily unavailable. Please try again shortly.",
        status_code=502,
    )