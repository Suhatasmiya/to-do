from __future__ import annotations

import re
from datetime import datetime
from typing import Dict, List, Tuple

PRIORITIES = ["Low", "Medium", "High", "Critical"]
STATUSES = ["Todo", "In Progress", "Blocked", "Done"]
DEFAULT_CATEGORIES = ["General", "Work", "School", "Personal", "Errands", "Learning"]


def rule_based_suggest_priority_and_tags(text: str) -> Tuple[str, List[str]]:
	if not text:
		return "Medium", []
	t = text.lower()
	tags: List[str] = []
	priority = "Medium"

	urgent_keywords = ["urgent", "asap", "immediately", "deadline", "today"]
	high_keywords = ["report", "presentation", "assignment", "analysis", "interview"]
	low_keywords = ["idea", "later", "someday", "nice to have"]

	for kw in urgent_keywords:
		if kw in t:
			priority = "Critical"
			tags.append("urgent")
			break

	if priority == "Medium":
		for kw in high_keywords:
			if kw in t:
				priority = "High"
				tags.append("work")
				break

	for kw in low_keywords:
		if kw in t:
			priority = "Low" if priority == "Medium" else priority
			tags.append("later")
			break

	if re.search(r"\bclean|grocer|buy|shop\b", t):
		tags.append("errand")
	if re.search(r"\bstudy|learn|course|class\b", t):
		tags.append("learning")
	if re.search(r"\bgym|run|exercise|health\b", t):
		tags.append("health")

	return priority, sorted(list(set(tags)))


def parse_tags_to_str(tags: List[str]) -> str:
	cleaned = [t.strip().lower() for t in tags if t and t.strip()]
	unique = sorted(list(set(cleaned)))
	return ",".join(unique)


def parse_tags_from_str(s: str | None) -> List[str]:
	if not s:
		return []
	return [t.strip() for t in s.split(",") if t.strip()]


def pretty_date(s: str | None) -> str:
	if not s:
		return ""
	try:
		dt = datetime.fromisoformat(s)
		return dt.strftime("%b %d, %Y")
	except Exception:
		return s


def compute_overdue(due_iso: str | None, status: str) -> bool:
	if not due_iso:
		return False
	try:
		due = datetime.fromisoformat(due_iso)
		return datetime.utcnow() > due and status != "Done"
	except Exception:
		return False 