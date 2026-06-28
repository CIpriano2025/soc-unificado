from __future__ import annotations

from llm_client import TaskType, get_client
from llm_client.prompts import SystemPrompts as SysPrompts


class TestTaskType:
    def test_all_values(self):
        expected = {
            "summarize_alert",
            "assist_rule",
            "generate_doc",
            "analyze_log",
            "report_daily",
        }
        actual = {m.value for m in TaskType}
        assert actual == expected


    def test_enum_members(self):
        assert TaskType.SUMMARIZE_ALERT.value == "summarize_alert"
        assert TaskType.ASSIST_RULE.value == "assist_rule"
        assert TaskType.GENERATE_DOC.value == "generate_doc"
        assert TaskType.ANALYZE_LOG.value == "analyze_log"
        assert TaskType.REPORT_DAILY.value == "report_daily"



class TestSystemPrompts:
    def test_get_returns_all_prompts(self):
        for task in TaskType:
            prompt = SysPrompts.get(task)
            assert isinstance(prompt, str)
            assert len(prompt) > 20


    def test_prompts_are_distinct(self):
        prompts = {task: SysPrompts.get(task) for task in TaskType}
        assert len(set(prompts.values())) == len(TaskType)


    def test_summarize_alert_prompt(self):
        prompt = SysPrompts.get(TaskType.SUMMARIZE_ALERT)
        assert "SOC analyst" in prompt
        assert "summarize" in prompt.lower()


    def test_assist_rule_prompt(self):
        prompt = SysPrompts.get(TaskType.ASSIST_RULE)
        assert "Sigma" in prompt


    def test_generate_doc_prompt(self):
        prompt = SysPrompts.get(TaskType.GENERATE_DOC)
        assert "documentation" in prompt.lower()


    def test_analyze_log_prompt(self):
        prompt = SysPrompts.get(TaskType.ANALYZE_LOG)
        assert "log analyst" in prompt.lower()


    def test_report_daily_prompt(self):
        prompt = SysPrompts.get(TaskType.REPORT_DAILY)
        assert "shift lead" in prompt.lower()



class TestGetClient:
    def test_without_api_key_returns_instance(self):
        client = get_client(api_key="")
        assert client is not None
        assert client.api_key == ""
        assert client.model == "deepseek-chat"


    def test_default_base_url(self):
        client = get_client(api_key="test-key")
        assert "api.deepseek.com" in client.base_url


    def test_passed_api_key_overrides_default(self):
        client = get_client(api_key="explicit-key")
        assert client.api_key == "explicit-key"



class TestLLMClientMethods:
    def test_summarize_alert_returns_string_on_error(self):
        client = get_client(api_key="invalid", timeout=2)
        result = client.summarize_alert("test alert")
        assert result.startswith("[LLM error:")


    def test_assist_rule_returns_string_on_error(self):
        client = get_client(api_key="invalid", timeout=2)
        result = client.assist_rule("test rule")
        assert result.startswith("[LLM error:")


    def test_generate_doc_returns_string_on_error(self):
        client = get_client(api_key="invalid", timeout=2)
        result = client.generate_doc("test doc")
        assert result.startswith("[LLM error:")


    def test_analyze_logs_returns_string_on_error(self):
        client = get_client(api_key="invalid", timeout=2)
        result = client.analyze_logs("test log")
        assert result.startswith("[LLM error:")


    def test_daily_report_returns_string_on_error(self):
        client = get_client(api_key="invalid", timeout=2)
        result = client.daily_report("test data")
        assert result.startswith("[LLM error:")


    def test_custom_model(self):
        client = get_client(api_key="x", model="deepseek-reasoner")
        assert client.model == "deepseek-reasoner"
