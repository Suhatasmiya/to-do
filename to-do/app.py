from __future__ import annotations

import os
from datetime import datetime, timedelta
from typing import List, Dict, Any

import pandas as pd
import plotly.express as px
import streamlit as st

from db import init_db, list_tasks, create_task, update_task, delete_task, reset_db
from utils import PRIORITIES, STATUSES, DEFAULT_CATEGORIES, rule_based_suggest_priority_and_tags, parse_tags_from_str, parse_tags_to_str, pretty_date, compute_overdue

# ------------- App Config -------------
st.set_page_config(
	page_title=os.getenv("APP_NAME", "✨ To-Do List"),
	page_icon="📝",
	layout="wide",
	initial_sidebar_state="expanded",
)

# Subtle CSS polish
st.markdown(
	"""
	<style>
		.small-muted { color: #6b7280; font-size: 0.85rem; }
		.tag { background: #f3f4f6; padding: 4px 8px; margin-right: 6px; border-radius: 999px; display: inline-block; }
		.overdue { color: #b91c1c; font-weight: 600; }
	</style>
	""",
	unsafe_allow_html=True,
)

# ------------- Init DB -------------
init_db()

# ------------- Sidebar -------------
st.sidebar.header("Controls")
with st.sidebar.expander("Add Task", expanded=True):
	title = st.text_input("Title", placeholder="Write a clear, actionable task")
	description = st.text_area("Description", placeholder="Details, context, links…")
	rec_priority, rec_tags = rule_based_suggest_priority_and_tags(f"{title} {description}")
	col_a, col_b = st.columns(2)
	with col_a:
		status = st.selectbox("Status", options=STATUSES, index=0)
		priority = st.selectbox("Priority", options=PRIORITIES, index=PRIORITIES.index(rec_priority))
	with col_b:
		category = st.selectbox("Category", options=DEFAULT_CATEGORIES, index=0)
		due_date = st.date_input("Due date", value=None)
	tags = st.text_input("Tags (comma)", value=",".join(rec_tags))
	col_time1, col_time2 = st.columns(2)
	with col_time1:
		estimated = st.number_input("Est. minutes", min_value=0, value=0, step=5)
	with col_time2:
		actual = st.number_input("Actual minutes", min_value=0, value=0, step=5)
	add_clicked = st.button("➕ Add Task", use_container_width=True, type="primary")
	if add_clicked and title.strip():
		create_task(
			{
				"title": title.strip(),
				"description": description.strip(),
				"status": status,
				"priority": priority,
				"category": category,
				"tags": tags.strip(),
				"due_date": datetime.combine(due_date, datetime.min.time()).isoformat() if due_date else None,
				"estimated_minutes": int(estimated) or None,
				"actual_minutes": int(actual) or None,
			}
		)
		st.experimental_rerun()

with st.sidebar.expander("Filters", expanded=False):
	all_tasks = list_tasks()
	all_tags = sorted({t for row in all_tasks for t in parse_tags_from_str(row.get("tags"))})
	f_status = st.multiselect("Status", STATUSES, default=STATUSES)
	f_priority = st.multiselect("Priority", PRIORITIES, default=PRIORITIES)
	f_category = st.multiselect("Category", DEFAULT_CATEGORIES, default=DEFAULT_CATEGORIES)
	f_tags = st.multiselect("Tags", options=all_tags, default=all_tags)
	f_search = st.text_input("Search", placeholder="title or description…")

with st.sidebar.expander("Data", expanded=False):
	colx, coly = st.columns(2)
	with colx:
		if st.button("🔄 Refresh", use_container_width=True):
			st.experimental_rerun()
	with coly:
		if st.button("🧹 Reset (wipe all)", use_container_width=True):
			reset_db()
			st.experimental_rerun()

# ------------- Main -------------
st.title("📝 To-Do List")
st.caption("Plan, act, and analyze your tasks — designed for data-savvy users.")

rows = list_tasks()

