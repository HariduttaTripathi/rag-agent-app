## LLM
## TOOL- GOOGLE SERCH TOOL
## ✅ Memory (Checkpointer)
##AGENT
## STREAMING
## WEB INTERFACE

from dotenv import load_dotenv
load_dotenv()

from langchain_groq import ChatGroq
from langchain_community.utilities import GoogleSerperAPIWrapper
from langchain_community.tools import Tool
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver
import streamlit as st

llm = ChatGroq(model="llama3-70b-8192")  # ✅ Valid Groq model name
search = GoogleSerperAPIWrapper()

# ✅ Wrap search.run as a proper Tool
tools = [
    Tool(
        name="Search",
        func=search.run,
        description="Useful for searching the web for current information."
    )
]

if "memory" not in st.session_state:
    st.session_state.memory = MemorySaver()
    st.session_state.history = []

# ✅ create_react_agent, not create_agent
agent = create_react_agent(
    model=llm,
    tools=tools,
    checkpointer=st.session_state.memory,
    prompt="You are a helpful assistant that answers questions using the tools provided. Always use the tools when necessary to get up-to-date information."
)

##### BUILDING WEB INTERFACE CODE
st.subheader("QuickAnswer - superfast as of thoughts")

# ✅ Fixed history loop
for message in st.session_state.history:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

query = st.chat_input("ASK Anything ?")

# ✅ Everything inside if query block
if query:
    st.chat_message("user").markdown(query)
    st.session_state.history.append({"role": "user", "content": query})

    response = agent.invoke(
        {"messages": [{"role": "user", "content": query}]},
        config={"configurable": {"thread_id": "1"}}
    )
    answer = response["messages"][-1].content

    st.chat_message("ai").markdown(answer)
    st.session_state.history.append({"role": "ai", "content": answer})