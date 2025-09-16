from __future__ import annotations

from datetime import datetime
from typing import List, Optional, Dict, Any

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

DB_PATH = "todo.db"


def get_engine() -> Engine:
	return create_engine(f"sqlite+pysqlite:///{DB_PATH}", echo=False, future=True)


def init_db() -> None:
	engine = get_engine()
	with engine.begin() as conn:
		conn.execute(
			text(
				"""
				CREATE TABLE IF NOT EXISTS tasks (
					id INTEGER PRIMARY KEY AUTOINCREMENT,
					title TEXT NOT NULL,
					description TEXT,
					status TEXT NOT NULL DEFAULT 'Todo',
					priority TEXT NOT NULL DEFAULT 'Medium',
					category TEXT,
					tags TEXT,
					due_date TEXT,
					estimated_minutes INTEGER,
					actual_minutes INTEGER,
					created_at TEXT NOT NULL,
					updated_at TEXT NOT NULL,
					completed_at TEXT
				);
				"""
			)
		)


def now_iso() -> str:
	return datetime.utcnow().isoformat()


def list_tasks() -> List[Dict[str, Any]]:
	engine = get_engine()
	with engine.begin() as conn:
		rows = conn.execute(text("SELECT * FROM tasks ORDER BY created_at DESC")).mappings().all()
		return [dict(r) for r in rows]


def get_task(task_id: int) -> Optional[Dict[str, Any]]:
	engine = get_engine()
	with engine.begin() as conn:
		row = conn.execute(text("SELECT * FROM tasks WHERE id = :id"), {"id": task_id}).mappings().first()
		return dict(row) if row else None


def create_task(data: Dict[str, Any]) -> int:
	engine = get_engine()
	now = now_iso()
	payload = {
		"title": data.get("title", "Untitled"),
		"description": data.get("description", ""),
		"status": data.get("status", "Todo"),
		"priority": data.get("priority", "Medium"),
		"category": data.get("category", "General"),
		"tags": data.get("tags", ""),
		"due_date": data.get("due_date"),
		"estimated_minutes": data.get("estimated_minutes"),
		"actual_minutes": data.get("actual_minutes"),
		"created_at": now,
		"updated_at": now,
		"completed_at": data.get("completed_at"),
	}
	with engine.begin() as conn:
		res = conn.execute(
			text(
				"""
				INSERT INTO tasks (
					title, description, status, priority, category, tags, due_date,
					estimated_minutes, actual_minutes, created_at, updated_at, completed_at
				) VALUES (
					:title, :description, :status, :priority, :category, :tags, :due_date,
					:estimated_minutes, :actual_minutes, :created_at, :updated_at, :completed_at
				);
				"""
			),
			payload,
		)
		new_id = res.lastrowid
	return int(new_id)


def update_task(task_id: int, data: Dict[str, Any]) -> None:
	engine = get_engine()
	data = {**data, "updated_at": now_iso()}
	set_parts = []
	params: Dict[str, Any] = {"id": task_id}
	for key, value in data.items():
		set_parts.append(f"{key} = :{key}")
		params[key] = value
	set_sql = ", ".join(set_parts)
	with engine.begin() as conn:
		conn.execute(text(f"UPDATE tasks SET {set_sql} WHERE id = :id"), params)


def delete_task(task_id: int) -> None:
	engine = get_engine()
	with engine.begin() as conn:
		conn.execute(text("DELETE FROM tasks WHERE id = :id"), {"id": task_id})


def reset_db() -> None:
	engine = get_engine()
	with engine.begin() as conn:
		conn.execute(text("DROP TABLE IF EXISTS tasks"))
	init_db() 