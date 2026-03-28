import os
import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel

from database import get_connection, init_db, material_to_dict
from models import CURRICULA, MATERIAL_TYPES, GRADE_LEVELS
import ai_generator

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).parent.parent
# DATA_DIR points to persistent storage (Railway Volume or local fallback)
_data_dir = os.environ.get("DATA_DIR", str(BASE_DIR))
MATERIALS_DIR = Path(_data_dir) / "materials"
FRONTEND_DIR = BASE_DIR / "frontend"

app = FastAPI(title="Teaching Materials Manager", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve uploaded material files
app.mount("/files", StaticFiles(directory=str(MATERIALS_DIR)), name="files")

# Serve frontend
app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.on_event("startup")
def startup():
    MATERIALS_DIR.mkdir(parents=True, exist_ok=True)
    init_db()


# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------
class GenerateRequest(BaseModel):
    curriculum: str
    subject: str
    material_type: str
    topic: str
    grade_level: Optional[str] = ""
    difficulty: str = "medium"
    num_questions: int = 10
    language: str = "English"
    additional_instructions: Optional[str] = ""
    reference_material_ids: Optional[list[int]] = []


class EnhanceRequest(BaseModel):
    material_id: int
    instructions: str


class MaterialUpdate(BaseModel):
    title: Optional[str] = None
    topic: Optional[str] = None
    tags: Optional[list[str]] = None
    notes: Optional[str] = None
    grade_level: Optional[str] = None


# ---------------------------------------------------------------------------
# Meta endpoints
# ---------------------------------------------------------------------------
@app.get("/")
def root():
    index_path = FRONTEND_DIR / "index.html"
    if index_path.exists():
        return HTMLResponse(index_path.read_text(encoding="utf-8"))
    return {"message": "Teaching Materials Manager API"}


@app.get("/api/meta")
def get_meta():
    return {
        "curricula": CURRICULA,
        "material_types": MATERIAL_TYPES,
        "grade_levels": GRADE_LEVELS
    }


# ---------------------------------------------------------------------------
# Materials CRUD
# ---------------------------------------------------------------------------
@app.get("/api/materials")
def list_materials(
    curriculum: Optional[str] = None,
    subject: Optional[str] = None,
    material_type: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = Query(default=100, le=500),
    offset: int = 0
):
    conn = get_connection()
    try:
        conditions = []
        params = []

        if curriculum:
            conditions.append("curriculum = ?")
            params.append(curriculum)
        if subject:
            conditions.append("subject = ?")
            params.append(subject)
        if material_type:
            conditions.append("material_type = ?")
            params.append(material_type)
        if search:
            conditions.append("(title LIKE ? OR topic LIKE ? OR tags LIKE ? OR content LIKE ?)")
            like = f"%{search}%"
            params.extend([like, like, like, like])

        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        query = f"SELECT * FROM materials {where} ORDER BY created_at DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        rows = conn.execute(query, params).fetchall()

        count_query = f"SELECT COUNT(*) FROM materials {where}"
        total = conn.execute(count_query, params[:-2]).fetchone()[0]

        return {
            "total": total,
            "items": [material_to_dict(r) for r in rows]
        }
    finally:
        conn.close()


@app.get("/api/materials/{material_id}")
def get_material(material_id: int):
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM materials WHERE id = ?", (material_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Material not found")
        return material_to_dict(row)
    finally:
        conn.close()


@app.patch("/api/materials/{material_id}")
def update_material(material_id: int, update: MaterialUpdate):
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM materials WHERE id = ?", (material_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Material not found")

        fields = []
        params = []
        if update.title is not None:
            fields.append("title = ?")
            params.append(update.title)
        if update.topic is not None:
            fields.append("topic = ?")
            params.append(update.topic)
        if update.tags is not None:
            fields.append("tags = ?")
            params.append(",".join(update.tags))
        if update.notes is not None:
            fields.append("notes = ?")
            params.append(update.notes)
        if update.grade_level is not None:
            fields.append("grade_level = ?")
            params.append(update.grade_level)

        if not fields:
            return material_to_dict(row)

        fields.append("updated_at = ?")
        params.append(datetime.utcnow().isoformat())
        params.append(material_id)

        conn.execute(f"UPDATE materials SET {', '.join(fields)} WHERE id = ?", params)
        conn.commit()
        row = conn.execute("SELECT * FROM materials WHERE id = ?", (material_id,)).fetchone()
        return material_to_dict(row)
    finally:
        conn.close()


