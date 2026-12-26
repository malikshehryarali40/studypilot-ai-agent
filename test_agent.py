"""
Offline tests for the Study Planner Agent. No API key or internet needed:
a scripted fake LLM stands in for Gemini so we can check the loop, the tools,
the parser and the human-approval gate.

Run:  python test_agent.py
"""
import agent


class FakeResp:
    def __init__(self, text):
        self.text = text


class FakeClient:
    """Mimics client.models.generate_content and replays scripted replies."""

    def __init__(self, replies, fail_first_model=False):
        self.replies = list(replies)
        self.calls = []
        self.fail_first_model = fail_first_model
        self.models = self

    def generate_content(self, model, contents, config):
        self.calls.append(model)
        if self.fail_first_model and model == agent.MODEL_CANDIDATES[0]:
            raise Exception("404 NOT_FOUND. model is no longer available")
        return FakeResp(self.replies.pop(0))


def reset():
    agent.SCHEDULE.clear()
    agent._working_model["name"] = None


def test_tools():
    reset()
    assert "High difficulty" in agent.get_topic_info("Calculus")
    assert "Unknown difficulty" in agent.get_topic_info("Basket weaving")
    assert agent.schedule_session("Python", 2, "Monday").startswith("SUCCESS")
    assert agent.schedule_session("Python", "abc").startswith("ERROR")
    assert agent.schedule_session("Chem", 7, "Monday").startswith("ERROR")  # 3 classes + 2 + 7 > 8
    assert "free" in agent.check_free_time("Monday") and "3 h classes" in agent.check_free_time("Monday")
    assert "Calculus" in agent.read_deadlines() and "due" in agent.read_deadlines()
    assert "Python" in agent.view_schedule()
    assert "Cancelled 1" in agent.cancel_session("python")
    assert agent.view_schedule() == "The schedule is empty."


def test_risk_policy():
    # every write asks a human; reads never do
    assert agent.risk_reason("schedule_session", {"duration_hours": 2, "day": "Monday"})
    assert "longer" in agent.risk_reason("schedule_session", {"duration_hours": 4, "day": "Monday"})
    assert "weekend" in agent.risk_reason("schedule_session", {"duration_hours": 1, "day": "Saturday"})
    assert "weekend" in agent.risk_reason("schedule_session", {"duration_hours": 1, "day": "2026-12-12"})
    assert agent.risk_reason("cancel_session", {"topic": "x"})
    for t in ("get_topic_info", "read_deadlines", "check_free_time", "view_schedule"):
        assert agent.risk_reason(t, {}) is None
    assert set(agent.WRITE_TOOLS) == {n for n in agent.TOOLS if agent.risk_reason(n, {"duration_hours": 1})}
    # a string duration must not crash the policy
    assert "longer" in agent.risk_reason("schedule_session", {"duration_hours": "4", "day": "Monday"})


def test_parser():
    a = agent.parse_action('Thought: hi {not json}\nAction: {"tool": "get_topic_info", "parameters": {"topic": "x"}}')
    assert a["tool"] == "get_topic_info"
    a = agent.parse_action('Thought: ok\nAction: ```json\n{"tool": "view_schedule"}\n```')
    assert a["tool"] == "view_schedule" and a["parameters"] == {}
    assert agent.parse_action("no json here") is None


def test_reads_need_no_approval_but_writes_do():
    reset()
    c = FakeClient([
        'Thought: look up\nAction: {"tool": "get_topic_info", "parameters": {"topic": "Python"}}',
        'Thought: schedule\nAction: {"tool": "schedule_session", "parameters": {"topic": "Python", "duration_hours": 2, "day": "Monday"}}',
        'Thought: done\nAction: {"tool": "final_answer", "parameters": {"message": "Booked Python for 2h."}}',
    ])
    asked = []
    out = agent.run_agent("study python", c, approve=lambda *a: asked.append(a) or True, verbose=False)
    assert out == "Booked Python for 2h." and len(asked) == 1 and asked[0][0] == "schedule_session"
    assert len(agent.SCHEDULE) == 1


def test_risky_approved():
    reset()
    c = FakeClient([
        'Thought: x\nAction: {"tool": "schedule_session", "parameters": {"topic": "Calculus", "duration_hours": 4, "day": "Monday"}}',
        'Thought: done\nAction: {"tool": "final_answer", "parameters": {"message": "ok"}}',
    ])
    asked = []
    agent.run_agent("calc", c, approve=lambda t, p, r: asked.append(r) or True, verbose=False)
    assert len(asked) == 1 and len(agent.SCHEDULE) == 1


