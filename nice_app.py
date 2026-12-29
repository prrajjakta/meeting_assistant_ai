"""MeetMind — NiceGUI animated UI powered by Sarvam AI (Saaras v4, Mayura, Bulbul v3) & Gemini."""
import base64
import os
import re
from pathlib import Path

from nicegui import app, events, run, ui

import core
import main
import summary

# Ensure output folder exists & serve cached audio files cleanly
OUTPUT_DIR = Path("output")
OUTPUT_DIR.mkdir(exist_ok=True)
app.add_static_files("/media", str(OUTPUT_DIR))

CUSTOM_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

:root {
  --bg: #050509;
  --card: rgba(255, 255, 255, 0.04);
  --border: rgba(255, 255, 255, 0.09);
  --accent: #f97316;
  --text-main: #f5f5f7;
  --text-muted: #9ca3af;
  --ease-spring: cubic-bezier(0.22, 1, 0.36, 1);
}

body {
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
  background: var(--bg);
  color: var(--text-main);
  margin: 0;
  overflow-x: hidden;
}

/* --- Drifting Ambient Aurora Orbs --- */
.aurora-bg {
  position: fixed;
  inset: 0;
  z-index: 0;
  pointer-events: none;
  overflow: hidden;
}
.orb {
  position: absolute;
  border-radius: 50%;
  filter: blur(110px);
  opacity: 0.25;
  will-change: transform;
}
.orb-1 {
  width: 520px; height: 520px;
  background: radial-gradient(circle, #f97316, transparent 70%);
  top: -120px; left: -100px;
  animation: drift1 16s ease-in-out infinite alternate;
}
.orb-2 {
  width: 480px; height: 480px;
  background: radial-gradient(circle, #6366f1, transparent 70%);
  top: 25%; right: -120px;
  animation: drift2 20s ease-in-out infinite alternate;
}
.orb-3 {
  width: 420px; height: 420px;
  background: radial-gradient(circle, #ec4899, transparent 70%);
  bottom: -140px; left: 30%;
  opacity: 0.14;
  animation: drift3 18s ease-in-out infinite alternate;
}

@keyframes drift1 {
  0% { transform: translate(0, 0) scale(1); }
  100% { transform: translate(110px, 70px) scale(1.15); }
}
@keyframes drift2 {
  0% { transform: translate(0, 0) scale(1.05); }
  100% { transform: translate(-100px, 80px) scale(0.95); }
}
@keyframes drift3 {
  0% { transform: translate(0, 0) scale(1); }
  100% { transform: translate(80px, -60px) scale(1.12); }
}

.q-layout, .q-page-container {
  position: relative;
  z-index: 1;
}

/* --- Shimmering Gradient Headline --- */
.hero-gradient {
  background: linear-gradient(90deg, #ffffff 0%, #fdba74 35%, #f97316 50%, #c7d2fe 75%, #ffffff 100%);
  background-size: 220% auto;
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  animation: textShine 6s linear infinite;
}
@keyframes textShine {
  0% { background-position: 0% center; }
  100% { background-position: 220% center; }
}

/* --- Glass Cards (No floating, crisp hover) --- */
.glass {
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: 18px;
  backdrop-filter: blur(18px);
  -webkit-backdrop-filter: blur(18px);
  transition:
    transform 0.3s var(--ease-spring),
    border-color 0.25s ease,
    box-shadow 0.3s ease;
}
.glass:hover {
  border-color: rgba(249, 115, 22, 0.42);
  box-shadow: 0 18px 40px rgba(0, 0, 0, 0.42), 0 0 20px rgba(249, 115, 22, 0.08);
}

/* --- Staggered Entrance --- */
.fade-up {
  animation: fadeUp 0.5s var(--ease-spring) both;
}
.fade-up-delay-1 { animation-delay: 0.07s; }
.fade-up-delay-2 { animation-delay: 0.14s; }
.fade-up-delay-3 { animation-delay: 0.21s; }

@keyframes fadeUp {
  from { opacity: 0; transform: translateY(18px) scale(0.985); filter: blur(4px); }
  to { opacity: 1; transform: translateY(0) scale(1); filter: blur(0); }
}

/* --- Smooth In & Out Animations for Every Popup / Panel / Dropdown --- */
.q-expansion-item {
  transition: border-color 0.25s ease, background 0.25s ease, box-shadow 0.25s ease !important;
}
.q-expansion-item--expanded {
  border-color: rgba(249, 115, 22, 0.4) !important;
  background: rgba(255, 255, 255, 0.07) !important;
  box-shadow: 0 10px 28px rgba(0, 0, 0, 0.32);
}
.q-expansion-item__content {
  transition: all 0.35s var(--ease-spring) !important;
  transform-origin: top center;
}
.q-expansion-item__toggle-icon {
  transition: transform 0.35s var(--ease-spring) !important;
}

.q-menu {
  background: rgba(14, 14, 22, 0.92) !important;
  backdrop-filter: blur(20px) !important;
  border: 1px solid rgba(255, 255, 255, 0.12) !important;
  border-radius: 14px !important;
  box-shadow: 0 20px 50px rgba(0, 0, 0, 0.6) !important;
  animation: popIn 0.25s var(--ease-spring) both !important;
  transform-origin: top center;
}
@keyframes popIn {
  from { opacity: 0; transform: translateY(-8px) scale(0.95); filter: blur(4px); }
  to { opacity: 1; transform: translateY(0) scale(1); filter: blur(0); }
}

.q-dialog__inner > div {
  animation: modalIn 0.32s var(--ease-spring) both;
}
@keyframes modalIn {
  from { opacity: 0; transform: scale(0.92) translateY(14px); filter: blur(6px); }
  to { opacity: 1; transform: scale(1) translateY(0); filter: blur(0); }
}
.q-dialog__backdrop {
  backdrop-filter: blur(8px) !important;
  transition: opacity 0.3s ease !important;
}

.q-notification {
  border-radius: 14px !important;
  backdrop-filter: blur(16px) !important;
  border: 1px solid rgba(255, 255, 255, 0.12) !important;
  transition: transform 0.35s var(--ease-spring), opacity 0.3s ease !important;
}

.reveal-panel {
  animation: revealSlide 0.38s var(--ease-spring) both;
}
@keyframes revealSlide {
  from { opacity: 0; transform: translateY(-10px) scale(0.97); filter: blur(3px); }
  to { opacity: 1; transform: translateY(0) scale(1); filter: blur(0); }
}

.q-tab-panel {
  animation: tabSlide 0.32s var(--ease-spring) both;
}
@keyframes tabSlide {
  from { opacity: 0; transform: translateY(8px); }
  to { opacity: 1; transform: translateY(0); }
}

/* --- Live Equalizer Bars --- */
.eq-bars {
  display: inline-flex;
  align-items: flex-end;
  gap: 3px;
  height: 18px;
}
.eq-bar {
  width: 3px;
  border-radius: 99px;
  background: linear-gradient(to top, #f97316, #fde047);
  animation: eqBounce 1.1s ease-in-out infinite;
}
.eq-bar:nth-child(1) { height: 8px; animation-delay: 0.0s; }
.eq-bar:nth-child(2) { height: 16px; animation-delay: 0.2s; }
.eq-bar:nth-child(3) { height: 12px; animation-delay: 0.4s; }
.eq-bar:nth-child(4) { height: 18px; animation-delay: 0.15s; }
@keyframes eqBounce {
  0%, 100% { transform: scaleY(0.35); opacity: 0.7; }
  50% { transform: scaleY(1); opacity: 1; }
}

/* --- Pill & Glowing Primary Buttons --- */
.pill {
  background: rgba(249, 115, 22, 0.14);
  color: #fb923c;
  border: 1px solid rgba(249, 115, 22, 0.35);
  border-radius: 9999px;
  padding: 3px 12px;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.04em;
}

.q-btn {
  transition: transform 0.22s var(--ease-spring), box-shadow 0.25s ease, background 0.2s ease !important;
}
.q-btn:active {
  transform: scale(0.96) !important;
}
.q-btn.bg-orange-6 {
  background: linear-gradient(135deg, #f97316, #ea580c) !important;
}
.q-btn.bg-orange-6:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 24px rgba(249, 115, 22, 0.4);
}

/* --- Transcript Row Slide --- */
.transcript-row {
  padding: 10px 12px;
  border-radius: 12px;
  border: 1px solid transparent;
  transition: background 0.22s ease, border-color 0.22s ease, transform 0.25s var(--ease-spring);
}
.transcript-row:hover {
  background: rgba(255, 255, 255, 0.055);
  border-color: rgba(249, 115, 22, 0.25);
  transform: translateX(5px);
}

.q-drawer {
  background: rgba(8, 8, 14, 0.82) !important;
  border-right: 1px solid var(--border);
  backdrop-filter: blur(22px);
}
.q-header {
  background: rgba(5, 5, 9, 0.72) !important;
  border-bottom: 1px solid var(--border);
  backdrop-filter: blur(18px);
}
"""

SPEAKERS = ["shubh", "ritu", "priya", "kabir", "aditya", "neha", "rahul", "pooja"]


def ranges(ids):
    spans = []
    for i in sorted(set(ids)):
        if spans and i == spans[-1][1] + 1:
            spans[-1][1] = i
        else:
            spans.append([i, i])
    return ", ".join(str(a) if a == b else f"{a}-{b}" for a, b in spans)


def wav_data_url(audio_bytes: bytes) -> str:
    b64 = base64.b64encode(audio_bytes).decode("ascii")
    return f"data:audio/wav;base64,{b64}"


@ui.page("/")
def index():
    ui.dark_mode().enable()
    ui.add_head_html(f"<style>{CUSTOM_CSS}</style>")
    ui.add_body_html(
        '<div class="aurora-bg">'
        '<div class="orb orb-1"></div>'
        '<div class="orb orb-2"></div>'
        '<div class="orb orb-3"></div>'
        '</div>'
    )

    state = {
        "folder": None,
        "filename": None,
        "is_text": False,
        "audio_rel": None,
        "lines": [],
        "review": None,
        "summary": None,
        "lang_name": "English",
        "target_lang": core.LANGUAGES["English"],
        "speaker": "shubh",
        "translate_transcript": False,
    }

    # ---------- Header ----------
    with ui.header().classes("items-center justify-between px-6 py-3"):
        with ui.row().classes("items-center gap-3"):
            ui.html(
                '<div class="eq-bars">'
                '<div class="eq-bar"></div>'
                '<div class="eq-bar"></div>'
                '<div class="eq-bar"></div>'
                '<div class="eq-bar"></div>'
                '</div>'
            )
            ui.label("MeetMind").classes("text-xl font-semibold tracking-tight text-white")
            ui.label("Sarvam AI Hackathon").classes("pill")
        with ui.row().classes("items-center gap-2"):
            ui.label("Saaras v4").classes("text-xs text-gray-400 px-2 py-1 rounded bg-white/5")
            ui.label("Mayura").classes("text-xs text-gray-400 px-2 py-1 rounded bg-white/5")
            ui.label("Bulbul v3").classes("text-xs text-gray-400 px-2 py-1 rounded bg-white/5")

    # ---------- Left Sidebar ----------
    with ui.left_drawer(value=True).classes("p-5 gap-4"):
        ui.label("Workspace").classes("text-xs uppercase tracking-widest text-gray-400 font-semibold")

        async def handle_upload(e: events.UploadEventArguments):
            name = e.file.name
            data = await e.file.read()
            suffix = Path(name).suffix.lower()
            if suffix not in (".mp3", ".wav", ".txt"):
                ui.notify("Please upload an .mp3, .wav, or .txt file.", type="negative")
                return

            folder = core.folder_for(name, data)
            folder.mkdir(parents=True, exist_ok=True)
            is_text = suffix == ".txt"
            audio_path = folder / f"source{suffix}"
            if not audio_path.exists():
                audio_path.write_bytes(data)

            transcript_file = folder / "transcript.json"
            items_file = folder / "items.json"

            if is_text and not transcript_file.exists():
                rows = [r.strip() for r in data.decode("utf-8-sig", errors="replace").splitlines() if r.strip()]
                if len(rows) == 1:
                    rows = re.split(r"(?<=[.?!])\s+", rows[0])
                core.write(
                    transcript_file,
                    [{"id": n, "start": 0, "end": 0, "text": r} for n, r in enumerate(rows, 1)],
                )

            state["folder"] = folder
            state["filename"] = name
            state["is_text"] = is_text
            state["audio_rel"] = f"/media/{folder.name}/source{suffix}" if not is_text else None
            state["summary"] = core.read(folder / "summary.json") if (folder / "summary.json").exists() else None

            if not items_file.exists():
                missing = [
                    k for k in (("GEMINI_API_KEY",) if is_text else ("SARVAM_API_KEY", "GEMINI_API_KEY"))
                    if not os.getenv(k)
                ]
                if missing:
                    ui.notify("Missing in .env: " + ", ".join(missing), type="negative")
                    return
                status_notif = ui.notify(f"Processing {name} with Sarvam & Gemini...", spinner=True, timeout=0)
                try:
                    if not transcript_file.exists():
                        transcript = await run.io_bound(main.transcribe, audio_path)
                        core.write(transcript_file, transcript)
                    else:
                        transcript = core.read(transcript_file)
                    if not transcript:
                        status_notif.dismiss()
                        ui.notify("No speech found in audio.", type="warning")
                        return
                    items = await run.io_bound(main.extract, transcript)
                    core.write(items_file, items)
                    status_notif.dismiss()
                    ui.notify("Meeting processed!", type="positive")
                except (Exception, SystemExit) as err:
                    status_notif.dismiss()
                    ui.notify(f"Processing failed: {err}", type="negative")
                    return

            state["lines"] = core.read(transcript_file)
            state["review"] = core.load_review(folder)
            render_workspace.refresh()

        ui.upload(
            on_upload=handle_upload,
            auto_upload=True,
            label="Drop audio (.mp3/.wav) or .txt",
        ).props("accept='.mp3,.wav,.txt' dark bordered color='orange-6'").classes("w-full")

        ui.separator().classes("bg-white/10 my-2")
        ui.label("Language & Voice").classes("text-xs uppercase tracking-widest text-gray-400 font-semibold")

        def on_lang_change(e):
            state["lang_name"] = e.value
            state["target_lang"] = core.LANGUAGES[e.value]
            if state["folder"]:
                render_workspace.refresh()

        def on_speaker_change(e):
            state["speaker"] = e.value

        ui.select(
            list(core.LANGUAGES.keys()),
            value="English",
            label="Output language",
            on_change=on_lang_change,
        ).props("outlined dark dense color='orange-5' transition-show='scale' transition-hide='scale'").classes("w-full")

        ui.select(
            SPEAKERS,
            value="shubh",
            label="Bulbul v3 voice",
            on_change=on_speaker_change,
        ).props("outlined dark dense color='orange-5' transition-show='scale' transition-hide='scale'").classes("w-full")

        ui.separator().classes("bg-white/10 my-2")
        ui.label("• Hinglish & Indic STT\n• 11-language translation\n• Natural voice playback").classes(
            "text-xs text-gray-400 whitespace-pre-line leading-relaxed"
        )

    # ---------- Main Dynamic Content ----------
    @ui.refreshable
    def render_workspace():
        if not state["folder"] or not state["review"]:
            with ui.column().classes("w-full max-w-5xl mx-auto py-16 px-4 items-center text-center gap-6"):
                ui.label("Multilingual Intelligence").classes("pill fade-up")
                ui.label("Meetings in. Evidence-backed clarity out.").classes(
                    "text-4xl md:text-5xl font-bold tracking-tight hero-gradient fade-up fade-up-delay-1"
                )
                ui.label(
                    "Upload any Hinglish or Indian-language meeting recording. Transcribe with Saaras v4, "
                    "translate with Mayura, extract verified action items with Gemini, and listen with Bulbul v3."
                ).classes("text-gray-400 max-w-2xl text-base leading-relaxed fade-up fade-up-delay-2")

                with ui.row().classes("w-full grid grid-cols-1 md:grid-cols-3 gap-4 mt-8 fade-up fade-up-delay-3"):
                    for icon, title, desc in [
                        ("mic", "1. Drop Audio", "Upload an .mp3, .wav, or .txt transcript from the sidebar."),
                        ("fact_check", "2. Review Notes", "Approve action items, decisions, and risks tied to exact timestamps."),
                        ("volume_up", "3. Translate & Listen", "Switch between 11 Indian languages and play instant Bulbul v3 audio."),
                    ]:
                        with ui.card().classes("glass p-6 text-left gap-2"):
                            ui.icon(icon, color="orange-5", size="md")
                            ui.label(title).classes("text-white font-semibold text-base")
                            ui.label(desc).classes("text-gray-400 text-sm leading-relaxed")
            return

        folder = state["folder"]
        lines = state["lines"]
        review = state["review"]
        target_lang = state["target_lang"]
        lang_name = state["lang_name"]

        def save_review():
            core.save_review(folder, review)

        with ui.column().classes("w-full max-w-7xl mx-auto p-4 md:p-6 gap-6"):
            # Top title + stats bar
            with ui.row().classes("w-full items-center justify-between flex-wrap gap-4 fade-up"):
                with ui.column().classes("gap-1"):
                    ui.label(state["filename"]).classes("text-2xl font-bold text-white")
                    ui.label(f"Output: {lang_name}  •  Voice: {state['speaker']}").classes("text-xs text-gray-400")
                with ui.row().classes("gap-3 flex-wrap"):
                    for label, val in [
                        ("Lines", len(lines)),
                        ("Actions", sum(not i.get("deleted") for i in review["action_items"])),
                        ("Decisions", sum(not i.get("deleted") for i in review["decisions"])),
                        ("Questions", sum(not i.get("deleted") for i in review["open_questions"])),
                    ]:
                        with ui.card().classes("glass px-4 py-2 items-center min-w-[82px]"):
                            ui.label(str(val)).classes("text-lg font-bold text-orange-400 leading-none")
                            ui.label(label).classes("text-[11px] text-gray-400 uppercase tracking-wider mt-1")

            # Audio player card
            if state["audio_rel"]:
                with ui.card().classes("glass w-full px-4 py-2 fade-up fade-up-delay-1"):
                    ui.audio(state["audio_rel"]).classes("w-full")

            # Two-column workspace
            with ui.row().classes("w-full grid grid-cols-1 lg:grid-cols-12 gap-6 items-start"):
                # Transcript column
                with ui.card().classes("glass lg:col-span-7 p-5 gap-3 fade-up fade-up-delay-1"):
                    with ui.row().classes("w-full items-center justify-between"):
                        ui.label("Transcript").classes("text-lg font-semibold text-white")
                        if target_lang != "en-IN":
                            def toggle_tr(e):
                                state["translate_transcript"] = e.value
                                render_transcript_body.refresh()

                            ui.switch(
                                f"Translate to {lang_name}",
                                value=state["translate_transcript"],
                                on_change=toggle_tr,
                            ).props("color='orange-5' dense")

                    @ui.refreshable
                    def render_transcript_body():
                        with ui.scroll_area().classes("w-full h-[520px] pr-2 reveal-panel"):
                            for line in lines:
                                text = line["text"]
                                if state["translate_transcript"] and target_lang != "en-IN":
                                    try:
                                        text = core.translate_text(text, target_lang, folder)
                                    except Exception as err:
                                        ui.label(f"Translation error: {err}").classes("text-red-400 text-xs")
                                        break
                                with ui.column().classes("transcript-row w-full gap-1 mb-1"):
                                    with ui.row().classes("items-center gap-2"):
                                        ui.label(f"[{line['id']}]").classes("text-orange-400 font-mono text-xs font-semibold")
                                        if not state["is_text"]:
                                            ui.label(main.stamp(line["start"])).classes(
                                                "text-gray-500 font-mono text-[11px] bg-white/5 px-1.5 py-0.5 rounded"
                                            )
                                    ui.label(text).classes("text-sm text-gray-200 leading-relaxed")

                    render_transcript_body()

                # Notes & Follow-up column
                with ui.column().classes("lg:col-span-5 gap-6 fade-up fade-up-delay-2"):
                    with ui.card().classes("glass w-full p-5 gap-3"):
                        ui.label("Notes & Action Items").classes("text-lg font-semibold text-white")
                        with ui.tabs().props("dense active-color='orange-5' indicator-color='orange-5' align='left'").classes("w-full text-gray-400") as tabs:
                            t_act = ui.tab(f"Actions ({sum(not i.get('deleted') for i in review['action_items'])})")
                            t_dec = ui.tab(f"Decisions ({sum(not i.get('deleted') for i in review['decisions'])})")
                            t_q = ui.tab(f"Questions ({sum(not i.get('deleted') for i in review['open_questions'])})")

                        with ui.tab_panels(
                            tabs,
                            value=t_act,
                            animated=True,
                        ).props("transition-prev='slide-right' transition-next='slide-left'").classes("w-full bg-transparent p-0"):
                            for group, panel_tab in zip(core.GROUPS, (t_act, t_dec, t_q)):
                                with ui.tab_panel(panel_tab).classes("px-0 py-3 gap-2"):
                                    visible = [i for i in review[group] if not i.get("deleted")]
                                    if not visible:
                                        ui.label("None found.").classes("text-xs text-gray-500 italic")
                                    for item in visible:
                                        field = "task" if group == "action_items" else "text"
                                        with ui.expansion(item[field] or "Untitled").props("duration=320").classes(
                                            "w-full bg-white/5 rounded-xl border border-white/10"
                                        ):
                                            def make_toggle_ok(it):
                                                def _cb(e):
                                                    it["approved"] = e.value
                                                    save_review()
                                                return _cb

                                            def make_delete(it):
                                                def _cb():
                                                    it["deleted"] = True
                                                    save_review()
                                                    render_workspace.refresh()
                                                return _cb

                                            ui.checkbox("Approved", value=item["approved"], on_change=make_toggle_ok(item)).props("color='orange-5' dense")
                                            ui.label(f"Lines: {ranges(item['lines'])}").classes("text-[11px] text-orange-400 mt-1")
                                            if group == "action_items":
                                                ui.label(f"Owner: {item['owner']}  •  Due: {item['deadline']}").classes("text-xs text-gray-400")
                                            ui.button("Delete", icon="delete", on_click=make_delete(item)).props("flat dense color='red-4' size='sm'").classes("mt-2")

                    # Follow-up message + TTS card
                    with ui.card().classes("glass w-full p-5 gap-3"):
                        ui.label("Follow-up Message").classes("text-lg font-semibold text-white")
                        msg = core.follow_up(review)
                        if target_lang != "en-IN":
                            try:
                                msg = core.translate_text(msg, target_lang, folder)
                            except Exception as err:
                                ui.notify(f"Follow-up translation failed: {err}", type="negative")
                        ui.label(msg).classes("text-sm text-gray-200 bg-black/40 p-3 rounded-xl border border-white/10 whitespace-pre-wrap w-full")

                        followup_audio_box = ui.column().classes("w-full")

                        async def play_followup():
                            followup_btn.disable()
                            followup_audio_box.clear()
                            with followup_audio_box:
                                with ui.row().classes("items-center gap-2 text-xs text-orange-400 mt-1"):
                                    ui.spinner("dots", size="sm", color="orange-5")
                                    ui.label(f"Generating {lang_name} audio with Bulbul v3...")
                            try:
                                audio_bytes = await run.io_bound(
                                    core.text_to_speech, msg, target_lang, folder, state["speaker"]
                                )
                                followup_audio_box.clear()
                                with followup_audio_box:
                                    ui.audio(wav_data_url(audio_bytes)).props("autoplay").classes("w-full mt-1 reveal-panel")
                            except Exception as err:
                                followup_audio_box.clear()
                                with followup_audio_box:
                                    ui.label(f"TTS failed: {err}").classes("text-red-400 text-xs mt-1")
                            finally:
                                followup_btn.enable()

                        with ui.row().classes("gap-2 w-full"):
                            followup_btn = ui.button("Read aloud", icon="volume_up", on_click=play_followup).props("unelevated color='orange-6' rounded no-caps")
                            ui.button("Copy", icon="content_copy", on_click=lambda m=msg: (ui.clipboard.write(m), ui.notify("Copied!"))).props("outline color='grey-5' rounded no-caps")

            # Meeting Summary card
            with ui.card().classes("glass w-full p-6 gap-4 fade-up fade-up-delay-3"):
                with ui.row().classes("w-full items-center justify-between flex-wrap gap-3"):
                    ui.label("Meeting Summary").classes("text-xl font-semibold text-white")
                    if not state["summary"]:
                        async def generate_sum():
                            notif = ui.notify("Generating evidence-backed summary...", spinner=True, timeout=0)
                            try:
                                res = await run.io_bound(summary.summarise, folder, lines)
                                state["summary"] = res
                                notif.dismiss()
                                render_workspace.refresh()
                            except Exception as err:
                                notif.dismiss()
                                ui.notify(f"Summary failed: {err}", type="negative")

                        ui.button("Generate Summary", icon="auto_awesome", on_click=generate_sum).props("unelevated color='orange-6' rounded no-caps")

                if state["summary"]:
                    summary_lines = []
                    with ui.column().classes("w-full gap-4 reveal-panel"):
                        for heading, points in state["summary"].items():
                            summary_lines.append(heading.title())
                            ui.label(heading.title()).classes("text-sm uppercase tracking-wider text-orange-400 font-semibold")
                            if not points:
                                ui.label("None found.").classes("text-xs text-gray-500 italic")
                                continue
                            for pt in points:
                                pt_text = pt["text"]
                                if target_lang != "en-IN":
                                    try:
                                        pt_text = core.translate_text(pt_text, target_lang, folder)
                                    except Exception:
                                        pass
                                summary_lines.append(pt_text)
                                with ui.column().classes("pl-3 border-l-2 border-orange-500/40 gap-0.5"):
                                    ui.label(pt_text).classes("text-sm text-gray-200 leading-relaxed")
                                    ui.label(f"Lines {ranges(pt['lines'])}").classes("text-[11px] text-gray-500")

                    summary_audio_box = ui.column().classes("w-full")

                    async def play_summary():
                        summary_btn.disable()
                        summary_audio_box.clear()
                        with summary_audio_box:
                            with ui.row().classes("items-center gap-2 text-xs text-orange-400 mt-1"):
                                ui.spinner("dots", size="sm", color="orange-5")
                                ui.label(f"Generating {lang_name} summary audio...")
                        try:
                            audio_bytes = await run.io_bound(
                                core.text_to_speech, ". ".join(summary_lines), target_lang, folder, state["speaker"]
                            )
                            summary_audio_box.clear()
                            with summary_audio_box:
                                ui.audio(wav_data_url(audio_bytes)).props("autoplay").classes("w-full mt-2 reveal-panel")
                        except Exception as err:
                            summary_audio_box.clear()
                            with summary_audio_box:
                                ui.label(f"TTS failed: {err}").classes("text-red-400 text-xs mt-1")
                        finally:
                            summary_btn.enable()

                    with ui.row().classes("gap-3 mt-2"):
                        summary_btn = ui.button("Read summary aloud", icon="volume_up", on_click=play_summary).props("unelevated color='orange-6' rounded no-caps")

    render_workspace()


ui.run(title="MeetMind — Sarvam AI", port=8080, dark=True)