@app.delete("/api/materials/{material_id}")
def delete_material(material_id: int):
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM materials WHERE id = ?", (material_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Material not found")

        # Delete associated file if exists
        if row["file_path"]:
            fp = MATERIALS_DIR / row["file_path"]
            if fp.exists():
                fp.unlink()

        conn.execute("DELETE FROM materials WHERE id = ?", (material_id,))
        conn.commit()
        return {"deleted": True}
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# File upload
# ---------------------------------------------------------------------------
@app.post("/api/materials/upload")
async def upload_material(
    file: UploadFile = File(...),
    title: str = Form(...),
    curriculum: str = Form(...),
    subject: str = Form(...),
    material_type: str = Form(...),
    topic: str = Form(""),
    grade_level: str = Form(""),
    tags: str = Form(""),
    notes: str = Form("")
):
    # Validate curriculum/subject
    if curriculum not in CURRICULA:
        raise HTTPException(status_code=400, detail=f"Invalid curriculum: {curriculum}")
    if subject not in CURRICULA[curriculum]["subjects"]:
        raise HTTPException(status_code=400, detail=f"Invalid subject for curriculum")

    # Save file
    safe_filename = f"{datetime.utcnow().strftime('%Y%m%d%H%M%S')}_{file.filename}"
    folder = Path(curriculum) / subject
    (MATERIALS_DIR / folder).mkdir(parents=True, exist_ok=True)
    rel_path = folder / safe_filename
    abs_path = MATERIALS_DIR / rel_path

    with open(abs_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    # Try to extract text for searchability (txt/md files only)
    content_text = ""
    if file.content_type in ("text/plain", "text/markdown") or str(file.filename).endswith((".txt", ".md")):
        content_text = abs_path.read_text(encoding="utf-8", errors="ignore")

    now = datetime.utcnow().isoformat()
    conn = get_connection()
    try:
        cursor = conn.execute(
            """INSERT INTO materials
               (title, curriculum, subject, grade_level, material_type, topic,
                content, file_path, file_name, tags, notes, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (title, curriculum, subject, grade_level, material_type, topic,
             content_text, str(rel_path), file.filename, tags, notes, now, now)
        )
        conn.commit()
        material_id = cursor.lastrowid
        row = conn.execute("SELECT * FROM materials WHERE id = ?", (material_id,)).fetchone()
        return material_to_dict(row)
    finally:
        conn.close()


@app.get("/api/materials/{material_id}/download")
def download_material(material_id: int):
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM materials WHERE id = ?", (material_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Material not found")
        if not row["file_path"]:
            raise HTTPException(status_code=404, detail="No file attached")
        fp = MATERIALS_DIR / row["file_path"]
        if not fp.exists():
            raise HTTPException(status_code=404, detail="File not found on disk")
        return FileResponse(str(fp), filename=row["file_name"])
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# AI Generation
# ---------------------------------------------------------------------------
@app.post("/api/generate")
def generate_material(req: GenerateRequest):
    if req.curriculum not in CURRICULA:
        raise HTTPException(status_code=400, detail="Invalid curriculum")
    if req.subject not in CURRICULA[req.curriculum]["subjects"]:
        raise HTTPException(status_code=400, detail="Invalid subject")
    if req.material_type not in MATERIAL_TYPES:
        raise HTTPException(status_code=400, detail="Invalid material type")

    # Optionally include existing material content as reference
    existing_content = ""
    if req.reference_material_ids:
        conn = get_connection()
        try:
            for mid in req.reference_material_ids[:3]:  # max 3 references
                row = conn.execute("SELECT content FROM materials WHERE id = ?", (mid,)).fetchone()
                if row and row["content"]:
                    existing_content += row["content"] + "\n\n"
        finally:
            conn.close()

    result = ai_generator.generate_material(
        curriculum=req.curriculum,
        subject=req.subject,
        material_type=req.material_type,
        topic=req.topic,
        grade_level=req.grade_level,
        difficulty=req.difficulty,
        num_questions=req.num_questions,
        language=req.language,
        additional_instructions=req.additional_instructions,
        existing_content=existing_content
    )

    # Save generated material to database
    now = datetime.utcnow().isoformat()
    conn = get_connection()
    try:
        cursor = conn.execute(
            """INSERT INTO materials
               (title, curriculum, subject, grade_level, material_type, topic,
                content, file_path, file_name, tags, notes, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                result["title"],
                req.curriculum,
                req.subject,
                req.grade_level or "",
                req.material_type,
                req.topic,
                result["content"],
                None,
                None,
                ",".join(result["tags"]),
                f"AI generated. Difficulty: {req.difficulty}",
                now,
                now
            )
        )
        conn.commit()
        material_id = cursor.lastrowid
        row = conn.execute("SELECT * FROM materials WHERE id = ?", (material_id,)).fetchone()
        return material_to_dict(row)
    finally:
        conn.close()


@app.post("/api/materials/{material_id}/enhance")
def enhance_material(material_id: int, req: EnhanceRequest):
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM materials WHERE id = ?", (material_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Material not found")
        if not row["content"]:
            raise HTTPException(status_code=400, detail="Material has no text content to enhance")

        enhanced = ai_generator.enhance_material(row["content"], req.instructions)

        conn.execute(
            "UPDATE materials SET content = ?, notes = ?, updated_at = ? WHERE id = ?",
            (enhanced,
             f"{row['notes'] or ''}\n[Enhanced: {req.instructions}]".strip(),
             datetime.utcnow().isoformat(),
             material_id)
        )
        conn.commit()
        row = conn.execute("SELECT * FROM materials WHERE id = ?", (material_id,)).fetchone()
        return material_to_dict(row)
    finally:
        conn.close()


