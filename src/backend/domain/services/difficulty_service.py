"""文本难度评分服务。

思路：先做一次**最优分词**（动态规划，最小化词数，等价于最大化平均词长），
再按分词结果累加两部分量：

- 单字（未被任何词覆盖的字）：按词频排名放大贡献，排名越靠后（越生僻）贡献越大
- 多字词：按词频排名衰减贡献，排名越靠前（越常用）越能"冲淡"难度

最终 ``score = hard / water``，分值越大越难。

分词用"最小化词数"作为目标而非码长：难度评估与具体输入法方案无关，
用码长会把结果绑死在某一套编码上，而词数最小化是纯语言学意义上的最优切分。

词库由 ``scripts/build_difficulty_vocab.py`` 从仓库自带词频分档表生成，
排名语义为"数值越小越常用"。

算法思路参考自开源跟打器的难度评分实现（GPL-3.0），
本模块为独立实现，未复制其代码或数据文件。
"""

from __future__ import annotations

import json
import logging
import sys
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)

# 分词时单个词的最大长度
MAX_WORD_LENGTH = 8

# 单字贡献封顶值，防止极生僻字把总分拉到无穷大
CHAR_SCORE_CAP = 10.0

# 单字贡献的放大系数：rank ** 1.5 / CHAR_SCORE_DIVISOR
CHAR_SCORE_DIVISOR = 100_000.0

# 多字词的"冲淡"基准：water += WATER_BASE / (rank + WATER_BASE)
WATER_BASE = 2000.0

# 表外生僻汉字的等效排名（远高于词库内任何值）
UNKNOWN_CHAR_RANK = 300_000

# ASCII 字母数字的等效排名：它们不构成"认字难度"，
# 按最常用处理（贡献 0），避免纯英文文本被误判为极难。
ASCII_RANK = 0

# 难度评级阈值：(上界, 内部标识, 显示名)
# 阈值为归一化后的量纲（hard / water / 字数），经真实语料校准：
# 口水话 ≈ 0.09、新闻 ≈ 0.12、常用字表 ≈ 0.17、文言 ≈ 0.42、
# 后500 字表 ≈ 2.2、生僻字堆砌 ≈ 3.8。
RANK_TABLE: tuple[tuple[float, str, str], ...] = (
    (0.1, "miao", "淼"),
    (0.2, "shui", "水"),
    (0.8, "yi", "易"),
    (2.0, "pu", "普"),
    (3.5, "nan", "难"),
    (float("inf"), "nue", "虐"),
)


@dataclass(frozen=True)
class DifficultyResult:
    """难度评分结果。"""

    score: float
    rank: str
    label: str
    segments: tuple[str, ...]
    char_count: int
    is_valid: bool

    @property
    def display(self) -> str:
        """形如 ``普 3.21`` 的展示文本；无效文本返回空串。"""
        if not self.is_valid:
            return ""
        return f"{self.label} {self.score:.2f}"


class _TrieNode:
    """词库前缀树节点。"""

    __slots__ = ("children", "rank")

    def __init__(self) -> None:
        self.children: dict[str, _TrieNode] = {}
        # None 表示该节点不是词终点
        self.rank: int | None = None


@dataclass(frozen=True)
class _Piece:
    """分词结果的一段：文本 + 词频排名。"""

    text: str
    rank: int


@dataclass(frozen=True)
class _DpNode:
    """分词动态规划节点。"""

    word_count: int
    prev: int
    rank: int
    length: int

    @property
    def is_valid(self) -> bool:
        return self.word_count >= 0

    @classmethod
    def invalid(cls) -> _DpNode:
        return cls(-1, -1, 0, 0)


def rank_to_label(score: float) -> tuple[str, str]:
    """把难度分映射为 (内部标识, 显示名)。"""
    for upper, key, label in RANK_TABLE:
        if score < upper:
            return key, label
    return RANK_TABLE[-1][1], RANK_TABLE[-1][2]