# Apply filters
if any([f_search, f_status != STATUSES, f_priority != PRIORITIES, f_category != DEFAULT_CATEGORIES, f_tags]):
	def _match(r: Dict[str, Any]) -> bool:
		if r["status"] not in f_status:
			return False
		if r["priority"] not in f_priority:
			return False
		if r.get("category", "General") not in f_category:
			return False
		row_tags = set(parse_tags_from_str(r.get("tags")))
		if f_tags and not row_tags.issuperset(set(f_tags)) and not (set(f_tags) & row_tags):
			return False
		if f_search:
			needle = f_search.lower()
			if needle not in (r.get("title", "") + " " + r.get("description", "")).lower():
				return False
		return True
	rows = [r for r in rows if _match(r)]

# Metrics
todo_count = sum(1 for r in rows if r["status"] == "Todo")
inprog_count = sum(1 for r in rows if r["status"] == "In Progress")
done_count = sum(1 for r in rows if r["status"] == "Done")
overdue_count = sum(1 for r in rows if compute_overdue(r.get("due_date"), r["status"]))

m1, m2, m3, m4 = st.columns(4)
with m1:
	st.metric("Todo", todo_count)
with m2:
	st.metric("In Progress", inprog_count)
with m3:
	st.metric("Done", done_count)
with m4:
	st.metric("Overdue", overdue_count, help="Not done and past due date")

st.divider()

# ------------- Kanban Board -------------
st.subheader("Kanban")
kanban_cols = st.columns(4)
status_to_col = {"Todo": 0, "In Progress": 1, "Blocked": 2, "Done": 3}

for status_name, col_idx in status_to_col.items():
	with kanban_cols[col_idx]:
		st.markdown(f"#### {status_name}")
		st.container(border=True)
		with st.container():
			for r in [x for x in rows if x["status"] == status_name]:
				overdue = compute_overdue(r.get("due_date"), r["status"]) 
				with st.container(border=True):
					st.markdown(f"**{r['title']}**")
				if r.get("description"):
					st.markdown(f"<span class='small-muted'>{r['description']}</span>", unsafe_allow_html=True)
				cols_info = st.columns(3)
				with cols_info[0]:
					st.caption(f"Priority: {r['priority']}")
				with cols_info[1]:
					st.caption(f"Category: {r.get('category','')}")
				with cols_info[2]:
					dd = pretty_date(r.get("due_date"))
					st.caption(f"Due: {'❗' if overdue else ''}{dd}")
				row_tags = parse_tags_from_str(r.get("tags"))
				if row_tags:
					st.write(" ".join([f"<span class='tag'>#{t}</span>" for t in row_tags]), unsafe_allow_html=True)
				c1, c2, c3, c4 = st.columns([1,1,1,1])
				if c1.button("▶ Move", key=f"mv_{r['id']}"):
					next_status_idx = (STATUSES.index(r["status"]) + 1) % len(STATUSES)
					update_task(r["id"], {"status": STATUSES[next_status_idx], "completed_at": datetime.utcnow().isoformat() if STATUSES[next_status_idx]=="Done" else None})
					st.experimental_rerun()
				if c2.button("✏ Edit", key=f"ed_{r['id']}"):
					with st.modal(f"Edit Task #{r['id']}"):
						ntitle = st.text_input("Title", value=r["title"]) 
						ndesc = st.text_area("Description", value=r.get("description", ""))
						cc1, cc2 = st.columns(2)
						with cc1:
							nstatus = st.selectbox("Status", STATUSES, index=STATUSES.index(r["status"]))
							npriority = st.selectbox("Priority", PRIORITIES, index=PRIORITIES.index(r["priority"]))
						with cc2:
							ncategory = st.selectbox("Category", DEFAULT_CATEGORIES, index=max(0, DEFAULT_CATEGORIES.index(r.get("category", "General")) if r.get("category") in DEFAULT_CATEGORIES else 0))
							ndue = st.date_input("Due date", value=datetime.fromisoformat(r["due_date"]).date() if r.get("due_date") else None)
						nest, nact = st.columns(2)
						with nest:
							nestimated = st.number_input("Est. minutes", min_value=0, value=int(r.get("estimated_minutes") or 0), step=5)
						with nact:
							nactual = st.number_input("Actual minutes", min_value=0, value=int(r.get("actual_minutes") or 0), step=5)
						t = parse_tags_from_str(r.get("tags"))
						n_tags_str = st.text_input("Tags (comma)", value=",".join(t))
						col_save, col_del, col_close = st.columns([1,1,1])
						if col_save.button("💾 Save", use_container_width=True):
							payload = {
								"title": ntitle.strip() or r["title"],
								"description": ndesc.strip(),
								"status": nstatus,
								"priority": npriority,
								"category": ncategory,
								"tags": n_tags_str.strip(),
								"due_date": datetime.combine(ndue, datetime.min.time()).isoformat() if ndue else None,
								"estimated_minutes": int(nestimated) or None,
								"actual_minutes": int(nactual) or None,
								"completed_at": datetime.utcnow().isoformat() if nstatus == "Done" else None,
							}
							update_task(r["id"], payload)
							st.experimental_rerun()
						if col_del.button("🗑 Delete", use_container_width=True):
							delete_task(r["id"])
							st.experimental_rerun()
						if col_close.button("✖ Close", use_container_width=True):
							st.experimental_rerun()
				if c3.button("✔ Done", key=f"dn_{r['id']}"):
					update_task(r["id"], {"status": "Done", "completed_at": datetime.utcnow().isoformat()})
					st.experimental_rerun()
				if c4.button("🗑 Delete", key=f"rm_{r['id']}"):
					delete_task(r["id"])
					st.experimental_rerun()

