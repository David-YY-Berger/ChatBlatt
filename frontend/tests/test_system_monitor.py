import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from backend.monitoring import config
from backend.monitoring.mcp_sessions import group_sessions, identify_caller
from backend.monitoring.models import ActionEvent, McpCallEvent
from backend.monitoring.store import RedisCappedListStore
from frontend.pages import system_monitor_view as view
from system_common.DeploymentSetup import DeploymentSetup


class _Pipe:
    def __init__(self, data):
        self.data, self.ops = data, []

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def lpush(self, key, value):
        self.ops.append(lambda: self.data.setdefault(key, []).insert(0, value))

    def ltrim(self, key, start, stop):
        self.ops.append(lambda: self.data.__setitem__(key, self.data[key][start:stop + 1]))

    def execute(self):
        for op in self.ops:
            op()


class _FakeRedis:
    def __init__(self):
        self.data = {}

    def pipeline(self, transaction=True):
        return _Pipe(self.data)

    def lrange(self, key, start, stop):
        return self.data.get(key, [])[start:stop + 1]

    def llen(self, key):
        return len(self.data.get(key, []))


def _call(session, ts, outcome="success"):
    return McpCallEvent(tool="t", outcome=outcome, duration_ms=1, session=session, ts=ts)


class CappedStoreTests(unittest.TestCase):
    def test_oldest_entries_are_discarded_past_the_cap(self):
        store = RedisCappedListStore(_FakeRedis(), "k", 30)
        for i in range(35):
            store.push(str(i))
        self.assertEqual(store.size(), 30)
        recent = store.recent(100)
        self.assertEqual(recent[0], "34")
        self.assertEqual(recent[-1], "5")


class ConfigTests(unittest.TestCase):
    def test_each_setup_has_its_own_keys(self):
        keys = {config.actions_key(s) for s in DeploymentSetup}
        keys |= {config.mcp_calls_key(s) for s in DeploymentSetup}
        self.assertEqual(len(keys), 2 * len(DeploymentSetup))

    def test_setup_specific_url_wins_over_shared_url(self):
        env = {"REDIS_URL": "redis://shared", "REDIS_URL_STREAMLIT_TESTING": "redis://own"}
        with patch.dict(os.environ, env):
            self.assertEqual(config.redis_url(DeploymentSetup.STREAMLIT_TESTING), "redis://own")
            self.assertEqual(config.redis_url(DeploymentSetup.STREAMLIT_PROD), "redis://shared")


class McpSessionTests(unittest.TestCase):
    def test_forwarded_address_identifies_caller_without_storing_ip(self):
        headers = {"x-forwarded-for": "1.2.3.4, 10.0.0.1", "user-agent": "Claude"}
        a = identify_caller(headers, "10.0.0.9")
        b = identify_caller(headers, "10.0.0.7")
        self.assertEqual(a.session, b.session)
        self.assertEqual(a.session_source, "ip+user-agent")
        self.assertNotIn("1.2.3.4", repr(a))

    def test_protocol_session_id_takes_priority(self):
        caller = identify_caller({"mcp-session-id": "abc", "user-agent": "x"}, "1.1.1.1")
        self.assertEqual(caller.session_source, "mcp-session-id")

    def test_calls_are_grouped_and_split_after_idle_gap(self):
        calls = [_call("a", 10_000), _call("b", 9_990, "failure"), _call("a", 9_980), _call("a", 1_000)]
        sessions = group_sessions(calls)
        self.assertEqual(len(sessions), 3)
        self.assertEqual(sessions[0].session, "a")
        self.assertEqual(len(sessions[0].calls), 2)
        self.assertEqual(next(s for s in sessions if s.session == "b").failures, 1)


class ViewEscapingTests(unittest.TestCase):
    def test_action_details_are_html_escaped(self):
        event = ActionEvent(name="app_search", session="s", params={"text": "<script>alert(1)</script>"})
        html = view._action_row(event, event.ts)
        self.assertNotIn("<script>", html)
        self.assertIn("&lt;script&gt;", html)


class _Recorder:
    def __init__(self):
        self.events = []

    def record(self, event):
        self.events.append(event)


class AuditHookTests(unittest.TestCase):
    def test_record_audits_even_when_analytics_is_off(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        import metrics
        log, state = _Recorder(), {}
        with patch.object(metrics.st, "session_state", state), \
             patch.object(metrics, "is_testing_environment", return_value=True), \
             patch.object(metrics, "admin_params", return_value={}), \
             patch("backend.monitoring.audit.get_action_log", return_value=log):
            metrics.record("app_search", "en", search_type="entity")
        self.assertEqual(log.events[0].name, "app_search")
        self.assertEqual(log.events[0].params, {"search_type": "entity"})
        self.assertNotIn(metrics._EVENTS, state)

    def test_audit_failure_never_reaches_the_ui(self):
        import metrics
        with patch.object(metrics.st, "session_state", {}), \
             patch.object(metrics, "is_testing_environment", return_value=True), \
             patch.object(metrics, "admin_params", return_value={}), \
             patch("backend.monitoring.audit.get_action_log", side_effect=RuntimeError("boom")):
            metrics.record("page_view", "en")

    def test_mcp_call_is_recorded_with_clipped_args(self):
        import research_mcp
        log = _Recorder()

        def tool(text, limit=20):
            return None

        with patch.object(research_mcp, "get_mcp_call_log", return_value=log):
            research_mcp._record_mcp_call(tool, ("x" * 1000,), {}, "success", 5)
        event = log.events[0]
        self.assertEqual((event.tool, event.outcome), ("tool", "success"))
        self.assertLess(len(event.args["text"]), 1000)


if __name__ == "__main__":
    unittest.main()
