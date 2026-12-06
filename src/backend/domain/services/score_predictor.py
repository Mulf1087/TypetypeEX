"""个人成绩预测。

用历史打字画像预测"这篇文章你大概要打多久、速度多少"。

**画像来源**：复用现有的单字统计（``CharStat``：累计次数 / 累计耗时 / 错误次数），
不新建存储。多字词画像暂未纳入——词组一次上屏多字，单字耗时会偏低，
纳入需要独立的词组级统计，后续可扩展。

**单字耗时平滑**：采用贝叶斯收缩 ``(真实均值 × n + 基线 × K) / (n + K)``，
K=3。单次样本只贡献 25% 权重，n=3 时与基线各半，n=10 时真实值占 77%。
这样偶然一次卡顿或走神不会完全主导预测。

**置信度**：成熟字数（样本数 ≥ 3）占总字数之比。置信度低说明这篇多为生字，
预测仅供参考。

算法思路参考自开源跟打器的成绩预测实现（GPL-3.0），
本模块为独立实现，未复制其代码。
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)

# 贝叶斯收缩的先验权重
PRIOR_WEIGHT = 3.0

# 样本数达到该值视为"成熟"（预测可信）
MATURE_SAMPLE_COUNT = 3

# 无任何历史数据时的默认基线：单字耗时（毫秒）与速度（字/分）
DEFAULT_CHAR_MS = 300.0
DEFAULT_SPEED = 200.0

# 错误罚时：与 CharStat.accumulate 保持一致
ERROR_PENALTY_MS = 500.0


@dataclass(frozen=True)
class UnitStat:
    """单个单元（字）的个人画像。"""

    text: str
    count: int
    avg_ms: float
    error_rate: float

    @property
    def is_mature(self) -> bool:
        return self.count >= MATURE_SAMPLE_COUNT


@dataclass(frozen=True)
class Prediction:
    """成绩预测结果。"""

    predicted_seconds: float
    predicted_speed: float
    char_count: int
    mature_count: int
    confidence: float
    baseline_speed: float
    has_profile: bool

    @property
    def is_valid(self) -> bool:
        return self.char_count > 0 and self.predicted_seconds > 0

    @property
    def display(self) -> str:
        """形如 ``预计 4.2 速 235（把握 68%）`` 的展示文本。"""
        if not self.is_valid:
            return ""
        return (
            f"预计 {self.predicted_seconds:.1f}s 速 {self.predicted_speed:.0f}"
            f"（把握 {self.confidence * 100:.0f}%）"
        )


class ScorePredictor:
    """个人成绩预测器。

    纯业务逻辑，不依赖 Qt。画像由调用方通过 ``predict`` 的 ``units`` 参数传入，
    便于在后台线程查询数据库后调用。
    """

    @staticmethod
    def build_baseline(units: dict[str, UnitStat]) -> tuple[float, float]:
        """从画像算个人基线：(单字耗时毫秒, 速度字/分)。

        按样本数加权平均，并同样做贝叶斯收缩——否则单个异常样本
        （如只打过一次、耗时 2000ms）会直接把全局基线拉到离谱的值。
        """
        total_count = 0
        total_ms = 0.0
        for stat in units.values():
            if stat.count <= 0 or stat.avg_ms <= 0:
                continue
            total_count += stat.count
            total_ms += stat.avg_ms * stat.count

        if total_count <= 0:
            return DEFAULT_CHAR_MS, DEFAULT_SPEED

        # 向默认值收缩：样本总量少时基线贴近默认值，样本充足后由真实数据主导
        avg_ms = (total_ms + DEFAULT_CHAR_MS * PRIOR_WEIGHT) / (
            total_count + PRIOR_WEIGHT
        )
        # 速度 = 字/分 = 60000ms / 单字耗时
        speed = 60000.0 / avg_ms if avg_ms > 0 else DEFAULT_SPEED
        return avg_ms, speed

    @staticmethod
    def predict(text: str, units: dict[str, UnitStat]) -> Prediction:
        """预测打这段文本的成绩。

        @param text: 待预测的原文
        @param units: 单字画像（字 -> UnitStat），可为空
        """
        chars = [c for c in text if not c.isspace()]
        n = len(chars)
        if n == 0:
            return Prediction(0.0, 0.0, 0, 0, 0.0, DEFAULT_SPEED, False)

        baseline_ms, baseline_speed = ScorePredictor.build_baseline(units)
        has_profile = bool(units)

        total_ms = 0.0
        mature = 0
        for char in chars:
            stat = units.get(char)
            if stat is not None and stat.count > 0 and stat.avg_ms > 0:
                # 贝叶斯收缩：样本少时向基线靠拢
                denom = stat.count + PRIOR_WEIGHT
                smoothed = (
                    stat.avg_ms * stat.count + baseline_ms * PRIOR_WEIGHT
                ) / denom
                # 错误率折算额外耗时
                smoothed += stat.error_rate * ERROR_PENALTY_MS
                if stat.is_mature:
                    mature += 1
            else:
                smoothed = baseline_ms
            total_ms += max(1.0, smoothed)

        seconds = total_ms / 1000.0
        speed = n / (seconds / 60.0) if seconds > 0 else 0.0
        confidence = mature / n if n > 0 else 0.0

        logger.debug(
            "[ScorePredictor] 预测 %d 字: %.1fs 速度 %.0f 把握 %.0f%% (画像 %d 条)",
            n,
            seconds,
            speed,
            confidence * 100,
            len(units),
        )
        return Prediction(
            predicted_seconds=round(seconds, 2),
            predicted_speed=round(speed, 1),
            char_count=n,
            mature_count=mature,
            confidence=round(confidence, 3),
            baseline_speed=round(baseline_speed, 1),
            has_profile=has_profile,
        )
