"""MeetMind screen: Sarvam (Saaras v4 + Mayura + Bulbul v3) + Gemini for evidence-backed notes."""
import os
import re
from pathlib import Path
from uuid import uuid4

import streamlit as st

import core
import main
import summary

st.set_page_config(page_title="MeetMind", page_icon="🎙️", layout="wide")

# Subtle visual polish
st.markdown(
    """
    <style>
    .block-container { padding-top: 1.5rem; padding-bottom: 2rem; }
    .stAudio { margin-top: 0.25rem; }
    div[data-testid="stExpander"] details summary p { font-weight: 500; }
    </style>
    """,
    unsafe_allow_html=True,
)


def ranges(ids):
    spans = []
    for i in sorted(set(ids)):
        if spans and i == spans[-1][1] + 1:
            spans[-1][1] = i
        else:
            spans.append([i, i])
    return ", ".join(str(a) if a == b else f"{a}-{b}" for a, b in spans)


# ---------- Sidebar ----------
with st.sidebar:
    st.title("🎙️ MeetMind")
    st.caption("Powered by Sarvam AI & Gemini")
    st.divider()

    uploaded = st.file_uploader(
        "Upload meeting audio or transcript",
        type=["mp3", "wav", "txt"],
    )

    st.subheader("Language & Voice")
    lang_name = st.selectbox("Output language", list(core.LANGUAGES.keys()), index=0)
    target_lang = core.LANGUAGES[lang_name]
    speaker = st.selectbox(
        "TTS voice (Bulbul v3)",
        ["shubh", "ritu", "priya", "kabir", "aditya", "neha", "rahul", "pooja"],
        index=0,
    )

    st.divider()
    st.caption("• **STT:** Sarvam Saaras v4\n• **Translate:** Sarvam Mayura\n• **TTS:** Sarvam Bulbul v3")


# ---------- Empty State ----------
if not uploaded:
    st.title("🎙️ MeetMind")
    st.caption("Turn multilingual & Hinglish meeting recordings into evidence-backed notes.")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.info("**1. Upload**\n\nDrop an `.mp3`, `.wav`, or `.txt` file in the sidebar.")
    with col2:
        st.info("**2. Extract & Review**\n\nGet timestamped transcripts, action items, decisions, and risks.")
    with col3:
        st.info("**3. Translate & Listen**\n\nSwitch between 11 Indian languages and play audio summaries.")
    st.stop()


# ---------- File Setup ----------
data = uploaded.getvalue()
folder = core.folder_for(uploaded.name, data)
folder.mkdir(parents=True, exist_ok=True)
suffix = Path(uploaded.name).suffix.lower()
is_text = suffix == ".txt"
audio = folder / f"source{suffix}"
if not audio.exists():
    audio.write_bytes(data)
transcript_file, items_file = folder / "transcript.json", folder / "items.json"

if is_text and not transcript_file.exists():
    rows = [r.strip() for r in data.decode("utf-8-sig", errors="replace").splitlines() if r.strip()]
    if len(rows) == 1:
        rows = re.split(r"(?<=[.?!])\s+", rows[0])
    core.write(transcript_file, [{"id": n, "start": 0, "end": 0, "text": r} for n, r in enumerate(rows, 1)])


# ---------- Processing Step ----------
if not items_file.exists():
    st.title(f"📄 {uploaded.name}")
    st.info("No saved notes for this file yet. Audio goes to **Sarvam**; transcript extraction goes to **Gemini**.")
    if st.button("Process file", type="primary"):
        missing = [
            k for k in (("GEMINI_API_KEY",) if is_text else ("SARVAM_API_KEY", "GEMINI_API_KEY"))
            if not os.getenv(k)
        ]
        if missing:
            st.error("Missing in `.env`: " + ", ".join(missing))
            st.stop()
        try:
            with st.spinner("Transcribing and extracting notes..."):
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


# ---------- Loaded Meeting ----------
lines = core.read(transcript_file)
review = core.load_review(folder)


