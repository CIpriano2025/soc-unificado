from enum import Enum


class TaskType(str, Enum):
    SUMMARIZE_ALERT = "summarize_alert"
    ASSIST_RULE = "assist_rule"
    GENERATE_DOC = "generate_doc"
    ANALYZE_LOG = "analyze_log"
    REPORT_DAILY = "report_daily"


class SystemPrompts:
    PROMPTS = {
        TaskType.SUMMARIZE_ALERT: (
            "You are a senior SOC analyst. Summarize the following security alert "
            "in 3 lines or less: what happened, severity, recommended action."
        ),
        TaskType.ASSIST_RULE: (
            "You are a detection engineer specializing in Sigma rules. Assist with "
            "creating or validating detection rules. All rules must be validated by "
            "a human before deployment."
        ),
        TaskType.GENERATE_DOC: (
            "You are a technical writer for a security operations center. Generate "
            "clear, concise documentation following the project's standards."
        ),
        TaskType.ANALYZE_LOG: (
            "You are a log analyst. Analyze the following log entries and identify "
            "patterns, anomalies, or indicators of compromise. This is analysis only "
            "— no automated decisions."
        ),
        TaskType.REPORT_DAILY: (
            "You are a SOC shift lead. Generate a daily operations report from the "
            "following data: alert counts, response actions, open incidents, and "
            "notable events."
        ),
    }

    @classmethod
    def get(cls, task: TaskType) -> str:
        return cls.PROMPTS[task]