class DifficultyService:
    """文本难度评分。

    纯业务逻辑，不依赖 Qt。词库在构造时加载一次，之后只读。
    """

    def __init__(self, vocab_path: Path | str | None = None) -> None:
        self._vocab_path = Path(vocab_path) if vocab_path else self._default_vocab_path()
        self._char_ranks: dict[str, int] = {}
        self._word_ranks: dict[str, int] = {}
        self._valid_chars: set[str] = set()
        self._trie_root = _TrieNode()
        self._loaded = False

    @staticmethod
    def _default_vocab_path() -> Path:
        """定位随包分发的词库文件。

        Nuitka 编译后 ``__file__`` 可能只是模块的相对限定名，
        ``Path(__file__).resolve()`` 会基于当前工作目录解析，
        在双击启动（cwd 为 ``/``）时找不到词库。因此这里按候选顺序探测：

        1. 可执行文件同级目录（打包运行：``<app>/Contents/MacOS/resources/...``）
        2. ``__file__`` 向上遍历（源码运行：``<repo>/resources/...``）
        """
        relative = Path("resources") / "difficulty" / "vocab.json"

        # 打包运行：sys.executable 位于 <app>/Contents/MacOS/main
        executable = Path(sys.executable).resolve()
        for base in (executable.parent, *executable.parents):
            candidate = base / relative
            if candidate.exists():
                return candidate

        # 源码运行：<repo>/src/backend/domain/services/difficulty_service.py
        here = Path(__file__).resolve()
        for parent in here.parents:
            candidate = parent / relative
            if candidate.exists():
                return candidate

        return executable.parent / relative

    @property
    def is_loaded(self) -> bool:
        """词库是否已成功加载。"""
        return self._loaded

    def ensure_loaded(self) -> bool:
        """按需加载词库；失败时保持未加载状态并返回 False。"""
        if self._loaded:
            return True
        try:
            raw = self._vocab_path.read_text(encoding="utf-8")
            data = json.loads(raw)
        except (OSError, ValueError) as exc:
            logger.warning("[DifficultyService] 词库加载失败 %s: %s", self._vocab_path, exc)
            return False

        self._char_ranks = {str(k): int(v) for k, v in data.get("chars", {}).items()}
        self._word_ranks = {str(k): int(v) for k, v in data.get("words", {}).items()}
        self._valid_chars = {str(c) for c in data.get("validChars", [])}
        self._build_trie()
        self._loaded = True
        logger.info(
            "[DifficultyService] 词库已加载: 单字 %d | 多字词 %d | 有效字符 %d",
            len(self._char_ranks),
            len(self._word_ranks),
            len(self._valid_chars),
        )
        return True

    def _build_trie(self) -> None:
        """把多字词表构建成前缀树，供分词时按起点枚举候选词。"""
        root = _TrieNode()
        for word, rank in self._word_ranks.items():
            node = root
            for char in word:
                node = node.children.setdefault(char, _TrieNode())
            node.rank = rank
        self._trie_root = root

    def compute(self, text: str) -> DifficultyResult:
        """计算文本难度。

        @param text: 待评估的原文
        @return: 难度评分结果；文本为空或全为无效字符时 ``is_valid`` 为 False
        """
        if not self.ensure_loaded():
            return DifficultyResult(0.0, "", "", (), 0, False)

        filtered = self._filter(text)
        if not filtered:
            return DifficultyResult(0.0, "", "", (), 0, False)

        pieces = self._segment_with_rank(filtered)
        hard, water = self._score_pieces(pieces)
        # 归一化：hard 随字数线性累加，不除以字数会让长文天然"更难"，
        # 评出来的是"难度总量"而非"平均难度"。除以有效字数后与文本长度无关。
        score = round(hard / water / len(filtered), 3)
        key, label = rank_to_label(score)
        return DifficultyResult(
            score,
            key,
            label,
            tuple(piece.text for piece in pieces),
            len(filtered),
            True,
        )

    def _char_rank(self, char: str) -> int:
        """查询单字排名。

        ASCII 字母数字不构成"认字难度"，按最常用处理；
        词库外的生僻汉字按最难处理。
        """
        rank = self._char_ranks.get(char)
        if rank is not None:
            return rank
        if char.isascii() and char.isalnum():
            return ASCII_RANK
        return UNKNOWN_CHAR_RANK

    def _filter(self, text: str) -> str:
        """只保留词库有效字符与 ASCII 字母数字。"""
        keep: list[str] = []
        for char in text:
            if char in self._valid_chars or (char.isascii() and char.isalnum()):
                keep.append(char)
        return "".join(keep)

    def segment(self, text: str) -> list[str]:
        """最优分词，返回纯文本分段（供外部展示）。"""
        return [piece.text for piece in self._segment_with_rank(text)]

    def _segment_with_rank(self, text: str) -> list[_Piece]:
        """最优分词：最小化词数（等价于最大化平均词长）。"""
        if not text:
            return []

        n = len(text)
        dp: list[_DpNode | None] = [None] * (n + 1)
        dp[0] = _DpNode(0, -1, 0, 0)

        for start in range(n):
            current = dp[start]
            if current is None:
                continue

            # 候选一：单字成词
            char_rank = self._char_rank(text[start])
            self._update(dp, start + 1, current, start, char_rank, 1)

            # 候选二：沿前缀树枚举以 start 为起点的词
            node = self._trie_root
            for end in range(start, n):
                node = node.children.get(text[end])
                if node is None:
                    break
                if node.rank is not None:
                    self._update(dp, end + 1, current, start, node.rank, end + 1 - start)

        if dp[n] is None:
            return [_Piece(char, self._char_rank(char)) for char in text]

        pieces: list[_Piece] = []
        pos = n
        while pos > 0:
            node = dp[pos]
            if node is None or node.prev < 0 or node.prev > pos:
                return [_Piece(char, self._char_rank(char)) for char in text]
            pieces.append(_Piece(text[node.prev : pos], node.rank))
            pos = node.prev
        pieces.reverse()
        return pieces

    @staticmethod
    def _update(
        dp: list[_DpNode | None],
        end: int,
        current: _DpNode,
        start: int,
        rank: int,
        length: int,
    ) -> None:
        """若候选切分更优（词数更少）则更新 dp[end]。"""
        candidate = _DpNode(current.word_count + 1, start, rank, length)
        existing = dp[end]
        if existing is None or candidate.word_count < existing.word_count:
            dp[end] = candidate

    @staticmethod
    def _score_pieces(pieces: list[_Piece]) -> tuple[float, float]:
        """按分词结果累加 (hard, water)。

        - 单字：``hard += min(CAP, rank ** 1.5 / DIVISOR)``，生僻字贡献大
        - 多字词：``water += BASE / (rank + BASE)``，常用词冲淡难度
        """
        hard = 0.0
        water = 1.0
        for piece in pieces:
            if len(piece.text) == 1:
                hard += min(CHAR_SCORE_CAP, (piece.rank**1.5) / CHAR_SCORE_DIVISOR)
            else:
                water += WATER_BASE / (piece.rank + WATER_BASE)
        return hard, water
