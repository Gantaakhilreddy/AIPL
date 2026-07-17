import io
import uuid
from datetime import date, datetime, timezone

from fpdf import FPDF

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import AppException
from app.core.logging import logger
from app.models.dashboard import UserStats
from app.models.gamification import UserAchievement
from app.models.roadmap import Roadmap, RoadmapWeek, RoadmapTask
from app.models.user import User


def sanitize_text(text: str) -> str:
    """Replace Unicode characters unsupported by fpdf's Helvetica font."""
    if not text:
        return ""
    replacements = {
        '\u2014': '-',   # em dash
        '\u2013': '-',   # en dash
        '\u2018': "'",   # left single quote
        '\u2019': "'",   # right single quote
        '\u201c': '"',   # left double quote
        '\u201d': '"',   # right double quote
        '\u2022': '*',   # bullet
        '\u2026': '...', # ellipsis
        '\u2032': "'",   # prime
        '\u2033': '"',   # double prime
        '\u00a0': ' ',   # non-breaking space
        '\u200b': '',    # zero-width space
        '\u2192': '->',  # right arrow
        '\u2190': '<-',  # left arrow
        '\u2713': 'v',   # checkmark
        '\u2717': 'x',   # cross
        '\u00b7': '*',   # middle dot
        '\u2015': '-',   # horizontal bar
        '\u2212': '-',   # minus sign
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    # Fallback: replace any remaining non-latin1 chars
    try:
        text.encode('latin-1')
    except UnicodeEncodeError:
        text = text.encode('latin-1', errors='replace').decode('latin-1')
    return text


# ----------------------------
# Custom PDF class
# ----------------------------
class RoadmapPDF(FPDF):
    """Custom FPDF with header/footer."""

    def __init__(self, title: str = "AI Roadmap Platform"):
        super().__init__()
        self._doc_title = title

    def header(self):
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(150, 150, 150)
        self.cell(0, 6, self._doc_title, align="L")
        self.cell(0, 6, f"Page {self.page_no()}/{{nb}}", align="R", new_x="LMARGIN", new_y="NEXT")
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(4)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(150, 150, 150)
        self.cell(
            0, 10,
            f"Generated on {date.today().isoformat()} | AI Roadmap Platform",
            align="C",
        )

    def add_cover_page(
        self, title: str, subtitle: str, details: list[tuple[str, str]],
    ):
        """Add a styled cover page."""
        self.add_page()
        self.ln(60)

        # Title
        self.set_font("Helvetica", "B", 28)
        self.set_text_color(30, 60, 120)
        self.cell(0, 15, sanitize_text(title), align="C", new_x="LMARGIN", new_y="NEXT")
        self.ln(5)

        # Subtitle
        self.set_font("Helvetica", "", 14)
        self.set_text_color(80, 80, 80)
        self.cell(0, 10, sanitize_text(subtitle), align="C", new_x="LMARGIN", new_y="NEXT")
        self.ln(20)

        # Details table
        self.set_font("Helvetica", "", 11)
        for label, value in details:
            self.set_text_color(100, 100, 100)
            self.cell(60, 8, sanitize_text(label), align="R")
            self.set_text_color(30, 30, 30)
            self.set_font("Helvetica", "B", 11)
            self.cell(0, 8, sanitize_text(f"  {value}"), new_x="LMARGIN", new_y="NEXT")
            self.set_font("Helvetica", "", 11)

    def add_section_title(self, title: str):
        """Add a section title with underline."""
        self.ln(5)
        self.set_font("Helvetica", "B", 16)
        self.set_text_color(30, 60, 120)
        self.cell(0, 10, sanitize_text(title), new_x="LMARGIN", new_y="NEXT")
        y = self.get_y()
        self.set_draw_color(30, 60, 120)
        self.line(10, y, 80, y)
        self.ln(5)

    def add_subsection(self, title: str):
        """Add a subsection title."""
        self.set_font("Helvetica", "B", 12)
        self.set_text_color(50, 50, 50)
        self.cell(0, 8, sanitize_text(title), new_x="LMARGIN", new_y="NEXT")
        self.ln(2)

    def add_body_text(self, text: str):
        """Add body text."""
        self.set_font("Helvetica", "", 10)
        self.set_text_color(40, 40, 40)
        self.multi_cell(0, 6, sanitize_text(text))
        self.ln(2)

    def add_task_row(
        self, day: int, title: str, task_type: str,
        hours: float, completed: bool,
    ):
        """Add a task row."""
        self.set_font("Helvetica", "", 10)
        status = "[x]" if completed else "[ ]"

        self.set_text_color(100, 100, 100)
        self.cell(12, 7, f"D{day}")
        self.set_text_color(40, 40, 40)
        self.cell(8, 7, status)
        self.cell(100, 7, sanitize_text(title[:55]))
        self.set_text_color(80, 80, 80)
        self.cell(30, 7, task_type)
        self.cell(0, 7, f"{hours}h", new_x="LMARGIN", new_y="NEXT")


class PDFService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def export_roadmap(
        self, user_id: uuid.UUID, roadmap_id: uuid.UUID,
    ) -> bytes:
        """Generate a PDF for a roadmap."""
        try:
            # Fetch roadmap
            stmt = (
                select(Roadmap)
                .options(
                    selectinload(Roadmap.weeks).selectinload(RoadmapWeek.tasks)
                )
                .where(Roadmap.id == roadmap_id)
            )
            result = await self.db.execute(stmt)
            roadmap = result.scalar_one_or_none()

            if not roadmap:
                raise AppException("Roadmap not found", status_code=404)
            if str(roadmap.user_id) != str(user_id):
                raise AppException("You do not own this roadmap", status_code=403)

            # Fetch user name
            user_stmt = select(User).where(User.id == user_id)
            user_result = await self.db.execute(user_stmt)
            user = user_result.scalar_one_or_none()
            user_name = user.full_name if user else "User"

            # Build PDF
            pdf = RoadmapPDF(title=roadmap.title)
            pdf.alias_nb_pages()

            # --- Cover Page ---
            total_tasks = sum(len(w.tasks) for w in roadmap.weeks)
            total_hours = sum(
                t.estimated_hours for w in roadmap.weeks for t in w.tasks
            )
            pdf.add_cover_page(
                title=roadmap.title,
                subtitle=f"Personalized Learning Roadmap",
                details=[
                    ("Learner:", user_name),
                    ("Goal:", roadmap.goal),
                    ("Skill Level:", roadmap.skill_level.capitalize()),
                    ("Learning Style:", roadmap.learning_style.capitalize()),
                    ("Hours/Week:", str(roadmap.available_hours_per_week)),
                    ("Target Date:", roadmap.target_date.isoformat()),
                    ("Total Weeks:", str(len(roadmap.weeks))),
                    ("Total Tasks:", str(total_tasks)),
                    ("Est. Hours:", f"{total_hours:.1f}"),
                ],
            )

            # --- Overview ---
            pdf.add_page()
            pdf.add_section_title("Overview")
            completed = sum(
                1 for w in roadmap.weeks
                for t in w.tasks if t.is_completed
            )
            pct = (completed / total_tasks * 100) if total_tasks > 0 else 0
            pdf.add_body_text(
                f"This roadmap contains {len(roadmap.weeks)} weeks of structured learning "
                f"with {total_tasks} tasks totaling {total_hours:.1f} estimated hours.\n\n"
                f"Current Progress: {completed}/{total_tasks} tasks completed ({pct:.1f}%)"
            )

            # --- Weekly Plans ---
            for week in roadmap.weeks:
                pdf.add_page()
                pdf.add_section_title(f"Week {week.week_number}: {week.theme}")

                if week.revision_notes:
                    pdf.add_body_text(week.revision_notes)

                # Task header
                pdf.set_font("Helvetica", "B", 10)
                pdf.set_text_color(80, 80, 80)
                pdf.cell(12, 7, "Day")
                pdf.cell(8, 7, "")
                pdf.cell(100, 7, "Task")
                pdf.cell(30, 7, "Type")
                pdf.cell(0, 7, "Hours", new_x="LMARGIN", new_y="NEXT")
                y = pdf.get_y()
                pdf.set_draw_color(200, 200, 200)
                pdf.line(10, y, 200, y)
                pdf.ln(2)

                for task in week.tasks:
                    # Check if we need a new page
                    if pdf.get_y() > 260:
                        pdf.add_page()

                    pdf.add_task_row(
                        day=task.day_number,
                        title=task.title,
                        task_type=task.task_type,
                        hours=task.estimated_hours,
                        completed=task.is_completed,
                    )

                    # Task description
                    if task.description:
                        pdf.set_font("Helvetica", "I", 9)
                        pdf.set_text_color(120, 120, 120)
                        pdf.set_x(30)
                        desc = task.description[:150]
                        pdf.multi_cell(160, 5, sanitize_text(desc))
                        pdf.ln(1)

            # --- Resources ---
            pdf.add_page()
            pdf.add_section_title("Resources")
            for week in roadmap.weeks:
                resources_found = False
                for task in week.tasks:
                    if task.resources:
                        if not resources_found:
                            pdf.add_subsection(
                                f"Week {week.week_number}: {week.theme}"
                            )
                            resources_found = True

                        for res in task.resources:
                            if isinstance(res, dict):
                                name = res.get("name", res.get("title", ""))
                                url = res.get("url", res.get("link", ""))
                                if name:
                                    pdf.set_font("Helvetica", "", 10)
                                    pdf.set_text_color(40, 40, 40)
                                    pdf.cell(5, 6, "-")
                                    pdf.cell(0, 6, sanitize_text(f" {name}"), new_x="LMARGIN", new_y="NEXT")
                                    if url:
                                        pdf.set_font("Helvetica", "I", 8)
                                        pdf.set_text_color(80, 120, 200)
                                        pdf.set_x(15)
                                        pdf.cell(0, 5, sanitize_text(url), new_x="LMARGIN", new_y="NEXT")
                            elif isinstance(res, str):
                                pdf.set_font("Helvetica", "", 10)
                                pdf.set_text_color(40, 40, 40)
                                pdf.cell(5, 6, "-")
                                pdf.cell(0, 6, sanitize_text(f" {res}"), new_x="LMARGIN", new_y="NEXT")

                if resources_found:
                    pdf.ln(3)

            # --- Recommendations ---
            pdf.add_page()
            pdf.add_section_title("Recommendations")
            recs = self._get_recommendations(roadmap.skill_level)
            for rec in recs:
                pdf.add_body_text(f"  {rec}")

            # Output
            return bytes(pdf.output())

        except AppException:
            raise
        except Exception as e:
            logger.exception(f"PDF export failed for roadmap {roadmap_id}")
            raise AppException(
                f"Failed to export roadmap PDF: {e}", status_code=500,
            )

    async def export_progress_report(
        self, user_id: uuid.UUID, roadmap_id: uuid.UUID,
    ) -> bytes:
        """Generate a progress report PDF."""
        try:
            # Fetch roadmap
            stmt = (
                select(Roadmap)
                .options(
                    selectinload(Roadmap.weeks).selectinload(RoadmapWeek.tasks)
                )
                .where(Roadmap.id == roadmap_id)
            )
            result = await self.db.execute(stmt)
            roadmap = result.scalar_one_or_none()

            if not roadmap:
                raise AppException("Roadmap not found", status_code=404)
            if str(roadmap.user_id) != str(user_id):
                raise AppException("You do not own this roadmap", status_code=403)

            # Fetch user
            user_stmt = select(User).where(User.id == user_id)
            user_result = await self.db.execute(user_stmt)
            user = user_result.scalar_one_or_none()
            user_name = user.full_name if user else "User"

            # Fetch stats
            stats_stmt = select(UserStats).where(UserStats.user_id == user_id)
            stats_result = await self.db.execute(stats_stmt)
            stats = stats_result.scalar_one_or_none()

            # Fetch achievements
            ach_stmt = (
                select(UserAchievement)
                .options(selectinload(UserAchievement.achievement))
                .where(UserAchievement.user_id == user_id)
            )
            ach_result = await self.db.execute(ach_stmt)
            achievements = list(ach_result.scalars().all())

            # Build PDF
            pdf = RoadmapPDF(title=f"Progress Report - {roadmap.title}")
            pdf.alias_nb_pages()

            # --- Cover Page ---
            total_tasks = sum(len(w.tasks) for w in roadmap.weeks)
            completed = sum(
                1 for w in roadmap.weeks for t in w.tasks if t.is_completed
            )
            pct = (completed / total_tasks * 100) if total_tasks > 0 else 0

            pdf.add_cover_page(
                title="Progress Report",
                subtitle=roadmap.title,
                details=[
                    ("Learner:", user_name),
                    ("Report Date:", date.today().isoformat()),
                    ("Progress:", f"{completed}/{total_tasks} ({pct:.1f}%)"),
                    ("Total XP:", str(stats.xp if stats else 0)),
                    ("Level:", str(stats.level if stats else 1)),
                    ("Current Streak:", f"{stats.current_streak if stats else 0} days"),
                ],
            )

            # --- Stats Summary ---
            pdf.add_page()
            pdf.add_section_title("Statistics Summary")

            stats_data = [
                ("Tasks Completed", f"{completed} / {total_tasks}"),
                ("Completion", f"{pct:.1f}%"),
                ("Total XP", str(stats.xp if stats else 0)),
                ("Level", str(stats.level if stats else 1)),
                ("Learning Hours", f"{stats.total_learning_hours:.1f}h" if stats else "0h"),
                ("Current Streak", f"{stats.current_streak if stats else 0} days"),
                ("Longest Streak", f"{stats.longest_streak if stats else 0} days"),
                ("Achievements", str(len(achievements))),
            ]

            pdf.set_font("Helvetica", "", 11)
            for label, value in stats_data:
                pdf.set_text_color(80, 80, 80)
                pdf.cell(70, 8, label)
                pdf.set_text_color(30, 60, 120)
                pdf.set_font("Helvetica", "B", 11)
                pdf.cell(0, 8, value, new_x="LMARGIN", new_y="NEXT")
                pdf.set_font("Helvetica", "", 11)

            # --- Weekly Breakdown ---
            pdf.ln(5)
            pdf.add_section_title("Weekly Breakdown")

            for week in roadmap.weeks:
                w_total = len(week.tasks)
                w_done = sum(1 for t in week.tasks if t.is_completed)
                w_pct = (w_done / w_total * 100) if w_total > 0 else 0

                pdf.set_font("Helvetica", "B", 11)
                pdf.set_text_color(40, 40, 40)
                pdf.cell(50, 7, sanitize_text(f"Week {week.week_number}: {week.theme[:30]}"))

                pdf.set_font("Helvetica", "", 10)
                pdf.set_text_color(80, 80, 80)
                pdf.cell(30, 7, f"{w_done}/{w_total} tasks")

                # Simple progress bar
                bar_x = pdf.get_x()
                bar_y = pdf.get_y() + 2
                bar_width = 60
                bar_height = 4

                pdf.set_fill_color(230, 230, 230)
                pdf.rect(bar_x, bar_y, bar_width, bar_height, "F")

                if w_pct > 0:
                    pdf.set_fill_color(30, 120, 60)
                    pdf.rect(bar_x, bar_y, bar_width * w_pct / 100, bar_height, "F")

                pdf.cell(65, 7, "")
                pdf.set_text_color(30, 60, 120)
                pdf.cell(0, 7, f"{w_pct:.0f}%", new_x="LMARGIN", new_y="NEXT")

            # --- Achievements ---
            if achievements:
                pdf.add_page()
                pdf.add_section_title("Achievements Unlocked")

                for ua in achievements:
                    a = ua.achievement
                    pdf.set_font("Helvetica", "B", 11)
                    pdf.set_text_color(40, 40, 40)
                    pdf.cell(0, 7, sanitize_text(f"{a.icon}  {a.name}"), new_x="LMARGIN", new_y="NEXT")

                    pdf.set_font("Helvetica", "", 9)
                    pdf.set_text_color(100, 100, 100)
                    unlocked = ua.unlocked_at.strftime("%Y-%m-%d") if ua.unlocked_at else ""
                    pdf.cell(0, 5, sanitize_text(f"    {a.description} - Unlocked: {unlocked}"), new_x="LMARGIN", new_y="NEXT")
                    pdf.ln(2)

            return bytes(pdf.output())

        except AppException:
            raise
        except Exception as e:
            logger.exception(f"Progress report failed for roadmap {roadmap_id}")
            raise AppException(
                f"Failed to export progress report: {e}", status_code=500,
            )

    @staticmethod
    def _get_recommendations(skill_level: str) -> list[str]:
        """Get learning recommendations based on skill level."""
        base = [
            "Practice coding daily, even if just for 30 minutes.",
            "Review completed topics weekly to reinforce learning.",
            "Build projects to apply theoretical knowledge.",
            "Join online communities to discuss and learn from others.",
        ]
        if skill_level == "beginner":
            return [
                "Focus on understanding fundamentals before moving to advanced topics.",
                "Don't rush — take time to understand each concept thoroughly.",
                "Use visual learning aids like diagrams and flowcharts.",
                *base,
            ]
        elif skill_level == "intermediate":
            return [
                "Start contributing to open-source projects.",
                "Dive deeper into design patterns and architecture.",
                "Practice system design and problem-solving skills.",
                *base,
            ]
        else:
            return [
                "Focus on mastering advanced algorithms and data structures.",
                "Teach concepts to others to solidify your understanding.",
                "Explore emerging technologies and frameworks.",
                *base,
            ]
