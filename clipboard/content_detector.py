import hashlib
import re
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


CATEGORY_COLORS = {
    "URL": "#38BDF8",
    "Email": "#34D399",
    "Phone": "#FBBF24",
    "Code": "#C084FC",
    "Number": "#FB7185",
    "Short Text": "#22D3EE",
    "Text": "#86EFAC",
    "Image": "#FDBA74",
    "Other": "#94A3B8",
}


def detect_category(text: str) -> str:
    if not text or not isinstance(text, str):
        return "Other"
    value = text.strip()

    if re.match(r"^(https?://|ftp://|www\.)\S+", value, re.IGNORECASE):
        return "URL"
    if re.match(r"^[\w.+-]+@[\w-]+\.[a-zA-Z]{2,}$", value):
        return "Email"
    if re.match(r"^[+\d][\d\s\-()]{6,}$", value):
        return "Phone"
    if re.match(r"^-?\d+(\.\d+)?$", value):
        return "Number"

    code_patterns = (
        r"\bdef \w+\(", r"\bclass \w+", r"\bimport \w+", r"\bfrom \w+ import",
        r"\bfunction\s*\w*\s*\(", r"\bconst \w+\s*=", r"\blet \w+\s*=",
        r"#include\s*[<\"]", r"\bpublic\s+static\s+void\b",
        r"\bif\s*\(.+\)\s*\{", r"\bfor\s*\(.+\)\s*\{",
        r"<[a-zA-Z][^>]*>.*</[a-zA-Z]+>", r"\bSELECT\b.*\bFROM\b",
    )
    if any(re.search(pattern, value, re.IGNORECASE | re.MULTILINE) for pattern in code_patterns):
        return "Code"
    if len(value) < 60 and "\n" not in value:
        return "Short Text"
    return "Text"


@dataclass
class ClipboardItem:
    content: str
    category: Optional[str] = None
    timestamp: Optional[str] = None
    pinned: bool = False
    item_id: Optional[str] = None
    data_type: str = "text"
    image_path: Optional[str] = None

    def __post_init__(self):
        self.category = "Image" if self.data_type == "image" else (self.category or detect_category(self.content))
        self.timestamp = self.timestamp or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.item_id = self.item_id or hashlib.sha1(
            f"{self.content}{self.timestamp}".encode("utf-8")
        ).hexdigest()[:12]

    @property
    def id(self):
        return self.item_id

    def to_dict(self):
        return {
            "id": self.item_id,
            "content": self.content,
            "category": self.category,
            "timestamp": self.timestamp,
            "pinned": self.pinned,
            "data_type": self.data_type,
            "image_path": self.image_path,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            content=data["content"],
            category=data.get("category"),
            timestamp=data.get("timestamp"),
            pinned=data.get("pinned", False),
            item_id=data.get("id"),
            data_type=data.get("data_type", "text"),
            image_path=data.get("image_path"),
        )