def save():
    core.save_review(folder, review)


# Header + quick stats
st.markdown(f"### {uploaded.name}")
m1, m2, m3, m4 = st.columns(4)
m1.metric("Transcript lines", len(lines))
m2.metric("Action items", sum(not i.get("deleted") for i in review["action_items"]))
m3.metric("Decisions", sum(not i.get("deleted") for i in review["decisions"]))
m4.metric("Open questions", sum(not i.get("deleted") for i in review["open_questions"]))

if not is_text:
    start, end = st.session_state.get(f"play-{folder.name}", (0, None))
    st.audio(
        str(audio),
        format="audio/mpeg" if suffix == ".mp3" else "audio/wav",
        start_time=start,
        end_time=end,
        autoplay=end is not None,
    )

st.divider()

# ---------- Main Two-Column Workspace ----------
left, right = st.columns([3, 2], gap="large")

with left:
    t_head, t_toggle = st.columns([2, 1])
    t_head.subheader("Transcript")
    show_translated = False
    if target_lang != "en-IN":
        show_translated = t_toggle.checkbox(f"Translate to {lang_name}", value=False)

    with st.container(height=580, border=True):
        if show_translated:
            with st.spinner(f"Translating transcript to {lang_name}..."):
                for line in lines:
                    time_label = "" if is_text else f"`{main.stamp(line['start'])}`"
                    try:
                        display_text = core.translate_text(line["text"], target_lang, folder)
                    except Exception as error:
                        st.error(f"Translation failed: {error}")
                        break
                    st.markdown(f"**[{line['id']}]** {time_label} {display_text}")
        else:
            for line in lines:
                time_label = "" if is_text else f"`{main.stamp(line['start'])}`"
                st.markdown(f"**[{line['id']}]** {time_label} {line['text']}")

with right:
    st.subheader("Notes & Action Items")
    names = ("Action items", "Decisions", "Open questions")
    tabs = st.tabs([
        f"{n} ({sum(not i.get('deleted') for i in review[g])})"
        for g, n in zip(core.GROUPS, names)
    ])

    for group, tab in zip(core.GROUPS, tabs):
        with tab:
            visible = [i for i in review[group] if not i.get("deleted")]
            if not visible:
                st.caption("None found.")
            for item in visible:
                key = item["uid"]
                field = "task" if group == "action_items" else "text"
                with st.expander(item[field] or "Untitled"):
                    before = dict(item)
                    item[field] = st.text_area(field.title(), item[field], key=f"{key}-text")
                    if group == "action_items":
                        c1, c2 = st.columns(2)
                        item["owner"] = c1.text_input("Owner", item["owner"], key=f"{key}-owner") or "unknown"
                        item["deadline"] = c2.text_input("Deadline", item["deadline"], key=f"{key}-deadline") or "unknown"
                        item["status"] = st.selectbox(
                            "Status",
                            ["active", "cancelled"],
                            index=int(item["status"] == "cancelled"),
                            key=f"{key}-status",
                        )
                    item["approved"] = st.checkbox("Approved", item["approved"], key=f"{key}-ok")
                    if item != before:
                        save()
                        st.rerun()

                    evidence = [l for l in lines if l["id"] in item["lines"]]
                    for line in evidence:
                        st.caption(f"[{line['id']}] {line['text']}")

                    b1, b2 = st.columns(2)
                    if evidence and not is_text and b1.button("▶️ Play", key=f"{key}-play"):
                        st.session_state[f"play-{folder.name}"] = (
                            int(min(l["start"] for l in evidence)),
                            int(max(l["end"] for l in evidence)) + 1,
                        )
                        st.rerun()
                    if b2.button("🗑️ Delete", key=f"{key}-delete"):
                        item["deleted"] = True
                        save()
                        st.rerun()

            for item in review[group]:
                label = item.get("task") or item.get("text", "")
                if item.get("deleted") and st.button(f"↩️ Restore: {label[:40]}", key=f"{item['uid']}-restore"):
                    item["deleted"] = False
                    save()
                    st.rerun()

            with st.expander("➕ Add item"):
                with st.form(f"add-{folder.name}-{group}", clear_on_submit=True):
                    text = st.text_area("Task" if group == "action_items" else "Text")
                    if group == "action_items":
                        c1, c2 = st.columns(2)
                        owner = c1.text_input("Owner", "unknown")
                        deadline = c2.text_input("Deadline", "unknown")
                    picked = st.multiselect("Transcript line numbers", [l["id"] for l in lines])
                    if st.form_submit_button("Add"):
                        if not text.strip() or not picked:
                            st.error("Write the text and pick at least one line.")
                        else:
                            item = {"uid": uuid4().hex, "lines": sorted(picked), "approved": False}
                            if group == "action_items":
                                item.update(
                                    task=text.strip(),
                                    owner=owner.strip() or "unknown",
                                    deadline=deadline.strip() or "unknown",
                                    status="active",
                                )
                            else:
                                item["text"] = text.strip()
                            review[group].append(item)
                            save()
                            st.rerun()

    st.subheader("Follow-up message")
    msg = core.follow_up(review)
    if target_lang != "en-IN":
        with st.spinner(f"Translating follow-up to {lang_name}..."):
            try:
                msg = core.translate_text(msg, target_lang, folder)
            except Exception as error:
                st.error(f"Translation failed: {error}")
    st.code(msg, language=None, wrap_lines=True)

    f1, f2 = st.columns(2)
    if f1.button("🔊 Read follow-up aloud", key=f"tts-followup-{folder.name}-{target_lang}"):
        with st.spinner(f"Generating {lang_name} audio..."):
            try:
                audio_bytes = core.text_to_speech(msg, target_lang, folder, speaker=speaker)
                st.audio(audio_bytes, format="audio/wav", autoplay=True)
            except Exception as error:
                st.error(f"Audio generation failed: {error}")
    f2.download_button(
        "⬇️ Download follow-up",
        data=msg,
        file_name=f"followup-{target_lang}.txt",
        mime="text/plain",
    )


