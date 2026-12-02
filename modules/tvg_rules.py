from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any


@dataclass(frozen=True)
class TvgRule:
    kind: str  # strip | replace | regex | id | exact
    line_no: int
    tokens: tuple[str, ...] = ()
    pattern: str = ""
    replacement: str = ""
    compiled: re.Pattern[str] | None = None


def _parse_strip_tokens(raw: str) -> tuple[str, ...]:
    """Parse comma-separated strip tokens, supporting quoted tokens like \" \"."""
    tokens: list[str] = []
    i = 0
    n = len(raw)
    while i < n:
        while i < n and raw[i] in " \t,":
            i += 1
        if i >= n:
            break
        if raw[i] in {'"', "'"}:
            quote = raw[i]
            i += 1
            buf: list[str] = []
            while i < n and raw[i] != quote:
                if raw[i] == "\\" and i + 1 < n:
                    i += 1
                buf.append(raw[i])
                i += 1
            if i < n and raw[i] == quote:
                i += 1
            token = "".join(buf)
            if token:
                tokens.append(token)
        else:
            start = i
            while i < n and raw[i] != ",":
                i += 1
            token = raw[start:i].strip()
            if token:
                tokens.append(token)
    return tuple(tokens)


def _split_arrow(raw: str, line_no: int, kind: str) -> tuple[str, str]:
    if "=>" not in raw:
        raise ValueError(f"第 {line_no} 行 ({kind}) 缺少 '=>' 分隔符")
    left, right = raw.split("=>", 1)
    left = left.strip()
    right = right.strip()
    if len(left) >= 2 and left[0] == left[-1] and left[0] in {'"', "'"}:
        left = left[1:-1]
    if len(right) >= 2 and right[0] == right[-1] and right[0] in {'"', "'"}:
        right = right[1:-1]
    if not left:
        raise ValueError(f"第 {line_no} 行 ({kind}) 左侧匹配条件不能为空")
    return left, right


def parse_tvg_rules(text: str) -> list[TvgRule]:
    rules: list[TvgRule] = []
    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            raise ValueError(
                f"第 {line_no} 行格式错误：应为 '<指令>: <内容>'（支持 strip / replace / regex / id / exact）"
            )
        kind_raw, body = line.split(":", 1)
        kind = kind_raw.strip().lower()
        body = body.strip()

        if kind == "strip":
            tokens = _parse_strip_tokens(body)
            if not tokens:
                raise ValueError(f"第 {line_no} 行 (strip) 至少需要一个要删除的字符")
            rules.append(TvgRule(kind="strip", line_no=line_no, tokens=tokens))
        elif kind in {"replace", "id", "exact"}:
            left, right = _split_arrow(body, line_no, kind)
            rules.append(
                TvgRule(kind=kind, line_no=line_no, pattern=left, replacement=right)
            )
        elif kind == "regex":
            left, right = _split_arrow(body, line_no, kind)
            try:
                compiled = re.compile(left)
            except re.error as exc:
                raise ValueError(f"第 {line_no} 行 (regex) 正则语法错误：{exc}") from exc
            rules.append(
                TvgRule(
                    kind="regex",
                    line_no=line_no,
                    pattern=left,
                    replacement=right,
                    compiled=compiled,
                )
            )
        else:
            raise ValueError(
                f"第 {line_no} 行未知指令 '{kind}'（支持 strip / replace / regex / id / exact）"
            )

    return rules


class TvgNameRuleEngine:
    """Executes an ordered pipeline of DSL rules to compute tvg_name."""

    def __init__(self, rules_text: str) -> None:
        self.rules_text = rules_text
        self.rules = parse_tvg_rules(rules_text)

    def apply(self, channel_name: str, tvg_id: str = "") -> str:
        value = str(channel_name or "")
        tid = str(tvg_id or "")

        for rule in self.rules:
            if rule.kind == "strip":
                for token in rule.tokens:
                    value = value.replace(token, "")
            elif rule.kind == "replace":
                value = value.replace(rule.pattern, rule.replacement)
            elif rule.kind == "regex":
                assert rule.compiled is not None
                value = rule.compiled.sub(rule.replacement, value)
            elif rule.kind == "id":
                if tid and tid == rule.pattern:
                    return rule.replacement
            elif rule.kind == "exact":
                if value == rule.pattern:
                    value = rule.replacement

        return value


DEFAULT_ID_MAP: dict[str, str] = {
    "8": "CCTV5+",
}

DEFAULT_EXACT_MAP: dict[str, str] = {
    "CCTV少儿": "CCTV14",
    "CCTV4中文国际欧洲": "CCTV4欧洲",
    "CCTV4中文国际美洲": "CCTV4美洲",
    "CCTV17农业": "CCTV17",
    "CGTN英语": "CGTN",
    "CGTN英文纪录": "CGTN纪录",
    "CGTN西班牙语": "CGTN西语",
    "CGTN阿拉伯语": "CGTN阿语",
    "山东教育卫视": "山东教育",
    "山东广播电视台经济广播": "山东经济广播",
    "KAKU少儿": "卡酷少儿",
    "汽摩频道": "汽摩",
    "齐鲁": "山东齐鲁",
    "居家购物": "山东居家购物",
}


def default_rules_from_config(formatter_cfg: dict[str, Any] | None = None) -> str:
    cfg = formatter_cfg or {}
    lines = [
        "# 1. 删除常见画质字样与空格",
        'strip: 超高清, 高清, 标清, " "',
        "",
    ]

    id_map = cfg.get("tvg_name_map_by_tvg_id") or DEFAULT_ID_MAP
    if id_map:
        lines.append("# 2. 按频道号 (tvg_id) 精确映射")
        for k, v in id_map.items():
            lines.append(f"id: {k} => {v}")
        lines.append("")

    name_map = cfg.get("tvg_name_map_by_tvg_name") or DEFAULT_EXACT_MAP
    if name_map:
        lines.append("# 3. 按名称精确重命名")
        for k, v in name_map.items():
            lines.append(f"exact: {k} => {v}")
        lines.append("")

    lines.extend(
        [
            "# 4. 规范化 CCTV1-17（去掉中文后缀，保留 + / K / 欧洲 / 美洲）",
            r"regex: ^(CCTV(?:1[0-7]|[1-9]))(?!\d|\+|$|K$|欧洲$|美洲$).+$ => \1",
        ]
    )
    return "\n".join(lines) + "\n"