@app.get("/api/suggest-topics")
def suggest_topics(curriculum: str, subject: str, grade_level: str = ""):
    if curriculum not in CURRICULA:
        raise HTTPException(status_code=400, detail="Invalid curriculum")
    topics = ai_generator.suggest_topics(curriculum, subject, grade_level)
    return {"topics": topics}


# ---------------------------------------------------------------------------
# Export material as text file
# ---------------------------------------------------------------------------
@app.get("/api/materials/{material_id}/export")
def export_material(material_id: int):
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM materials WHERE id = ?", (material_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Material not found")
        if not row["content"]:
            raise HTTPException(status_code=400, detail="No text content to export")
        filename = f"{row['title']}.txt".replace("/", "-").replace("\\", "-")
        return FileResponse(
            path=_write_temp_export(row["content"]),
            filename=filename,
            media_type="text/plain"
        )
    finally:
        conn.close()


def _write_temp_export(content: str) -> str:
    import tempfile
    tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8")
    tmp.write(content)
    tmp.close()
    return tmp.name


# ---------------------------------------------------------------------------
# Stats
# ---------------------------------------------------------------------------
@app.get("/api/stats")
def get_stats():
    conn = get_connection()
    try:
        total = conn.execute("SELECT COUNT(*) FROM materials").fetchone()[0]
        by_curriculum = conn.execute(
            "SELECT curriculum, COUNT(*) as count FROM materials GROUP BY curriculum"
        ).fetchall()
        by_type = conn.execute(
            "SELECT material_type, COUNT(*) as count FROM materials GROUP BY material_type"
        ).fetchall()
        return {
            "total": total,
            "by_curriculum": {r["curriculum"]: r["count"] for r in by_curriculum},
            "by_type": {r["material_type"]: r["count"] for r in by_type}
        }
    finally:
        conn.close()