st.divider()

# ------------- Analytics -------------
st.subheader("Analytics")
if rows:
	df = pd.DataFrame(rows)
	# Derived fields
	df["created_date"] = pd.to_datetime(df["created_at"]).dt.date
	df["completed_date"] = pd.to_datetime(df["completed_at"]).dt.date

	colA, colB = st.columns([2,1])
	with colA:
		by_status = df.groupby("status")["id"].count().reset_index().rename(columns={"id": "count"})
		fig1 = px.bar(by_status, x="status", y="count", color="status", title="Tasks by Status", color_discrete_sequence=px.colors.qualitative.Set2)
		st.plotly_chart(fig1, use_container_width=True)
		
		by_priority = df.groupby("priority")["id"].count().reset_index().rename(columns={"id": "count"})
		fig2 = px.pie(by_priority, names="priority", values="count", title="Priority Mix", color_discrete_sequence=px.colors.sequential.RdBu)
		st.plotly_chart(fig2, use_container_width=True)
	with colB:
		last14 = (pd.Timestamp.utcnow().date() - pd.to_timedelta(13, unit="D"))
		timeline = (
			df[df["created_date"] >= last14]
			.groupby("created_date")["id"].count()
			.reindex(pd.date_range(last14, pd.Timestamp.utcnow().date()), fill_value=0)
			.reset_index()
			.rename(columns={"index": "date", "id": "created"})
		)
		comp = (
			df.dropna(subset=["completed_date"]).groupby("completed_date")["id"].count()
			.reindex(pd.date_range(last14, pd.Timestamp.utcnow().date()), fill_value=0)
			.reset_index()
			.rename(columns={"index": "date", "id": "completed"})
		)
		merged = pd.merge(timeline, comp, on="date", how="left").fillna(0)
		fig3 = px.line(merged, x="date", y=["created", "completed"], markers=True, title="Last 14 Days Activity")
		st.plotly_chart(fig3, use_container_width=True)

	st.caption("Export your data for analysis:")
	csv = df.to_csv(index=False).encode("utf-8")
	st.download_button("⬇ Download CSV", data=csv, file_name="tasks.csv", mime="text/csv")
else:
	st.info("No tasks yet. Add some from the sidebar to see analytics.") 