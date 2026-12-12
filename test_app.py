"""Headless UI tests for the Streamlit app (offline demo brain, no API key)."""
from streamlit.testing.v1 import AppTest


def fresh():
    at = AppTest.from_file("app.py", default_timeout=30)
    at.run()
    assert not at.exception, at.exception
    return at


def click(at, key):
    [b for b in at.button if b.key == key][0].click().run()
    assert not at.exception, at.exception


def test_loads_with_demo_brain():
    at = fresh()
    assert at.radio[0].value == "Offline demo"           # no key -> demo by default
    assert len(at.tabs) == 4


def test_example_then_approve_updates_plan():
    at = fresh()
    click(at, "start_📘 Book Python")                     # example button queues a prompt
    assert at.session_state["session"].pending is not None   # paused, waiting for a human
    assert at.session_state["schedule"] == []                # nothing written before approval
    click(at, "approve_btn")
    assert at.session_state["session"] is None
    assert len(at.session_state["schedule"]) == 1
    assert at.session_state["stats"] == {"approved": 1, "denied": 0}


def test_deny_blocks_the_write():
    at = fresh()
    click(at, "start_⚠️ Long weekend session")
    click(at, "deny_btn")
    assert at.session_state["schedule"] == []
    assert at.session_state["stats"]["denied"] == 1
    assert "did not book" in at.session_state["messages"][-1]["content"]


def test_plan_week_needs_each_approval():
    at = fresh()
    click(at, "start_🗓️ Plan my week")
    n = 0
    while at.session_state["session"] is not None:
        click(at, "approve_btn")
        n += 1
        assert n <= 5
    assert n == 3 and len(at.session_state["schedule"]) == 3


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn(); print("PASS", name)
