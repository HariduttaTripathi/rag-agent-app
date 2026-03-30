import warnings
warnings.filterwarnings("ignore")

from dotenv import load_dotenv
load_dotenv()

from langchain_groq import ChatGroq
from langchain_community.utilities import SQLDatabase
from langchain_community.agent_toolkits import SQLDatabaseToolkit
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.prebuilt import create_react_agent
import streamlit as st
import hashlib
from datetime import datetime

# ------------------ PASSWORD HASH ------------------
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# ------------------ DATABASE ------------------
db = SQLDatabase.from_uri("sqlite:///my_tasks.db")

# USERS TABLE
db.run("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE,
    password TEXT
);
""")

# TASK TABLE (UPDATED)
db.run("""
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT,
    status TEXT CHECK(status IN ('pending', 'in_progress', 'completed')) DEFAULT 'pending',
    priority TEXT CHECK(priority IN ('low','medium','high')) DEFAULT 'medium',
    due_date DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
""")

# ------------------ AUTH UI ------------------
menu = ["Login", "Signup"]
choice = st.sidebar.selectbox("Menu", menu)

username = st.sidebar.text_input("Username")
password = st.sidebar.text_input("Password", type="password")

if choice == "Signup":
    if st.sidebar.button("Create Account"):
        try:
            hashed = hash_password(password)
            db.run(f"INSERT INTO users(username, password) VALUES ('{username}', '{hashed}')")
            st.success("Account created!")
        except:
            st.error("User already exists!")

elif choice == "Login":
    if st.sidebar.button("Login"):
        hashed = hash_password(password)
        result = db.run(f"SELECT * FROM users WHERE username='{username}' AND password='{hashed}'")
        
        if len(result) > 0:
            st.session_state["user"] = username
            st.success("Logged in!")
        else:
            st.error("Invalid credentials")

# 🔒 BLOCK APP IF NOT LOGGED IN
if "user" not in st.session_state:
    st.stop()

# ------------------ LLM ------------------
model = ChatGroq(model="openai/gpt-oss-20b", temperature=0)
toolkit = SQLDatabaseToolkit(db=db, llm=model)
tools = toolkit.get_tools()

# ------------------ PROMPT ------------------
system_prompt = """
You are a task management assistant that interacts with a SQL database containing a 'tasks' table.

TASK RULES:
1. Limit SELECT queries to 10 results max with ORDER BY created_at DESC.
2. After CREATE/UPDATE/DELETE, confirm with a SELECT query.
3. Always include priority and due_date when relevant.

FIELDS:
- priority: low / medium / high
- due_date: YYYY-MM-DD

CRUD OPERATIONS:
CREATE: INSERT INTO tasks(title, description, status, priority, due_date)
READ: SELECT * FROM tasks WHERE ... LIMIT 10
UPDATE: UPDATE tasks SET status=? WHERE id=? OR title=?
DELETE: DELETE FROM tasks WHERE id=? OR title=?

Table schema: id, title, description, status, priority, due_date, created_at.
"""

# ------------------ AGENT ------------------
@st.cache_resource
def get_agent():
    return create_react_agent(
        model=model,
        tools=tools,
        checkpointer=InMemorySaver(),
        prompt=system_prompt
    )

agent = get_agent()

# ------------------ UI ------------------
st.subheader(f"🤖 Taskora – Welcome {st.session_state['user']}")

# 🔔 REMINDERS
today = str(datetime.now().date())
tasks = db.run("SELECT * FROM tasks WHERE due_date IS NOT NULL")

for task in tasks:
    if str(task["due_date"]) == today:
        st.warning(f"⏰ Task due today: {task['title']}")

# ------------------ CHAT HISTORY ------------------
if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    st.chat_message(message["role"]).markdown(message["content"])

# ------------------ INPUT ------------------
prompt = st.chat_input("Ask me to manage your tasks...")

if prompt:
    st.chat_message("user").markdown(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})

    with st.chat_message("ai"):
        with st.spinner("Thinking..."):
            response = agent.invoke(
                {"messages": [{"role": "user", "content": prompt}]},
                {"configurable": {"thread_id": "1"}}
            )
        result = response["messages"][-1].content
        st.markdown(result)

    st.session_state.messages.append({"role": "ai", "content": result})
