import unittest
from unittest.mock import patch
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command
from app.agents.graph import build


def call(name):
    return {"tool_calls": [{"function": {"name": name, "arguments": '{"query":"耳机"}'}}]}, 4


def msg(text):
    return {"content": text}, 5


class AgentTests(unittest.TestCase):
    def setUp(self):
        self.events = []
        self.graph = build(MemorySaver(), self.events.append)
        self.cfg = {"configurable": {"thread_id": "test"}}
        self.request = {"history": [], "question":"耳机续航", "sources":[], "results":[],
                        "tokens":0, "retries":0, "answer":""}

    def test_interrupt(self):
        self.graph.invoke({**self.request, "question":"转人工"}, self.cfg)
        self.assertTrue(self.graph.get_state(self.cfg).next)
        value = self.graph.invoke(Command(resume="核实后回复"), self.cfg)
        self.assertEqual(value["answer"], "人工回复：核实后回复")
        self.assertFalse(self.graph.get_state(self.cfg).next)

    @patch("app.agents.graph.execute")
    @patch("app.agents.graph.complete")
    def test_retry(self, complete, execute):
        complete.side_effect = [msg('{"指令":"续航"}'), call("get_product_info"), msg("{}"),
                                msg("10小时"), msg('{"ok":false}'), msg("8小时"), msg('{"ok":true}')]
        execute.return_value = [{"id":"1", "title":"耳机", "text":"8小时"}], "测试"
        result = self.graph.invoke(self.request, self.cfg)
        self.assertEqual(result["answer"], "8小时")
        self.assertEqual(result["retries"], 1)
        self.assertEqual(len(result["sources"]), 1)

    @patch("app.agents.graph.complete")
    def test_missing(self, complete):
        complete.side_effect = [msg('{"指令":"查物流"}'),msg('{"action":"ask","text":"请提供单号"}')]
        self.assertEqual(self.graph.invoke(self.request,self.cfg)["answer"],"请提供单号")
