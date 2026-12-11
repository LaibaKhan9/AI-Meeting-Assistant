
import streamlit as st
import os
import json
from dotenv import load_dotenv
from groq import Groq

# Load API key
load_dotenv()
api_key = os.getenv("GROQ_API_KEY")

st.title("AI Meeting Notes to Action Items Agent")
st.write("Convert meeting notes into decisions and action items.")

if not api_key:
    st.error("Groq API key not found. Please check your .env file.")
    st.stop()

client = Groq(api_key=api_key)

# Store chat history
if "chat_history" not in st.session_state:
    st.session_state["chat_history"] = []

# File Upload Feature
st.subheader("Upload Meeting Transcript")

uploaded_file = st.file_uploader(
    "Choose a text file",
    type=["txt"]
)

if uploaded_file is not None:
    if st.button("Load Uploaded File"):
        uploaded_text = uploaded_file.getvalue().decode(
            "utf-8", errors="replace"
        )
        st.session_state["meeting_transcript"] = uploaded_text
        st.success("File loaded successfully!")

# Meeting Notes Input
transcript = st.text_area(
    "Enter your meeting notes:",
    height=200,
    placeholder="Write or paste your meeting transcript here...",
    key="meeting_transcript"
)

# Analyze Meeting
if st.button("Analyze Meeting"):
    if transcript.strip():
        with st.spinner("Analyzing meeting..."):
            try:
                response = client.chat.completions.create(
                    model="openai/gpt-oss-20b",
                    messages=[
                        {
                            "role": "system",
                            "content": """
                            Extract meeting information.
                            Return only valid JSON with these keys:
                            summary, decisions, action_items.
                            Each action item must contain:
                            task, owner, deadline.
                            If owner or deadline is missing, write
                            Not specified. Do not invent information.
                            """
                        },
                        {
                            "role": "user",
                            "content": transcript
                        }
                    ],
                    response_format={"type": "json_object"}
                )

                result = json.loads(
                    response.choices[0].message.content
                )

                # Validate JSON
                if not isinstance(result, dict):
                    raise ValueError("Invalid JSON object.")

                required_keys = [
                    "summary",
                    "decisions",
                    "action_items"
                ]

                for key in required_keys:
                    if key not in result:
                        raise ValueError(f"Missing field: {key}")

                if not isinstance(result["summary"], str):
                    raise ValueError("Summary must be text.")

                if not isinstance(result["decisions"], list):
                    raise ValueError("Decisions must be a list.")

                if not isinstance(result["action_items"], list):
                    raise ValueError("Action items must be a list.")

                for item in result["action_items"]:
                    if not isinstance(item, dict):
                        raise ValueError("Invalid action item.")

                    for field in ["task", "owner", "deadline"]:
                        if field not in item:
                            raise ValueError(
                                f"Missing field: {field}"
                            )

                st.session_state["result"] = result
                st.session_state["tasks"] = []

                # Add messages to chat history
                st.session_state["chat_history"].append({
                    "role": "user",
                    "content": transcript
                })

                assistant_message = (
                    f"Meeting Summary:\n{result['summary']}\n\n"
                    f"Decisions:\n{result['decisions']}\n\n"
                    f"Action Items:\n{result['action_items']}"
                )

                st.session_state["chat_history"].append({
                    "role": "assistant",
                    "content": assistant_message
                })

            except Exception as e:
                st.error(f"Error: {e}")
    else:
        st.warning("Please enter meeting notes first.")

# Chat Interface
st.subheader("Meeting Assistant Chat")

for message in st.session_state["chat_history"]:
    with st.chat_message(message["role"]):
        st.write(message["content"])

# Display Results
if "result" in st.session_state:
    result = st.session_state["result"]

    st.subheader("Meeting Summary")
    st.write(result["summary"])

    st.subheader("Decisions")
    st.write(result["decisions"])

    st.subheader("Action Items")
    st.write(result["action_items"])

    st.subheader("Structured JSON")
    st.json(result)

    # Mock Task Creation Tool
    def create_task(task, owner, deadline):
        return {
            "Task": task,
            "Owner": owner,
            "Deadline": deadline,
            "Status": "Created"
        }

    if st.button("Create Tasks"):
        if not st.session_state["tasks"]:
            for item in result["action_items"]:
                task = create_task(
                    item["task"],
                    item["owner"],
                    item["deadline"]
                )
                st.session_state["tasks"].append(task)

        st.success("Tasks created successfully!")

    if st.session_state["tasks"]:
        st.subheader("Created Tasks")
        st.write(st.session_state["tasks"])
