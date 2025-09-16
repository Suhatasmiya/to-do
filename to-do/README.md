# To-Do List (Streamlit)

A polished, data-friendly to-do list app built with Streamlit and SQLite, featuring Kanban views, analytics, and smart suggestions.

## Features
- Task CRUD with title, description, status, priority, category, tags, due date
- Kanban board (Todo, In Progress, Done)
- Analytics: counts, completions, overdue, timelines
- Smart suggestions: auto tags & priority (rule-based, no external API)
- CSV export

## Quickstart
1. Create and activate a virtual environment
```
python -m venv .venv
".venv\\Scripts\\activate"
```
2. Install dependencies
```
pip install -r requirements.txt
```
3. Run the app
```
streamlit run app.py
```

## Environment (optional)
Create a `.env` file in the project root to set the app name or theme overrides:
```
APP_NAME="My Todo"
```

## Notes
- Database file `todo.db` will be created automatically in the project folder.
- You can reset data from the sidebar. 