"""构建本地难度评分词库。

数据来源全部为仓库自带资源（MIT 授权范围内），不引入任何外部词频数据：

- ``resources/trainer/{1..9}*.txt``  单字频次分档表（前500 / 中500 / 后500 … 4001-4500），
  各表内按词频降序排列，拼接后即为一份 0..4494 的词频排名。
- ``resources/trainer/14.常用词1500.txt`` 与 ``15.常用词3000.txt``  多字词表，
  同样按常用度降序排列。
- ``resources/ziti/小鹤字提.txt``  码表，用于标记"可打出的字"（validChar）。

输出 ``resources/difficulty/vocab.json``：

```json
{
  "chars": {"的": 0, "一": 1, ...},       // 单字 -> 词频排名（0 最常用）
  "words": {"什么": 0, "你的": 1, ...},   // 多字词 -> 词频排名
  "validChars": ["的", "一", ...]         // 参与评分的字符集合
}
```

排名语义：数值越小越常用。难度分对单字用 ``rank ** 1.5`` 放大，
对多字词用 ``2000 / (rank + 2000)`` 衰减，因此排名刻度需与真实语料量级相当。
这里按 Zipf 定律把"表内序号"映射为"等效排名"，使常用字与生僻字拉开差距。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TRAINER_DIR = REPO_ROOT / "resources" / "trainer"
ZITI_PATH = REPO_ROOT / "resources" / "ziti" / "小鹤字提.txt"
OUTPUT_PATH = REPO_ROOT / "resources" / "difficulty" / "vocab.json"

# 单字频次表，按档位顺序拼接（每档内部已按词频降序）
CHAR_FILES = [
    "1.前500.txt",
    "2.中500.txt",
    "3.后500.txt",
    "4.1501-2000.txt",
    "5.2001-2500.txt",
    "6.2501-3000.txt",
    "7.3001-3500.txt",
    "8.3501-4000.txt",
    "9.4001-4500.txt",
]

# 多字词表，按常用度顺序拼接
WORD_FILES = [
    "14.常用词1500.txt",
    "15.常用词3000.txt",
]

# 排名刻度：把表内序号映射为等效词频排名。
# 单字表覆盖常用 4500 字，真实语料中第 1 字与第 4500 字的频次差距约 4 个数量级，
# 用 Zipf 指数放大以贴合该量级；多字词表覆盖 3000 词，差距约 2 个数量级。
CHAR_ZIPF_EXPONENT = 1.15
CHAR_RANK_SCALE = 1.0
WORD_ZIPF_EXPONENT = 0.85
WORD_RANK_SCALE = 12.0

# 表外生僻字的等效排名（远高于表内任何值，接近"最难"档）
UNKNOWN_CHAR_RANK = 300_000


def read_lines(path: Path) -> list[str]:
    """读取文本行，去除首尾空白并丢弃空行。"""
    if not path.exists():
        raise FileNotFoundError(f"缺少词表文件: {path}")
    return [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def load_char_ranks() -> dict[str, int]:
    """按档位顺序拼接单字表，返回 单字 -> 等效排名。"""
    seen: dict[str, int] = {}
    order = 0
    for name in CHAR_FILES:
        for char in read_lines(TRAINER_DIR / name):
            if len(char) != 1 or char in seen:
                continue
            seen[char] = order
            order += 1
    return {char: _scale_rank(idx, CHAR_ZIPF_EXPONENT, CHAR_RANK_SCALE) for char, idx in seen.items()}


def load_word_ranks() -> dict[str, int]:
    """按常用度顺序拼接多字词表，返回 词 -> 等效排名。"""
    seen: dict[str, int] = {}
    order = 0
    for name in WORD_FILES:
        for word in read_lines(TRAINER_DIR / name):
            if len(word) < 2 or word in seen:
                continue
            seen[word] = order
            order += 1
    return {word: _scale_rank(idx, WORD_ZIPF_EXPONENT, WORD_RANK_SCALE) for word, idx in seen.items()}


def _scale_rank(index: int, exponent: float, scale: float) -> int:
    """把表内序号按 Zipf 定律映射为等效词频排名（0 最常用）。"""
    return int(round(scale * (index**exponent)))


def load_valid_chars(char_ranks: dict[str, int]) -> list[str]:
    """收集参与评分的字符：频次表内的字 + 字提覆盖的字。"""
    valid = set(char_ranks)
    if ZITI_PATH.exists():
        for line in ZITI_PATH.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            head = line.split("\t", 1)[0].strip()
            if len(head) == 1:
                valid.add(head)
    return sorted(valid)


def main() -> int:
    char_ranks = load_char_ranks()
    word_ranks = load_word_ranks()
    valid_chars = load_valid_chars(char_ranks)

    if not char_ranks or not word_ranks:
        print("词表为空，构建失败", file=sys.stderr)
        return 1

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "chars": char_ranks,
        "words": word_ranks,
        "validChars": valid_chars,
    }
    OUTPUT_PATH.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )

    size_kb = OUTPUT_PATH.stat().st_size / 1024
    print(f"单字 {len(char_ranks)} 条 | 多字词 {len(word_ranks)} 条 | 有效字符 {len(valid_chars)} 个")
    print(f"单字排名范围 {min(char_ranks.values())} - {max(char_ranks.values())}")
    print(f"多字词排名范围 {min(word_ranks.values())} - {max(word_ranks.values())}")
    print(f"输出 {OUTPUT_PATH.relative_to(REPO_ROOT)} ({size_kb:.0f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
