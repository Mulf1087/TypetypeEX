"""错字 / 慢字重打文本构建。

把一次跟打中"最终没改对的错字"和"打得慢的字"抽出来，按各自重复次数
拼成一段新的练习文本，用于针对性突破。

设计要点：

- **错字取最终态**：上屏时若打错则记录该位置应打的字；若随后回改正确，
  或该位置被删除，则从记录中移除。完成时留下的就是真正没改对的字。
- **慢字按耗时排序**：优先练最慢的，重复次数可与错字不同。
- **去重保序**：同一个字多次出现只保留一次，避免重打文本被单个字刷屏。

算法思路参考自开源跟打器的重打文本构建（GPL-3.0），
本模块为独立实现，未复制其代码。
"""

from __future__ import annotations

from dataclasses import dataclass, field

# 单类条目最多取多少个，避免重打文本过长失去针对性
DEFAULT_MAX_ENTRIES = 40

# 重复次数上限，防止误配置生成超长文本
MAX_REPEAT = 20


@dataclass
class RetypeRequest:
    """重打文本构建请求。"""

    # 最终错字：位置 -> 该位置应打的字
    wrong_chars: dict[int, str] = field(default_factory=dict)
    # 慢字：(文本, 平均耗时秒)
    slow_entries: list[tuple[str, float]] = field(default_factory=list)
    # 错字重复次数
    wrong_repeat: int = 3
    # 慢字重复次数
    slow_repeat: int = 2
    # 每类最多取多少条
    max_entries: int = DEFAULT_MAX_ENTRIES

    def normalized(self) -> RetypeRequest:
        """把各参数收敛到合法区间。"""
        return RetypeRequest(
            wrong_chars=dict(self.wrong_chars),
            slow_entries=list(self.slow_entries),
            wrong_repeat=_clamp_repeat(self.wrong_repeat),
            slow_repeat=_clamp_repeat(self.slow_repeat),
            max_entries=max(1, int(self.max_entries)),
        )


@dataclass(frozen=True)
class RetypeResult:
    """重打文本构建结果。"""

    text: str
    wrong_items: tuple[str, ...]
    slow_items: tuple[str, ...]

    @property
    def is_empty(self) -> bool:
        return not self.text

    @property
    def summary(self) -> str:
        """形如 ``错字 3 · 慢字 5`` 的摘要；无内容时为空串。"""
        if self.is_empty:
            return ""
        parts = []
        if self.wrong_items:
            parts.append(f"错字 {len(self.wrong_items)}")
        if self.slow_items:
            parts.append(f"慢字 {len(self.slow_items)}")
        return " · ".join(parts)


def _clamp_repeat(value: int) -> int:
    try:
        repeat = int(value)
    except (TypeError, ValueError):
        return 1
    return max(1, min(MAX_REPEAT, repeat))


class RetypeTextBuilder:
    """构建错字 / 慢字重打文本。"""

    @staticmethod
    def build(request: RetypeRequest) -> RetypeResult:
        """按请求生成重打文本。

        顺序为"错字在前、慢字在后"：错字是必须纠正的问题，慢字是提速项，
        先解决正确性再解决速度。
        """
        req = request.normalized()

        wrong_items = _unique_ordered(
            [char for _, char in sorted(req.wrong_chars.items()) if char],
            req.max_entries,
        )
        slow_items = _unique_ordered(
            [text for text, _ in req.slow_entries if text],
            req.max_entries,
        )
        # 慢字里若已包含在错字中，去掉避免重复练
        wrong_set = set(wrong_items)
        slow_items = [item for item in slow_items if item not in wrong_set]

        chunks: list[str] = []
        for item in wrong_items:
            chunks.extend([item] * req.wrong_repeat)
        for item in slow_items:
            chunks.extend([item] * req.slow_repeat)

        return RetypeResult(
            text="".join(chunks),
            wrong_items=tuple(wrong_items),
            slow_items=tuple(slow_items),
        )


def _unique_ordered(items: list[str], limit: int) -> list[str]:
    """去重并保持首次出现顺序，截断到 limit 个。"""
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        if item in seen:
            continue
        seen.add(item)
        result.append(item)
        if len(result) >= limit:
            break
    return result
