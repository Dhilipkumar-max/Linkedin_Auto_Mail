import re
from typing import Dict, Optional


class DeterministicParser:
    """
    Pure heuristic, regex-based engine to parse internship posts.
    Does not use AI or LLMs.
    """

    @staticmethod
    def normalize_text(text: str) -> str:
        if not text:
            return ""
        # Remove unicode non-breaking spaces and other weird whitespace
        text = re.sub(r"[\u200b\xa0]", " ", text)
        # Collapse multiple spaces
        text = re.sub(r"\s+", " ", text)
        return text.strip()

    @staticmethod
    def extract_url(text: str) -> Optional[str]:
        # Simple URL extraction
        urls = re.findall(r'https?://[^\s<>"\'\]\[]+', text)
        if not urls:
            return None

        # Prefer non-linkedin URLs as application links if multiple exist
        non_li_urls = [u for u in urls if "linkedin.com" not in u.lower()]
        if non_li_urls:
            return non_li_urls[0]

        return urls[0]

    @staticmethod
    def extract_company(text: str, fallback: Optional[str] = None) -> Optional[str]:
        if fallback:
            return DeterministicParser.normalize_text(fallback)

        # Very basic heuristic for free text: "at [Company]"
        match = re.search(
            r"\bat\s+([A-Z][A-Za-z0-9&\-\s]+?)(?:\.|\n|,|\sfor|\srole|\sin)", text
        )
        if match:
            return DeterministicParser.normalize_text(match.group(1))

        return None

    @staticmethod
    def extract_title(text: str) -> str:
        text_lower = text.lower()
        title_patterns = [
            r'((?:[a-zA-Z]+\s+){0,3}(?:intern|internship|co-op|coop))',
        ]

        for pattern in title_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                extracted = match.group(1).strip()
                # Clean up if it's too long (e.g. captured a whole sentence)
                if len(extracted) < 50:
                    return DeterministicParser.normalize_text(extracted).title()

        return "Software Engineering Intern"  # Fallback if totally unstructured but assumed internship

    @staticmethod
    def extract_location(text: str) -> Optional[str]:
        # "Remote"
        if re.search(r"\bremote\b", text, re.IGNORECASE):
            return "Remote"

        # City, ST format
        match = re.search(r"\b([A-Z][a-z]+(?:\s[A-Z][a-z]+)*),\s*([A-Z]{2})\b", text)
        if match:
            return f"{match.group(1)}, {match.group(2)}"

        return None

    def parse(
        self, raw_text: str, company_fallback: Optional[str] = None
    ) -> Dict[str, Optional[str]]:
        normalized = self.normalize_text(raw_text)

        return {
            "title": self.extract_title(normalized),
            "company": self.extract_company(normalized, company_fallback),
            "location": self.extract_location(normalized),
            "apply_link": self.extract_url(normalized),
        }
