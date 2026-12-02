from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any


@dataclass(frozen=True)
class GroupRule:
    kind: str  # contains | exact | id | regex | default
    line_no: int
    pattern: str = ""
    group_title: str = ""
    compiled: re.Pattern[str] | None = None


def _split_arrow(raw: str, line_no: int, kind: str) -> tuple[str, str]:
    if "=>" not in raw:
        raise ValueError(f"第 {line_no} 行 ({kind}) 缺少 '=>' 分隔符")
    left, right = raw.split("=>", 1)
    left = left.strip()
    right = right.strip()
    if not left:
        raise ValueError(f"第 {line_no} 行 ({kind}) 左侧匹配条件不能为空")
    if not right:
        raise ValueError(f"第 {line_no} 行 ({kind}) 右侧分组名不能为空")
    return left, right


def parse_group_rules(text: str) -> list[GroupRule]:
    rules: list[GroupRule] = []
    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            raise ValueError(
                f"第 {line_no} 行格式错误：应为 '<指令>: <内容>'（支持 contains / exact / id / regex / default）"
            )
        kind_raw, body = line.split(":", 1)
        kind = kind_raw.strip().lower()
        body = body.strip()

        if kind == "default":
            if not body:
                raise ValueError(f"第 {line_no} 行 (default) 默认分组名不能为空")
            rules.append(GroupRule(kind="default", line_no=line_no, group_title=body))
        elif kind in {"contains", "exact", "id"}:
            left, right = _split_arrow(body, line_no, kind)
            rules.append(
                GroupRule(kind=kind, line_no=line_no, pattern=left, group_title=right)
            )
        elif kind == "regex":
            left, right = _split_arrow(body, line_no, kind)
            try:
                compiled = re.compile(left)
            except re.error as exc:
                raise ValueError(f"第 {line_no} 行 (regex) 正则语法错误：{exc}") from exc
            rules.append(
                GroupRule(
                    kind="regex",
                    line_no=line_no,
                    pattern=left,
                    group_title=right,
                    compiled=compiled,
                )
            )
        else:
            raise ValueError(
                f"第 {line_no} 行未知指令 '{kind}'（支持 contains / exact / id / regex / default）"
            )
    return rules


class GroupRuleEngine:
    """First-match-wins rule engine for channel group_title."""

    def __init__(self, rules_text: str) -> None:
        self.rules_text = rules_text
        self.rules = parse_group_rules(rules_text)

    def apply(
        self,
        tvg_name: str,
        channel_name: str = "",
        tvg_id: str = "",
    ) -> str:
        tname = str(tvg_name or "")
        cname = str(channel_name or "")
        tid = str(tvg_id or "")
        default_group = "其他频道"

        for rule in self.rules:
            if rule.kind == "default":
                default_group = rule.group_title
            elif rule.kind == "id":
                if tid and tid == rule.pattern:
                    return rule.group_title
            elif rule.kind == "exact":
                if tname == rule.pattern or (cname and cname == rule.pattern):
                    return rule.group_title
            elif rule.kind == "contains":
                if rule.pattern in tname or (cname and rule.pattern in cname):
                    return rule.group_title
            elif rule.kind == "regex":
                assert rule.compiled is not None
                if rule.compiled.search(tname) or (cname and rule.compiled.search(cname)):
                    return rule.group_title

        return default_group


DEFAULT_GROUP_KEYWORDS: dict[str, str] = {
    "CCTV": "央视频道",
    "CGTN": "央视频道",
    "山东": "山东频道",
    "齐鲁": "山东频道",
    "卫视": "卫视频道",
    "剧场": "轮播频道",
    "影院": "轮播频道",
}


def default_group_rules_from_config(formatter_cfg: dict[str, Any] | None = None) -> str:
    cfg = formatter_cfg or {}
    kw_map = cfg.get("group_title_map_by_channel_name_keywords") or DEFAULT_GROUP_KEYWORDS
    lines = ["# 按顺序匹配，命中第一条即生效"]
    for kw, group in kw_map.items():
        lines.append(f"contains: {kw} => {group}")
    lines.append("")
    lines.append("default: 其他频道")
    return "\n".join(lines) + "\n"
