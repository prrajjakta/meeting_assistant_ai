"""MeetMind screen: Groq for speech-to-text, Gemini for notes."""
import os
from pathlib import Path

import streamlit as st

import core
import main  # your script: transcribe() and extract()

st.set_page_config(page_title="MeetMind", layout="wide")
st.title("MeetMind")

uploaded = st.file_uploader("Meeting recording", type=["mp3", "wav"])
if not uploaded:
    st.stop()

data = uploaded.getvalue()
folder = core.folder_for(uploaded.name, data)
folder.mkdir(parents=True, exist_ok=True)
suffix = Path(uploaded.name).suffix.lower()
audio = folder / f"source{suffix}"
if not audio.exists():
    audio.write_bytes(data)
transcript_file, items_file = folder / "transcript.json", folder / "items.json"

# APIs are only called when you press this button.
if not items_file.exists():
    st.info("No saved notes for this recording. Audio goes to Groq and the transcript to Google.")
    if st.button("Process recording"):
        missing = [k for k in ("GROQ_API_KEY", "GEMINI_API_KEY") if not os.getenv(k)]
        if missing:
            st.error("Missing in .env: " + ", ".join(missing))
            st.stop()
        try:
            with st.spinner("Working..."):
                if not transcript_file.exists():
                    core.write(transcript_file, main.transcribe(audio))
                transcript = core.read(transcript_file)
                if not transcript:
                    st.error("No speech found.")
                    st.stop()
                core.write(items_file, main.extract(transcript))
        except (Exception, SystemExit) as error:
            st.error(f"Processing failed: {error}. A finished transcript is kept, so try again later.")
            st.stop()
        st.rerun()
    st.stop()

lines = core.read(transcript_file)
review = core.load_review(folder)

def save():
    core.save_review(folder, review)

player = st.empty()
start, end = st.session_state.get(f"play-{folder.name}", (0, None))
player.audio(str(audio), format="audio/mpeg" if suffix == ".mp3" else "audio/wav",
             start_time=start, end_time=end, autoplay=end is not None)

left, right = st.columns([3, 2])
with left:
    st.subheader("Transcript")
    with st.container(height=600):
        for line in lines:
            st.markdown(f"**[{line['id']}] {main.stamp(line['start'])}** {line['text']}")

with right:
    for group, heading in zip(core.GROUPS, ("Action items", "Decisions", "Open questions")):
        st.subheader(heading)
        visible = [i for i in review[group] if not i.get("deleted")]
        if not visible:
            st.info("None found.")
        for item in visible:
            key = item["uid"]
            field = "task" if group == "action_items" else "text"
            with st.expander(item[field] or "Untitled"):
                before = dict(item)
                item[field] = st.text_area(field.title(), item[field], key=f"{key}-text")
                if group == "action_items":
                    item["owner"] = st.text_input("Owner", item["owner"], key=f"{key}-owner") or "unknown"
                    item["deadline"] = st.text_input("Deadline", item["deadline"], key=f"{key}-deadline") or "unknown"
                    item["status"] = st.selectbox("Status", ["active", "cancelled"],
                        index=int(item["status"] == "cancelled"), key=f"{key}-status")
                item["approved"] = st.checkbox("Approved", item["approved"], key=f"{key}-ok")
                if item != before:
                    save()
                    st.rerun()
                evidence = [l for l in lines if l["id"] in item["lines"]]
                for line in evidence:
                    st.caption(f"[{line['id']}] {line['text']}")
                if evidence and st.button("Play", key=f"{key}-play"):
                    st.session_state[f"play-{folder.name}"] = (
                        int(min(l["start"] for l in evidence)), int(max(l["end"] for l in evidence)) + 1)
                    st.rerun()
                if st.button("Delete", key=f"{key}-delete"):
                    item["deleted"] = True
                    save()
                    st.rerun()
        for item in review[group]:
            label = item.get("task") or item.get("text", "")
            if item.get("deleted") and st.button(f"Restore: {label[:40]}", key=f"{item['uid']}-restore"):
                item["deleted"] = False
                save()
                st.rerun()
    st.subheader("Follow-up message")
    st.code(core.follow_up(review), language=None, wrap_lines=True)
