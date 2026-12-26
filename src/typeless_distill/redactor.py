"""Local privacy redactor for Typeless transcripts before sharing with an Agent or exporting."""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class RedactionRule:
    name: str
    pattern: re.Pattern[str]
    replacement: str


DEFAULT_REDACTION_RULES: tuple[RedactionRule, ...] = (
    # High-confidence API keys / secrets / tokens
    RedactionRule(
        "api_key",
        re.compile(
            r"\b(?:sk-[A-Za-z0-9_-]{16,}|ghp_[A-Za-z0-9]{20,}|gho_[A-Za-z0-9]{20,}|"
            r"AIza[0-9A-Za-z_-]{20,}|AKIA[0-9A-Z]{16}|xox[baprs]-[0-9A-Za-z-]{16,})\b"
        ),
        "[API_KEY]",
    ),
    RedactionRule(
        "bearer_token",
        re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._-]{16,}\b"),
        "Bearer [TOKEN]",
    ),
    RedactionRule(
        "url_secret_param",
        re.compile(
            r"(?i)([?&](?:api_?key|token|access_token|secret|password|auth)=)([^&\s]+)"
        ),
        r"\1[REDACTED]",
    ),
    # Email addresses
    RedactionRule(
        "email",
        re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
        "[EMAIL]",
    ),
    # Chinese mainland mobile numbers (11 digits starting with 1[3-9])
    RedactionRule(
        "cn_phone",
        re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)"),
        "[PHONE]",
    ),
    # International phone numbers with separators (e.g. +86-138-0013-8000, +1 415-555-0199)
    RedactionRule(
        "intl_phone",
        re.compile(r"(?<!\w)\+\d{1,3}[\s-]?\d{2,4}[\s-]?\d{3,4}[\s-]?\d{3,4}(?!\d)"),
        "[PHONE]",
    ),
    # Chinese 18-char Resident ID numbers
    RedactionRule(
        "cn_id_card",
        re.compile(r"(?<!\d)[1-9]\d{5}(?:19|20)\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])\d{3}[\dXx](?!\d)"),
        "[ID_CARD]",
    ),
    # Public & private IPv4 addresses (keep version strings like 1.2.3 out by requiring 4 octets)
    RedactionRule(
        "ipv4",
        re.compile(
            r"(?<!\d)(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)(?!\d)"
        ),
        "[IP_ADDR]",
    ),
)


class PrivacyRedactor:
    """Deterministic local PII scrubber with match statistics."""

    def __init__(
        self,
        enabled: bool = True,
        extra_words: Iterable[str] | None = None,
    ) -> None:
        self.enabled = enabled
        self.counts: Counter[str] = Counter()
        self._extra_patterns: list[re.Pattern[str]] = []
        if extra_words:
            for word in extra_words:
                cleaned = word.strip()
                if cleaned:
                    self._extra_patterns.append(re.compile(re.escape(cleaned), re.IGNORECASE))

    def redact(self, text: str) -> str:
        if not self.enabled or not text:
            return text

        result = text
        for rule in DEFAULT_REDACTION_RULES:
            result, n = rule.pattern.subn(rule.replacement, result)
            if n:
                self.counts[rule.name] += n

        for idx, pat in enumerate(self._extra_patterns):
            result, n = pat.subn("[CUSTOM_REDACTED]", result)
            if n:
                self.counts[f"custom_word_{idx + 1}"] += n

        return result

    def summary(self) -> dict[str, int]:
        return dict(self.counts)
