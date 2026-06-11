from tortoise import Tortoise, fields
from tortoise.models import Model


class Application(Model):
    id = fields.IntField(pk=True)
    user_id = fields.CharField(max_length=64)
    job_title = fields.CharField(max_length=255)
    company = fields.CharField(max_length=255, default="")
    location = fields.CharField(max_length=255, default="")
    status = fields.CharField(max_length=20, default="applied")
    ats_score = fields.IntField(default=0)
    cover_letter = fields.TextField(null=True)
    optimized_cv = fields.TextField(null=True)
    interview_questions = fields.JSONField(null=True)
    job_url = fields.CharField(max_length=1024, default="")
    notes = fields.TextField(null=True)
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "applications"


class CVRecord(Model):
    id = fields.IntField(pk=True)
    user_id = fields.CharField(max_length=64)
    filename = fields.CharField(max_length=255)
    original_text = fields.TextField()
    optimized_text = fields.TextField(null=True)
    ats_score = fields.IntField(default=0)
    sections = fields.JSONField(null=True)
    keywords = fields.JSONField(null=True)
    chroma_chunks = fields.IntField(default=0)
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "cv_records"


async def init_db():
    await Tortoise.init(
        db_url="sqlite://app.db",
        modules={"models": ["app.models.database"]},
    )
    await Tortoise.generate_schemas()
    await _migrate()


async def _migrate():
    """generate_schemas only creates tables; add columns introduced later."""
    conn = Tortoise.get_connection("default")
    cols = {r["name"] for r in await conn.execute_query_dict("PRAGMA table_info(applications)")}
    if "notes" not in cols:
        await conn.execute_script("ALTER TABLE applications ADD COLUMN notes TEXT")


async def close_db():
    await Tortoise.close_connections()
