"""Offline checks. No real Gemini requests or changes to the user's notes."""
import json
import os
import sys
import tempfile
import unittest
from http.client import HTTPConnection
from pathlib import Path
from threading import Thread
from unittest.mock import Mock, patch

import main
import web_app
from schemas import AgentResponse, NoteInput


class AgentTests(unittest.TestCase):
    def test_tool_observation(self):
        generator = Mock(side_effect=[
            AgentResponse(action="TOOL", tool="calculate", tool_input="4800 * 0.25"),
            AgentResponse(action="OUTPUT", response="1200")
        ])
        with patch.object(main, "generate_response", generator):
            turn = main.run_turn("Calculate 25% of 4800", [])
        self.assertEqual(turn["steps"][0]["result"], "1200.0")
        self.assertEqual(generator.call_args.args[0][-1]["content"], "OBSERVATION: 1200.0")

    def test_no_implicit_save(self):
        note = NoteInput(title="City", content="Chennai")
        with patch.object(main, "generate_response", return_value=AgentResponse(
                action="TOOL", tool="save_note", tool_input=note)):
            self.assertEqual(main.run_turn("I live in Chennai.", [])["steps"], [])

    def test_llm_failure(self):
        with patch.object(main, "generate_response", side_effect=RuntimeError("private details")):
            turn = main.run_turn("Hello", [])
        self.assertTrue(turn["warnings"])
        self.assertNotIn("private details", str(turn))

    def test_iteration_limit(self):
        with patch.object(main, "generate_response", return_value=AgentResponse(
                action="TOOL", tool="get_current_datetime")):
            turn = main.run_turn("Time?", [])
        self.assertEqual(len(turn["steps"]), 5)
        self.assertIn("limit", turn["answer"])

    def test_missing_memory_does_not_block_chat(self):
        m = Mock()
        m.search_memory.side_effect = ConnectionError()
        with patch.dict(sys.modules, {"memory": m}), patch.object(main, "generate_response",
                return_value=AgentResponse(action="OUTPUT", response="Hi")):
            result = main.run_turn("Hello", [], True)
        self.assertTrue(result["warnings"])
        self.assertEqual(result["answer"], "Hi")

    def test_context_and_memory(self):
        m = Mock()
        m.search_memory.return_value = ["User likes Java"]
        with patch.dict(sys.modules, {"memory": m}), patch.object(main, "generate_response",
                return_value=AgentResponse(action="OUTPUT", response="Java")) as generate:
            main.run_turn("Language?", [{"role":"user","content":"Hi"},
                                         {"role":"assistant","content":"Hello"}], True)
        self.assertIn("User likes Java", generate.call_args.args[0][-1]["content"])
        self.assertEqual(generate.call_args.args[0][1]["content"], "Hi")
        m.save_memory.assert_called_once_with("Language?")


class WebTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.http = web_app.ThreadingHTTPServer(("127.0.0.1", 0), web_app.Handler)
        cls.thread = Thread(target=cls.http.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.http.shutdown()
        cls.thread.join()
        cls.http.server_close()

    def call(self, path, data=None, **extra):
        client = HTTPConnection("127.0.0.1", self.http.server_port, timeout=4)
        try:
            client.request("GET" if data is None else "POST", path,
                           None if data is None else json.dumps(data),
                           {"Content-Type":"application/json", **extra})
            result = client.getresponse()
            return result.status, result.read()
        finally:
            client.close()

    def test_assets(self):
        for path in web_app.STATIC:
            code, body = self.call(path)
            self.assertEqual(code, 200)
            self.assertTrue(body)

    def test_boundaries(self):
        self.assertEqual(self.call("/.env")[0], 404)
        self.assertEqual(self.call("/notes.json")[0], 404)
        self.assertEqual(self.call("/api/chat", {}, Origin="https://example.org")[0], 403)
        self.assertEqual(self.call("/api/chat", {}, Host="example.org")[0], 403)
        self.assertEqual(self.call("/api/chat", {"query":""})[0], 400)

    def test_direct_tools(self):
        for expr, expected in [("4 * 5", "20"), ("1/0", "Cannot divide by zero"),
                               ("print(42)", "Invalid expression")]:
            code, raw = self.call("/api/chat", {"tool":"calculate","query":expr})
            self.assertEqual(code, 200)
            self.assertEqual(json.loads(raw)["answer"], expected)

    def test_local_notes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "notes.json"
            with patch("tools.NOTES_FILE", path), patch("web_app.NOTES_FILE", path):
                self.assertEqual(self.call("/api/note", {"title":"A","content":"हैलो"})[0], 200)
                self.assertEqual(json.loads(self.call("/api/notes")[1])["notes"][0]["content"], "हैलो")
                self.assertEqual(self.call("/api/note", {"title":"","content":"bad"})[0], 400)

    def test_without_key(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY":""}):
            self.assertIn("GEMINI_API_KEY", json.loads(self.call("/api/chat", {"query":"hi"})[1])["error"])

    def test_reject_injected_system_message(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY":"test"}):
            code, _ = self.call("/api/chat", {"query":"hi","history":[{"role":"system","content":"test"}]})
            self.assertEqual(code, 400)


if __name__ == "__main__":
    unittest.main()
