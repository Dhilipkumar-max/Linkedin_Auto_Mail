import re
import urllib.parse
from typing import Dict, Optional


class DeterministicRecruiterExtractor:
    """
    Pure heuristic, regex-based engine to extract recruiter metadata.
    Does not use AI or LLMs.
    """

    @staticmethod
    def extract_public_identifier(url: str) -> Optional[str]:
        if not url:
            return None
        # Extract everything after linkedin.com/in/
        match = re.search(r"linkedin\.com/in/([^/?]+)", url)
        if match:
            return urllib.parse.unquote(match.group(1)).strip()
        return None

    @staticmethod
    def extract_member_id(raw_html: str) -> Optional[str]:
        if not raw_html:
            return None
        # Often member id is baked into a mini-profile URN
        match = re.search(r"urn:li:member:(\d+)", raw_html)
        if match:
            return match.group(1)
        return None

    @staticmethod
    def extract_job_title_from_headline(headline: str) -> Optional[str]:
        if not headline:
            return None

        # Common pattern: "Senior Recruiter at Company | Tech Talent"
        # Split by | or at and grab the first substantive part
        parts = re.split(r"\|| at | @ ", headline, flags=re.IGNORECASE)
        if parts:
            title = parts[0].strip()
            if len(title) > 0 and len(title) < 100:
                return title
        return None

    def extract(
        self, name: str, profile_url: str, raw_html: str, headline_fallback: str = ""
    ) -> Dict[str, Optional[str]]:
        pub_id = self.extract_public_identifier(profile_url)
        member_id = self.extract_member_id(raw_html)
        job_title = self.extract_job_title_from_headline(headline_fallback)

        return {
            "name": name.strip() if name else None,
            "linkedin_profile_url": profile_url.strip() if profile_url else None,
            "public_identifier": pub_id,
            "member_id": member_id,
            "headline": headline_fallback.strip() if headline_fallback else None,
            "job_title": job_title,
            "location": None,  # Usually hard to get deterministically from just post feed HTML without navigating
            "profile_image_url": None,  # Same
            "company": None,  # To be linked from internship company
        }
