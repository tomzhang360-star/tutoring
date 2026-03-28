import anthropic
import os
from models import CURRICULUM_CONTEXT, CURRICULA, MATERIAL_TYPES

client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))


def _get_curriculum_info(curriculum: str, subject: str) -> str:
    ctx = CURRICULUM_CONTEXT.get(curriculum, {}).get(subject, {})
    if not ctx:
        return f"{curriculum} - {subject}"
    lines = [f"Course: {ctx.get('description', '')}"]
    for key in ("standards", "courses", "topics", "topics_by_grade"):
        if key in ctx:
            val = ctx[key]
            if isinstance(val, dict):
                for grade, topics in val.items():
                    lines.append(f"  {grade}: {topics}")
            else:
                lines.append(f"Topics: {val}")
    return "\n".join(lines)


def generate_material(
    curriculum: str,
    subject: str,
    material_type: str,
    topic: str,
    grade_level: str = "",
    difficulty: str = "medium",
    num_questions: int = 10,
    language: str = "English",
    additional_instructions: str = "",
    existing_content: str = ""
) -> dict:
    """
    Generate teaching material using Claude API.
    Returns dict with 'title', 'content', and 'tags'.
    """
    curriculum_label = CURRICULA.get(curriculum, {}).get("label", curriculum)
    subject_label = CURRICULA.get(curriculum, {}).get("subjects", {}).get(subject, subject)
    type_label = MATERIAL_TYPES.get(material_type, material_type)
    curriculum_info = _get_curriculum_info(curriculum, subject)

    # Build the prompt based on material type
    if material_type in ("TEST", "EXAM", "WORKSHEET"):
        format_instructions = f"""Create {num_questions} questions with:
- A mix of question types appropriate for the course (multiple choice, short answer, free response)
- Clear marking scheme with point values
- Answer key at the end
- Difficulty level: {difficulty}"""
    elif material_type == "HANDOUT":
        format_instructions = """Create a comprehensive teaching handout with:
- Clear learning objectives
- Key concepts explained with examples
- Worked examples (show all steps)
- Practice problems (with answers)
- Summary/key takeaways"""
    elif material_type == "FORMULA_SHEET":
        format_instructions = """Create a formula reference sheet with:
- All key formulas organized by topic
- Brief descriptions of when to use each formula
- Variable definitions
- Units where applicable"""
    else:
        format_instructions = "Create clear, well-organized content appropriate for students."

    existing_context = ""
    if existing_content:
        existing_context = f"\n\nFor reference, here is related existing material:\n---\n{existing_content}\n---\nBuild upon or complement this material without duplicating it."

    prompt = f"""You are an expert {curriculum_label} {subject_label} teacher creating high-quality teaching materials.

Course Information:
{curriculum_info}

Material to Create:
- Type: {type_label}
- Topic: {topic}
- Grade/Level: {grade_level or 'Standard level'}
- Difficulty: {difficulty}
- Output Language: {language}
{additional_instructions and f'- Special Instructions: {additional_instructions}' or ''}
{existing_context}

Format Requirements:
{format_instructions}

Use proper mathematical notation where needed. Write clearly for students at this level.
Use LaTeX notation for math expressions: inline with $...$ and display with $$...$$

Begin the material now (start directly with the content, no preamble):"""

    message = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}]
    )

    content = message.content[0].text

    # Generate a title
    title_prompt = f"Generate a concise, descriptive title (max 10 words) for this {type_label} about '{topic}' for {curriculum_label} {subject_label}. Return ONLY the title, nothing else."
    title_msg = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=50,
        messages=[{"role": "user", "content": title_prompt}]
    )
    title = title_msg.content[0].text.strip().strip('"')

    # Generate tags
    tags_prompt = f"List 5 relevant tags (single words or short phrases) for this material about '{topic}' in {curriculum_label} {subject_label}. Return ONLY a comma-separated list."
    tags_msg = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=100,
        messages=[{"role": "user", "content": tags_prompt}]
    )
    tags = [t.strip() for t in tags_msg.content[0].text.strip().split(",")]

    return {
        "title": title,
        "content": content,
        "tags": tags
    }


def enhance_material(content: str, instructions: str) -> str:
    """Enhance or modify existing material based on instructions."""
    prompt = f"""You are an expert teacher. Enhance or modify the following teaching material based on the instructions provided.

Instructions: {instructions}

Original Material:
---
{content}
---

Provide the enhanced version (start directly with the content):"""

    message = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}]
    )
    return message.content[0].text


def suggest_topics(curriculum: str, subject: str, grade_level: str = "") -> list[str]:
    """Suggest relevant topics for a given curriculum/subject."""
    curriculum_label = CURRICULA.get(curriculum, {}).get("label", curriculum)
    subject_label = CURRICULA.get(curriculum, {}).get("subjects", {}).get(subject, subject)
    curriculum_info = _get_curriculum_info(curriculum, subject)

    prompt = f"""For {curriculum_label} {subject_label}{f' at {grade_level}' if grade_level else ''}, list 15 important topics that a tutor should cover.

Course Info:
{curriculum_info}

Return ONLY a JSON array of topic strings, e.g. ["Topic 1", "Topic 2", ...]"""

    message = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=500,
        messages=[{"role": "user", "content": prompt}]
    )

    import json
    text = message.content[0].text.strip()
    # Extract JSON array from response
    start = text.find("[")
    end = text.rfind("]") + 1
    if start >= 0 and end > start:
        return json.loads(text[start:end])
    return []
