import os
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from backend.monitoring import config
from backend.monitoring.audit import AuditLog
from backend.monitoring.mcp_sessions import group_sessions, identify_caller
from backend.monitoring.models import ActionEvent, McpCallEvent
from backend.monitoring.store import RedisCappedListStore, UpstashRestClient, RedisConnection
from frontend.pages import system_monitor_view as view
from system_common import SystemFunctions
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
        with patch.dict(os.environ, env, clear=True), patch.object(config, "_secret", return_value=None):
            self.assertEqual(config.redis_url(DeploymentSetup.STREAMLIT_TESTING), "redis://own")
            self.assertEqual(config.redis_url(DeploymentSetup.STREAMLIT_PROD), "redis://shared")

    def test_upstash_rest_credentials_are_loaded_with_setup_specific_pair_precedence(self):
        env = {
            "UPSTASH_REDIS_REST_URL": "https://shared.upstash.io/",
            "UPSTASH_REDIS_REST_TOKEN": "shared-token",
            "UPSTASH_REDIS_REST_URL_STREAMLIT_TESTING": "https://test.upstash.io/",
            "UPSTASH_REDIS_REST_TOKEN_STREAMLIT_TESTING": "test-token",
        }
        with patch.dict(os.environ, env, clear=True), patch.object(config, "_secret", return_value=None):
            testing = config.redis_config(DeploymentSetup.STREAMLIT_TESTING)
            production = config.redis_config(DeploymentSetup.STREAMLIT_PROD)
        self.assertEqual((testing.rest_url, testing.rest_token), ("https://test.upstash.io", "test-token"))
        self.assertEqual((production.rest_url, production.rest_token), ("https://shared.upstash.io", "shared-token"))

    def test_incomplete_upstash_credentials_fail_closed(self):
        env = {"UPSTASH_REDIS_REST_URL": "https://shared.upstash.io"}
        with patch.dict(os.environ, env, clear=True), patch.object(config, "_secret", return_value=None):
            result = config.redis_config(DeploymentSetup.STREAMLIT_TESTING)
        self.assertFalse(result.configured)
        self.assertIn("UPSTASH_REDIS_REST_TOKEN", result.error)

    def test_streamlit_secret_is_used_when_no_environment_value_exists(self):
        with patch.dict(os.environ, {}, clear=True), \
             patch.object(SystemFunctions, "load_dotenv", None), \
             patch.object(SystemFunctions.st, "secrets", {"UPSTASH_REDIS_REST_TOKEN": "test-token"}):
            self.assertEqual(SystemFunctions.get_secret("UPSTASH_REDIS_REST_TOKEN"), "test-token")


class UpstashRestClientTests(unittest.TestCase):
    def test_capped_write_uses_upstash_atomic_transaction(self):
        client = UpstashRestClient("https://db.upstash.io", "secret-token")
        response = Mock()
        response.json.return_value = [{"result": 1}, {"result": "OK"}]
        with patch("backend.monitoring.store.requests.post", return_value=response) as post:
            store = RedisCappedListStore(client, "eitz:streamlit_testing:actions", 30)
            store.push('{"event":"test"}')
        self.assertEqual(post.call_args.args[0], "https://db.upstash.io/multi-exec")
        self.assertEqual(post.call_args.kwargs["headers"], {"Authorization": "Bearer secret-token"})
        self.assertEqual(post.call_args.kwargs["json"], [
            ["LPUSH", "eitz:streamlit_testing:actions", '{"event":"test"}'],
            ["LTRIM", "eitz:streamlit_testing:actions", 0, 29],
        ])

    def test_shared_credentials_do_not_allow_cross_setup_audit_keys(self):
        connection = RedisConnection(config.RedisConfig(rest_url="https://db.upstash.io", rest_token="token"))
        log = AuditLog(ActionEvent, connection, config.actions_key(DeploymentSetup.STREAMLIT_PROD), 30)
        with patch.dict(os.environ, {"DEPLOYMENT_SETUP": "streamlit_testing"}, clear=True), \
             patch.object(config, "_secret", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "outside the active deployment namespace"):
                log._store()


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
