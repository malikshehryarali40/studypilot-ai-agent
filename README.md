# StudyPilot | AI Study Command Center

Individual AI-agent assignment — Shehryar Ali. StudyPilot reads a timetable, assignment deadlines and topic guidance through six Python tools, proposes a weekly study plan, and requires explicit human approval before booking or cancelling sessions. The original Colab submission is preserved; this repository's web and terminal implementation has been improved independently.

## Planner workspace

- A responsive study dashboard, private weekly plan, source-data view and observable tool activity / approval timeline.
- Original checked-in `deadlines.csv`, `timetable.csv` and `topics.csv` are read from the project root (the original notebook's `data/` layouts also work). Actual deadline dates remain unchanged, and overdue entries are clearly marked. You can deliberately choose **Rolling sample dates (demo)** to rehearse the planning workflow with synthetic deadlines relative to today.
- The default mode without API key is **Offline demo**, a deterministic scripted stand-in. It isn't a real LLM or external calendar. **Gemini (live)** requires an API credential and uses the existing tool loop.
- Every proposed booking or cancellation is a separate in-app approval action. Capacity, finite positive hours, recognized weekday and nonblank topic are checked in application code; repeated approvals cannot run twice. The model cannot select another user's schedule or silently change the data source. Invalid/missing days do not become free slots.
- All sessions belong to the current visitor's private weekly template. A date is mapped to a weekday, not a real calendar record. Nothing is sent to Google Calendar. Resetting the plan explicitly asks for confirmation.

| Tool | Function | Policy |
|---|---|---|
| `read_deadlines()` | Read recorded deadlines | Automatic read |
| `get_topic_info(topic)` | Read topic guidance | Automatic read |
| `check_free_time(day)` | Timetable minus booked hours | Automatic read |
| `view_schedule()` | List booked sessions | Automatic read |
| `schedule_session(topic, duration_hours, day)` | Add valid study session | Explicit approval |
| `cancel_session(topic)` | Delete matching study sessions | Explicit approval |

The agent reads a user request, asks for one JSON action, executes read tools directly and pauses for approval on writes; then receives the tool observation. The hard 12-step limit prevents an unbounded loop. The interface shows tool actions, observable results and approval decisions rather than treating model claims as proof of a successful booking.

## Run locally

Use Python 3.12 (tested web runtime):

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

No key is needed for Offline demo. To use Gemini set `GEMINI_API_KEY` or `GOOGLE_API_KEY` in the environment, a local `.env` (ignored by Git), or Streamlit Secrets. The web app also supports a session-only password field. The API key is never embedded in source. No key? Leave the scripted demo selected. For the original terminal agent, set the key and run `python agent.py`.

## Deploy on Streamlit Community Cloud

Select the repository and branch, main file `app.py`, Python 3.12. Add `GEMINI_API_KEY` in Advanced settings → Secrets only if enabling live mode. Do not publish the secret itself. Users should review each requested write before approval.

## Verification

```bash
pip install pytest
python -m pytest -q test_agent.py test_app.py
```

The test suite verifies application-side approval and denial, isolated schedules, parser handling and model fallback, capacity and invalid numeric rejection (NaN/Infinity included), replay protection, actual source dates vs explicitly generated sample dates, and the headless Streamlit interface in keyless offline mode. No paid/live Gemini calls were made. The notebook `Shehryar_Ali_Agent_Assignment.ipynb` is the original coursework; the web/CLI improvements do not represent a new live notebook run. The private schedule is in memory and resets when the app session ends.