def test_risky_denied_blocks_tool():
    reset()
    c = FakeClient([
        'Thought: x\nAction: {"tool": "schedule_session", "parameters": {"topic": "Calculus", "duration_hours": 4, "day": "Saturday"}}',
        'Thought: denied\nAction: {"tool": "final_answer", "parameters": {"message": "Try 2h instead."}}',
    ])
    out = agent.run_agent("calc", c, approve=lambda *a: False, verbose=False)
    assert agent.SCHEDULE == [] and out == "Try 2h instead."


def test_schedules_are_isolated_per_session():
    reset()
    mine, theirs = [], []
    reply = 'Thought: x\nAction: {"tool": "schedule_session", "parameters": {"topic": "A", "duration_hours": 1, "day": "Monday"}}'
    fin = 'Thought: x\nAction: {"tool": "final_answer", "parameters": {"message": "ok"}}'
    agent.run_agent("a", FakeClient([reply, fin]), approve=lambda *a: True, verbose=False, schedule=mine)
    assert len(mine) == 1 and theirs == [] and agent.SCHEDULE == []


def test_llm_cannot_override_schedule_param():
    reset()
    c = FakeClient([
        'Thought: x\nAction: {"tool": "view_schedule", "parameters": {"schedule": [1, 2, 3]}}',
        'Thought: x\nAction: {"tool": "final_answer", "parameters": {"message": "ok"}}'])
    s = agent.AgentSession(c, schedule=[]).start("x").advance()
    assert [e for e in s.events if e["kind"] == "observe"][0]["text"] == "The schedule is empty."


def test_model_fallback_on_404():
    reset()
    c = FakeClient(['Thought: x\nAction: {"tool": "final_answer", "parameters": {"message": "hi"}}'],
                   fail_first_model=True)
    assert agent.run_agent("hi", c, verbose=False) == "hi"
    assert c.calls == [agent.MODEL_CANDIDATES[0], agent.MODEL_CANDIDATES[1]]


def test_bad_format_and_step_limit():
    reset()
    c = FakeClient(["blah", "blah again"])
    assert agent.run_agent("x", c, verbose=False) is None
    reset()
    loop = ['Thought: x\nAction: {"tool": "view_schedule", "parameters": {}}'] * 3
    assert agent.run_agent("x", FakeClient(loop), max_steps=3, verbose=False) is None


def test_unknown_tool_and_bad_params():
    reset()
    c = FakeClient([
        'Thought: x\nAction: {"tool": "hack", "parameters": {}}',
        'Thought: x\nAction: {"tool": "get_topic_info", "parameters": {"wrong": 1}}',
        'Thought: x\nAction: {"tool": "final_answer", "parameters": {"message": "done"}}',
    ])
    assert agent.run_agent("x", c, verbose=False) == "done"


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print("PASS", t.__name__)
    print(f"\nAll {len(tests)} tests passed.")


def test_invalid_write_parameters_are_rejected_in_code():
    mine=[]
    for hours in (float('nan'),float('inf'),True,-1,0,9):
        assert agent.schedule_session('Python',hours,'Monday',schedule=mine).startswith('ERROR')
    assert agent.schedule_session('Python',1,'nonday',schedule=mine).startswith('ERROR')
    assert agent.schedule_session('   ',1,'Monday',schedule=mine).startswith('ERROR')
    assert mine==[]
    assert agent.schedule_session('Python',1,'Monday',schedule=mine).startswith('SUCCESS')
    assert agent.cancel_session('   ',schedule=mine).startswith('ERROR') and len(mine)==1


def test_approval_replay_and_model_parameter_cannot_override_data():
    mine=[]
    c=FakeClient(['Thought: propose\nAction: {"tool":"schedule_session","parameters":{"topic":"Python","duration_hours":1,"day":"Monday","data_mode":"demo","schedule":[]}}'])
    s=agent.AgentSession(c,schedule=mine,data_mode='repository').start('book').advance()
    assert mine==[] and s.pending
    s.resolve(True);s.resolve(True);assert len(mine)==1
    s._execute('cancel_session',{'topic':'Python'});assert len(mine)==1


def test_original_dates_and_explicit_demo_data_are_distinct():
    from datetime import date
    original=agent._read_csv('deadlines.csv','repository')
    assert original[0]['due']=='2026-12-15'
    rolling=agent._read_csv('deadlines.csv','demo')
    assert all(date.fromisoformat(r['due'])>=date.today() for r in rolling)
    assert agent._read_csv('deadlines.csv','repository')==original


def test_malformed_parameters_do_not_trigger_write():
    assert agent.parse_action('Action: {"tool":"schedule_session","parameters":[1]}') is None
    assert agent.parse_action('Action: {"tool":[],"parameters":{}}') is None
