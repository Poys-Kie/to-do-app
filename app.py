import json
import os
import uuid
from datetime import datetime, date, time

import streamlit as st
from streamlit_autorefresh import st_autorefresh

st.set_page_config(page_title="Smart To-Do App", page_icon="✅")

TASKS_FILE = "tasks.json"


def load_tasks():
    if os.path.exists(TASKS_FILE):
        with open(TASKS_FILE, "r") as f:
            tasks = json.load(f)
        for task in tasks:
            if "due" not in task:
                task["due"] = datetime.now().isoformat()
            if "id" not in task:
                task["id"] = uuid.uuid4().hex
        return tasks
    return []


def save_tasks():
    with open(TASKS_FILE, "w") as f:
        json.dump(st.session_state.tasks, f)


def initialize_tasks():
    if "tasks" not in st.session_state:
        st.session_state.tasks = load_tasks()


def add_task(task_text, due_date, due_time):
    if task_text.strip():
        due_datetime = datetime.combine(due_date, due_time)
        st.session_state.tasks.append({
            "id": uuid.uuid4().hex,
            "task": task_text,
            "completed": False,
            "due": due_datetime.isoformat()
        })
        save_tasks()
        st.success("Task added successfully!")
    else:
        st.warning("Please enter a task before adding.")


def get_filtered_tasks(filter_option):
    filtered = []
    for index, task in enumerate(st.session_state.tasks):
        if filter_option == "All":
            filtered.append((index, task))
        elif filter_option == "Completed" and task["completed"]:
            filtered.append((index, task))
        elif filter_option == "Pending" and not task["completed"]:
            filtered.append((index, task))
    return filtered


def show_due_alerts():
    now = datetime.now()
    for task in st.session_state.tasks:
        if task["completed"]:
            continue
        due = datetime.fromisoformat(task["due"])
        if due <= now:
            st.warning(f"⏰ '{task['task']}' should start now! (was due {due.strftime('%b %d, %I:%M %p')})")


def send_browser_notifications():
    tasks_data = [
        {"id": t["id"], "task": t["task"], "due": t["due"], "completed": t["completed"]}
        for t in st.session_state.tasks
    ]
    tasks_json = json.dumps(tasks_data)

    js_code = f"""
    <script>
    const tasks = {tasks_json};

    function getNotified() {{
        try {{
            return JSON.parse(localStorage.getItem("notifiedTaskIds") || "[]");
        }} catch (e) {{
            return [];
        }}
    }}

    function saveNotified(ids) {{
        localStorage.setItem("notifiedTaskIds", JSON.stringify(ids));
    }}

    function checkTasks() {{
        const notified = new Set(getNotified());
        const now = new Date();
        let changed = false;

        tasks.forEach(t => {{
            if (t.completed) return;
            const due = new Date(t.due);
            if (due <= now && !notified.has(t.id)) {{
                window.alert("⏰ Task reminder: " + t.task + " should start now!");
                notified.add(t.id);
                changed = true;
            }}
        }});

        if (changed) {{
            saveNotified(Array.from(notified));
        }}
    }}

    checkTasks();
    if (!window._todoNotifyInterval) {{
        window._todoNotifyInterval = setInterval(checkTasks, 5000);
    }}
    </script>
    """
    st.iframe(js_code, height=1)


def display_tasks(tasks_to_show):
    if not tasks_to_show:
        st.info("No matching tasks found.")
        return

    for index, item in tasks_to_show:
        due = datetime.fromisoformat(item["due"])
        col1, col2, col3 = st.columns([6, 2, 2])

        with col1:
            label = f"{item['task']} — {due.strftime('%b %d, %I:%M %p')}"
            completed = st.checkbox(
                label,
                value=item["completed"],
                key=f"task_{index}"
            )
            if completed != item["completed"]:
                st.session_state.tasks[index]["completed"] = completed
                save_tasks()

        with col2:
            st.write("Done" if item["completed"] else "Pending")

        with col3:
            if st.button("Delete", key=f"delete_{index}"):
                st.session_state.tasks.pop(index)
                save_tasks()
                st.rerun()


def main():
    st.title("✅ Smart To-Do App")

    initialize_tasks()

    # Rerun the app every 15 seconds so due-task alerts can appear
    # even if the user isn't actively clicking anything.
    st_autorefresh(interval=15000, key="due_check_refresh")

    send_browser_notifications()
    show_due_alerts()

    with st.form("add_task_form", clear_on_submit=True):
        col_task, col_date, col_time, col_btn = st.columns([4, 2, 2, 1.3])
        with col_task:
            new_task = st.text_input(
                "Task", placeholder="Enter a new task", label_visibility="collapsed"
            )
        with col_date:
            new_date = st.date_input("Date", value=date.today(), label_visibility="collapsed")
        with col_time:
            new_time = st.time_input("Time", value=time(9, 0), label_visibility="collapsed")
        with col_btn:
            submitted = st.form_submit_button("Add Task", use_container_width=True)
        if submitted:
            add_task(new_task, new_date, new_time)

    filter_option = st.radio(
        "Filter tasks", ["All", "Pending", "Completed"],
        horizontal=True, label_visibility="collapsed"
    )

    filtered_tasks = get_filtered_tasks(filter_option)
    display_tasks(filtered_tasks)


if __name__ == "__main__":
    main()
