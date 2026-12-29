import unittest

from skills.tart.cua.bridge import is_guest_app_access


class GuestAppAccessTests(unittest.TestCase):
    def setUp(self):
        self.request = {
            "serverName": "cua_repl",
            "mode": "form",
            "message": 'Allow Computer Use to use "TextEdit"?',
            "requestedSchema": {"type": "object", "properties": {}},
            "_meta": {
                "codex_approval_kind": "mcp_tool_call",
                "connector_id": "computer-use",
                "riskLevel": "low",
                "persist": ["session", "always"],
                "tool_name": "get_app_state",
                "tool_params": {"app": "com.apple.TextEdit"},
                "tool_params_display": [{"name": "app", "value": "TextEdit"}],
            },
        }

    def test_routine_access(self):
        self.assertTrue(is_guest_app_access(self.request))

    def test_other_prompts_still_require_a_decision(self):
        meta = self.request["_meta"]
        for change in (
            {"message": "Allow Computer Use to delete this document?"},
            {"requestedSchema": {"type": "object", "properties": {"answer": {"type": "string"}}}},
            {"_meta": {**meta, "riskLevel": "high"}},
            {"_meta": {**meta, "connector_id": "another-connector"}},
            {"_meta": {**meta, "persist": ["always"]}},
            {"_meta": {**meta, "tool_params": {**meta["tool_params"], "path": "report.txt"}}},
            {"_meta": None},
        ):
            with self.subTest(change=change):
                self.assertFalse(is_guest_app_access({**self.request, **change}))
