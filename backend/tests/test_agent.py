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
    def test_conversation_context(self):
        from app.agents.context import conversation_context, evidence
        messages = [{"user": True, "text": "预算3000元。面向大学生"},
                    {"text": "平台京东"}, {"user": True, "text": "预算改成2000元"}]
        recent, constraints = conversation_context(messages + [{"text": "回复"}] * 12)
        self.assertEqual(len(recent), 10)
        self.assertEqual(constraints, {"预算": "预算改成2000元", "人群": "面向大学生"})
        self.assertEqual(conversation_context([]), ([], {}))
        rows = [{"title": "A", "text": "长" * 100}, {"title": "B", "text": "短"}]
        self.assertEqual([r["text"] for r in evidence(rows, 10)], ["长" * 5, "短"])
        self.assertEqual(len(rows[0]["text"]), 100)

    @patch("app.agents.graph.execute")
    @patch("app.agents.graph.complete")
    def test_replan_after_check(self, complete, execute):
        complete.side_effect = [msg('{"指令":"续航"}'), call("get_product_info"), msg("{}"),
                                msg("不确定"), msg('{"ok":false,"missing":"续航时长"}'),
                                call("analyze_market"), msg("{}"), msg("8小时"), msg('{"ok":true}')]
        execute.side_effect = [([{"id":"1","title":"耳机","text":"型号"}], "本地"),
                               ([{"id":"2","title":"样本","text":"8小时"}], "本地")]
        result = self.graph.invoke({**self.request, "constraints": {"预算":"预算200元"}}, self.cfg)
        self.assertEqual(complete.call_args_list[5].args[1]["待补充"], "续航时长")
        self.assertIn("预算200元", str(complete.call_args_list[7].args[1]))
        self.assertEqual(result["answer"], "8小时")
        self.assertEqual(len(result["sources"]), 2)
        self.assertEqual(result["replans"], 1)

    @patch("app.agents.graph.execute")
    @patch("app.agents.graph.complete")
    def test_timeout_retry(self, complete, execute):
        complete.side_effect = [msg('{"指令":"续航"}'), call("get_product_info"), call("get_product_info"),
                                msg("{}"), msg("8小时"), msg('{"ok":true}')]
        execute.side_effect = [TimeoutError(), ([{"id":"1","title":"耳机","text":"8小时"}], "本地")]
        result = self.graph.invoke(self.request, self.cfg)
        self.assertEqual(result["answer"], "8小时")
        self.assertTrue(result["results"][0]["failed"])
        self.assertEqual(result["replans"], 1)

    @patch("app.agents.graph.execute")
    @patch("app.agents.graph.complete")
    def test_replan_limit(self, complete, execute):
        complete.side_effect = [msg('{"指令":"耳机"}'), call("get_product_info"),
                                call("analyze_market"), call("compare_products")]
        execute.return_value = [], "未命中"
        result = self.graph.invoke(self.request, self.cfg)
        self.assertEqual(result["replans"], 2)
        self.assertEqual(self.graph.get_state(self.cfg).next, ("human",))
        self.assertEqual(execute.call_count, 3)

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

    @patch("app.agents.graph.execute")
    @patch("app.agents.graph.complete")
    def test_parallel_skills(self, complete, execute):
        from threading import Barrier
        barrier = Barrier(3, timeout=4)

        def tool(name, *args):
            barrier.wait()
            return [{"id": name, "title": name, "text": "样本价99元"}], "本地"

        execute.side_effect = tool
        batch = [call(k)[0]["tool_calls"][0] for k in ("analyze_market", "analyze_pricing", "compare_products")]
        complete.side_effect = [msg('{"指令":"耳机市场、价格与竞品"}'), ({"tool_calls": batch}, 3),
                                msg("{}"), msg("99元"), msg('{"ok":true}')]
        result = self.graph.invoke(self.request, self.cfg)
        self.assertEqual(len(result["sources"]), 3)
        prompt = complete.call_args_list[3].args[0]
        for label in ("市场分析", "智能定价", "竞品对比"):
            self.assertIn(label, prompt)
        self.assertNotIn("未联网核验", prompt)
        self.assertTrue(any(e["name"] == "加载技能" for e in self.events))

    def test_platform_skill(self):
        from app.agents.registry import instructions
        self.assertIn("未联网核验", instructions(["search_platform_rules"]))
        self.assertEqual(instructions(["get_product_info"]), "")

    @patch("app.services.official_rules.httpx.get")
    def test_official_rules(self, get):
        import httpx
        from app.services.official_rules import lookup
        get.return_value.text = "<p>天猫商户服务协议</p>" + "<p>入驻条件以及标准</p>" * 110
        hits, _ = lookup("天猫入驻条件", "天猫入驻条件")
        self.assertEqual(len(hits), 1)
        self.assertTrue(hits[0]["url"].startswith("https://terms.alicdn.com/"))
        self.assertFalse(lookup("天猫入驻条件", "京东入驻条件")[0])
        self.assertFalse(lookup("天猫火星移民", "天猫火星移民")[0])
        get.side_effect = httpx.ReadTimeout("timeout")
        self.assertFalse(lookup("天猫入驻条件", "天猫入驻条件")[0])

    @patch("app.agents.graph.execute")
    @patch("app.agents.graph.complete")
    def test_no_rule_is_not_a_negative_ruling(self, complete, execute):
        complete.side_effect = [msg('{"指令":"淘宝火星配送"}'), call("search_platform_rules")]
        execute.return_value = [{"id":"rules-missing", "title":"规则检索结果","text":"无匹配"}], "未命中"
        self.assertIn("无法确认", self.graph.invoke(self.request, self.cfg)["answer"])

    def test_rule_metadata_is_not_evidence(self):
        from app.agents.graph import evidence
        row = dict(title="协议", url="https://example.org/2017", text="查询时间 2026\n条款内容\n原文：2017")
        self.assertEqual(evidence([row]), [{"title": "协议", "text": "条款内容"}])

    def test_shared_resume(self):
        from app.agents.state_store import snapshot, restore
        from app.agents.state_store import shared_state
        with patch("app.agents.state_store.SessionLocal") as db:
            db.return_value.__enter__.return_value.get.return_value = None
            with shared_state("test", self.cfg, False, None) as saver:
                self.assertIsInstance(saver, MemorySaver)
        build(saver, self.events.append).invoke({**self.request, "question":"转人工"}, self.cfg)
        other = restore(snapshot(saver, self.cfg), self.cfg)
        result = build(other, self.events.append).invoke(Command(resume="回复"), self.cfg)
        self.assertEqual(result["answer"], "人工回复：回复")
