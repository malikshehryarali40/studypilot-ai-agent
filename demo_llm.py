"""
Offline demo "brain" for the web app.

This is NOT an LLM. It is a small scripted stand-in that speaks the same Thought/Action
format, so the app can be tried (and tested) without an API key. The real assignment run
uses Gemini; switch the sidebar to "Gemini (live)" and add your key for that.
"""
import json
import re
from datetime import date, timedelta

import agent

DAY_WORDS = r"(monday|tuesday|wednesday|thursday|friday|saturday|sunday|today|tomorrow)"


class _Resp:
    def __init__(self, text):
        self.text = text


def _fmt(thought, tool, params):
    return f"Thought: {thought}\nAction: {json.dumps({'tool': tool, 'parameters': params})}"


def _final(message):
    return _fmt("I have everything I need.", "final_answer", {"message": message})


class DemoClient:
    """Mimics `client.models.generate_content(...)` so it can replace the Gemini client."""

    def __init__(self,data_mode="demo"):
        self.models = self
        self.data_mode=data_mode

    # -- helpers -----------------------------------------------------------------
    @staticmethod
    def _texts(contents):
        return [(c.role, c.parts[0].text) for c in contents]

    def generate_content(self, model, contents, config):
        msgs = self._texts(contents)
        prompt = msgs[0][1].lower()
        done = [agent.parse_action(t) for r, t in msgs if r == "model"]
        obs = [t.replace("Observation: ", "", 1) for r, t in msgs[1:] if r == "user"]
        return _Resp(self._decide(prompt, done, obs))

    # -- the scripted policy -----------------------------------------------------
    def _decide(self, prompt, done, obs):
        n = len(done)
        if "cancel" in prompt:
            topic = self._topic(prompt)
            if not topic:
                return _final("Tell me which topic's sessions you want to cancel.")
            if n == 0:
                return _fmt(f"The student wants to cancel {topic}. That deletes data, so it needs approval.",
                            "cancel_session", {"topic": topic})
            return _final(obs[-1] if obs else "Done.")

        if re.search(r"\b(plan|deadline|week)\b", prompt):
            return self._plan(n, obs)

        topic = self._topic(prompt)
        if re.search(r"\b(show|view|list)\b.*\bschedule\b|^\W*(show|view)", prompt) and not topic:
            return _fmt("The student wants to see what is booked.", "view_schedule", {}) if n == 0 \
                else _final("Here is your current schedule:\n" + obs[-1])
        if not topic:
            return _final("I can plan your week from your deadlines, book a topic (for example "
                          "'Book Physics on Friday'), show your schedule, or cancel a topic.")
        return self._single(prompt, topic, n, obs)

    def _topic(self,prompt):
        for row in agent._read_csv("topics.csv",self.data_mode):
            if row["topic"].lower() in prompt:
                return row["topic"]
        return None

    def _single(self, prompt, topic, n, obs):
        hours_m = re.search(r"(\d+(?:\.\d+)?)\s*(?:hours?|hrs?|h)\b", prompt)
        day_m = re.search(DAY_WORDS, prompt)
        day = day_m.group(1) if day_m else "today"
        wants_view = "show" in prompt and "schedule" in prompt
        steps = []
        if not hours_m:
            steps.append(("Look up how hard the topic is and how long it needs.", "get_topic_info", {"topic": topic}))
        steps.append((f"Check how much free time {day} has.", "check_free_time", {"day": day}))
        if n < len(steps):
            return _fmt(*steps[n])
        if hours_m:
            hours = float(hours_m.group(1))
        else:
            m = re.search(r"Estimated study time: ([\d.]+) hours", obs[0])
            hours = float(m.group(1)) if m else 2.0
        if n == len(steps):
            return _fmt(f"Book {hours:g} h of {topic} on {day}. Booking changes the schedule, so a human must approve.",
                        "schedule_session", {"topic": topic, "duration_hours": hours, "day": day})
        if wants_view and n == len(steps) + 1:
            return _fmt("Show the final schedule.", "view_schedule", {})
        last = [o for o in obs if o.startswith(("SUCCESS", "DENIED", "ERROR"))]
        text = last[0] if last else "Done."
        if text.startswith("DENIED"):
            text = f"No problem, I did not book {topic}. Want a shorter session instead?"
        if wants_view:
            text += "\n\nYour schedule:\n" + obs[-1]
        return _final(text)

    def _plan(self, n, obs):
        if n == 0:
            return _fmt("First I need the student's deadlines.", "read_deadlines", {})
        items = []
        for line in obs[0].splitlines():
            m = re.match(r"- (.+?): .*? \| due (\d{4}-\d{2}-\d{2}) .*?needs about ([\d.]+) h", line)
            if m:
                items.append((m.group(1), date.fromisoformat(m.group(2)), float(m.group(3))))
        used, steps = set(), []
        for course, due, hours in items[:3]:
            day = self._best_day(due, hours, used)
            if day is None:
                continue
            used.add(day)
            steps.append((f"Check free time on {day} before the {course} deadline.", "check_free_time", {"day": day}))
            steps.append((f"Book {hours:g} h for {course} on {day}. A human must approve.", "schedule_session",
                          {"topic": course, "duration_hours": hours, "day": day}))
        if n - 1 < len(steps):
            return _fmt(*steps[n - 1])
        outcome = [o for o in obs if o.startswith(("SUCCESS", "DENIED", "ERROR"))]
        booked = [o for o in outcome if o.startswith("SUCCESS")]
        if not outcome:return _final("No upcoming deadline could be placed in the available weekly slots. Check your recorded dates or choose the explicitly labeled rolling sample data.")
        return _final(f"I booked {len(booked)} of {len(outcome)} proposed sessions before your deadlines.\n"
                      + "\n".join(outcome))

    def _best_day(self,due, hours, used):
        """Earliest day before the deadline with enough free hours (uses the timetable CSV)."""
        for offset in range(1, 8):
            d = date.today() + timedelta(days=offset)
            if d >= due or d.isoformat() in used:
                continue
            busy = agent._busy_hours(agent.normalize_day(d.isoformat()),self.data_mode)
            if busy + hours <= agent.MAX_HOURS_PER_DAY:
                return d.isoformat()
        return None
