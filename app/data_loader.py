"""
data_loader.py
--------------
Loads and cleans SHL catalog JSON and converts it
into valid Assessment objects.
"""

import json
import os
from typing import List
from app.models import Assessment


CATALOG_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "shl_catalog.json")


def load_catalog() -> List[Assessment]:
    catalog_path = os.path.abspath(CATALOG_PATH)

    if not os.path.exists(catalog_path):
        raise FileNotFoundError(f"SHL catalog not found at: {catalog_path}")

    with open(catalog_path, "r", encoding="utf-8") as f:
        raw_data = json.load(f)

    assessments = []

    for item in raw_data:
        try:
            cleaned = transform_item(item)
            assessment = Assessment(**cleaned)
            assessments.append(assessment)

        except Exception as e:
            print(f"[DataLoader] Skipping '{item.get('name', '?')}' → {e}")

    print(f"✅ Loaded {len(assessments)} valid assessments")
    return assessments


# 🔥 TRANSFORM YOUR RAW DATA INTO REQUIRED FORMAT
def transform_item(item: dict) -> dict:
    return {
        "name": item.get("name", ""),

        # FIX: link → url
        "url": item.get("link", ""),

        # FIX: keys → test_type
        "test_type": extract_test_type(item),

        # AUTO-GENERATE SKILLS
        "skills": extract_skills(item),

        "description": item.get("description", ""),

        # FIX: job_levels → level
        "level": normalize_level(item)
    }


# 🔧 Extract test type
def extract_test_type(item):
    keys = item.get("keys", [])

    if not keys:
        return "K"

    first = keys[0].lower()

    if "personality" in first or "behavior" in first:
        return "P"
    elif "ability" in first:
        return "A"
    else:
        return "K"


# 🔧 Extract skills from description
def extract_skills(item):
    desc = item.get("description", "").lower()

    keywords = [
        "java", "python", "sql", "excel", "data",
        "analysis", "sales", "marketing", "sap",
        "cloud", "aws", "testing"
    ]

    skills = [k for k in keywords if k in desc]

    return skills if skills else ["general"]


# 🔧 Normalize level
def normalize_level(item):
    levels = item.get("job_levels", [])

    if not levels:
        return "entry"

    lvl = levels[0].lower()

    if "entry" in lvl:
        return "entry"
    elif "mid" in lvl:
        return "mid"
    else:
        return "senior"