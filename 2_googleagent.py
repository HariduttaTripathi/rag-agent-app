from dotenv import load_dotenv
load_dotenv()

from langchain_community.utilities import GoogleSerperAPIWrapper
from langchain_core.tools import tool
from langchain_groq import ChatGroq

from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver

# LLM
llm = ChatGroq(model="llama3-70b-8192")

# Tool (modern way)
search = GoogleSerperAPIWrapper()

@tool
def search_tool(query: str) -> str:
    """Search the internet for current information"""
    return search.run(query)

tools = [search_tool]

# ✅ Memory (Checkpointer)
memory = MemorySaver()

# ✅ Create LangGraph agent
agent = create_react_agent(
    llm,
    tools,
    checkpointer=memory
)

# Loop
while True:
    query = input("User: ")

    if query.lower() == "exit":
        print("Exiting the agent. Goodbye!")
        break

    response = agent.invoke(
        {"messages": [("user", query)]},
        config={"configurable": {"thread_id": "1"}}  # ✅ Works now
    )

    print("AI:", response["messages"][-1].content)
