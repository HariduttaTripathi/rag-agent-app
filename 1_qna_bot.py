from dotenv import load_dotenv
load_dotenv()

from langchain_google_genai import ChatGoogleGenerativeAI

import streamlit as st

llm = ChatGoogleGenerativeAI(model = "gemini-2.5-flash")

st.title("Q&A Bot")
st.markdown("Ask me anything!")