import csv
import io
import json
from typing import Any, Dict, List

from app.models.entities import Internship


class ExportService:
    @staticmethod
    def _format_internships(internships: List[Internship]) -> List[Dict[str, Any]]:
        results = []
        for i in internships:
            results.append(
                {
                    "id": str(i.id),
                    "title": i.title,
                    "company": i.company.name if i.company else None,
                    "location": i.location,
                    "work_mode": i.work_mode,
                    "status": i.status,
                    "opportunity_score": i.opportunity_score,
                    "confidence_score": i.confidence_score,
                    "created_at": i.created_at.isoformat() if i.created_at else None,
                    "recruiter": i.recruiter.name if i.recruiter else None,
                    "linkedin_url": i.raw_post.post_url if i.raw_post else None,
                }
            )
        return results

    @staticmethod
    def export_csv(internships: List[Internship]) -> str:
        formatted = ExportService._format_internships(internships)
        if not formatted:
            return ""

        output = io.StringIO()
        fieldnames = list(formatted[0].keys())
        writer = csv.DictWriter(output, fieldnames=fieldnames)

        writer.writeheader()
        for row in formatted:
            writer.writerow(row)

        return output.getvalue()

    @staticmethod
    def export_json(internships: List[Internship]) -> str:
        formatted = ExportService._format_internships(internships)
        return json.dumps(formatted, indent=2)