# ---------- Meeting Summary ----------
st.divider()
st.subheader("Meeting summary")
if (folder / "summary.json").exists() or st.button("Generate summary", type="primary"):
    try:
        result = summary.summarise(folder, lines)
        summary_lines = []
        md_export = [f"# Meeting Summary ({lang_name})\n"]

        with st.container(border=True):
            for heading, points in result.items():
                st.markdown(f"#### {heading.title()}")
                md_export.append(f"## {heading.title()}")
                summary_lines.append(heading.title())

                if not points:
                    st.caption("None found.")
                    md_export.append("_None found._\n")
                    continue

                for point in points:
                    point_text = point["text"]
                    if target_lang != "en-IN":
                        point_text = core.translate_text(point_text, target_lang, folder)
                    summary_lines.append(point_text)
                    st.markdown(f"- {point_text}")
                    st.caption(f"Lines {ranges(point['lines'])}")
                    md_export.append(f"- {point_text} *(Lines {ranges(point['lines'])})*")
                md_export.append("")

        s1, s2, _ = st.columns([1, 1, 2])
        if summary_lines and s1.button(
            "🔊 Read summary aloud",
            key=f"tts-summary-{folder.name}-{target_lang}",
        ):
            with st.spinner(f"Generating {lang_name} audio..."):
                try:
                    audio_bytes = core.text_to_speech(
                        ". ".join(summary_lines),
                        target_lang,
                        folder,
                        speaker=speaker,
                    )
                    st.audio(audio_bytes, format="audio/wav", autoplay=True)
                except Exception as error:
                    st.error(f"Audio generation failed: {error}")

        s2.download_button(
            "⬇️ Download summary (.md)",
            data="\n".join(md_export),
            file_name=f"summary-{target_lang}.md",
            mime="text/markdown",
        )
    except Exception as error:
        st.error(f"Summary failed: {error}. Try again later.")