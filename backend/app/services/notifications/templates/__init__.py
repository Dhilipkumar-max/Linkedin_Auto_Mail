import os
from datetime import datetime


def render_template(template_name: str, context: dict) -> str:
    """Simple template renderer replacing {{ key }} with value."""
    current_dir = os.path.dirname(__file__)
    file_path = os.path.join(current_dir, template_name)

    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()

    for key, value in context.items():
        content = content.replace(f"{{{{ {key} }}}}", str(value))

    return content


def build_immediate_notification(internship_data: dict) -> tuple[str, str]:
    """Returns (html, text) rendered templates."""
    context = {
        "title": internship_data.get("title", "N/A"),
        "company": internship_data.get("company", "N/A"),
        "location": internship_data.get("location", "N/A"),
        "recruiter_name": internship_data.get("recruiter_name", "N/A"),
        "recruiter_title": internship_data.get("recruiter_title", ""),
        "summary": internship_data.get("summary", "No AI summary provided."),
        "opportunity_score": internship_data.get("opportunity_score", 0),
        "confidence_score": internship_data.get("confidence_score", 0),
        "apply_link": internship_data.get("apply_link", "#"),
        "linkedin_url": internship_data.get("linkedin_url", "#"),
        "recruiter_linkedin": internship_data.get("recruiter_linkedin", "#"),
        "timestamp": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC"),
    }

    html = render_template("immediate.html", context)
    text = render_template("immediate.txt", context)

    return html, text
