"""后台预测成绩的 worker。"""

from ..domain.services.score_predictor import Prediction, ScorePredictor, UnitStat
from .base_worker import BaseWorker


class ScorePredictionWorker(BaseWorker):
    """在后台线程查询画像并预测成绩，避免阻塞 UI。"""

    def __init__(self, char_stats_service, text: str):
        self._char_stats_service = char_stats_service
        self._text = text
        super().__init__(task=self._predict, error_prefix="成绩预测失败")

    def _predict(self) -> Prediction:
        chars = {c for c in self._text if not c.isspace()}
        units: dict[str, UnitStat] = {}
        if self._char_stats_service and chars:
            try:
                stats = self._char_stats_service.get_batch(sorted(chars))
            except Exception:
                stats = []
            for stat in stats or []:
                count = int(getattr(stat, "char_count", 0) or 0)
                if count <= 0:
                    continue
                error_count = int(getattr(stat, "error_char_count", 0) or 0)
                units[stat.char] = UnitStat(
                    text=stat.char,
                    count=count,
                    avg_ms=float(getattr(stat, "avg_ms", 0.0) or 0.0),
                    error_rate=error_count / count,
                )
        return ScorePredictor.predict(self._text, units)
