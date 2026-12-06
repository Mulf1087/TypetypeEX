"""成绩预测适配器。

文本加载后异步查询个人画像并预测成绩，结果经 ``predictionReady`` 信号返回。
与难度评分一样做请求合并：连续调用只保留最后一次。
"""

from __future__ import annotations

from PySide6.QtCore import QObject, QThreadPool, Signal, Slot

from ...domain.services.score_predictor import Prediction
from ...utils.logger import log_info
from ...workers.base_worker import retain_worker
from ...workers.score_prediction_worker import ScorePredictionWorker


class ScorePredictionAdapter(QObject):
    """成绩预测 QML 适配器。"""

    # (秒, 速度, 字数, 置信度, 展示文本, 是否有效)
    predictionReady = Signal(float, float, int, float, str, bool)

    def __init__(self, char_stats_service=None) -> None:
        super().__init__()
        self._char_stats_service = char_stats_service
        self._latest_text = ""
        self._inflight = False
        self._rerun = False
        self._workers: set[ScorePredictionWorker] = set()

    @Slot(str)
    def predictScore(self, text: str) -> None:
        """异步预测文本成绩。"""
        if not self._char_stats_service:
            self.predictionReady.emit(0.0, 0.0, 0, 0.0, "", False)
            return

        self._latest_text = text or ""
        if self._inflight:
            self._rerun = True
            return
        self._dispatch()

    def _dispatch(self) -> None:
        self._inflight = True
        self._rerun = False

        worker = ScorePredictionWorker(self._char_stats_service, self._latest_text)
        self._workers.add(worker)
        worker.signals.succeeded.connect(self._on_succeeded)
        worker.signals.failed.connect(self._on_failed)
        worker.signals.finished.connect(lambda w=worker: self._release(w))
        retain_worker(worker)
        QThreadPool.globalInstance().start(worker)

    @Slot(object)
    def _on_succeeded(self, result: Prediction) -> None:
        self._inflight = False
        log_info(
            f"[ScorePredictionAdapter] 预测完成: {result.display or '无效'} "
            f"({result.char_count} 字)"
        )
        self.predictionReady.emit(
            result.predicted_seconds,
            result.predicted_speed,
            result.char_count,
            result.confidence,
            result.display,
            result.is_valid,
        )
        if self._rerun:
            self._dispatch()

    @Slot(str)
    def _on_failed(self, message: str) -> None:
        self._inflight = False
        log_info(f"[ScorePredictionAdapter] {message}")
        self.predictionReady.emit(0.0, 0.0, 0, 0.0, "", False)
        if self._rerun:
            self._dispatch()

    def _release(self, worker: ScorePredictionWorker) -> None:
        self._workers.discard(worker)
        if self._rerun and not self._inflight:
            self._dispatch()
