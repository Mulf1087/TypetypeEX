"""难度评分适配器。

把 DifficultyService 暴露给 QML：文本加载后异步计算难度，
避免在 UI 线程做分词动态规划（长文本可能耗时数十毫秒）。
"""

from __future__ import annotations

from PySide6.QtCore import QObject, QThreadPool, Signal, Slot

from ...domain.services.difficulty_service import DifficultyResult, DifficultyService
from ...utils.logger import log_info
from ...workers.base_worker import retain_worker
from ...workers.difficulty_worker import DifficultyWorker


class DifficultyAdapter(QObject):
    """难度评分 QML 适配器。"""

    # (score, rank, label, charCount, isValid)
    difficultyComputed = Signal(float, str, str, int, bool)

    def __init__(self, difficulty_service: DifficultyService | None = None) -> None:
        super().__init__()
        self._service = difficulty_service
        self._latest_text = ""
        self._inflight = False
        self._rerun = False
        self._workers: set[DifficultyWorker] = set()

    @Slot(str)
    def computeDifficulty(self, text: str) -> None:
        """异步计算文本难度，结果经 difficultyComputed 信号返回。

        连续调用时只保留最后一次请求，避免长文本反复计算。
        """
        if not self._service:
            self.difficultyComputed.emit(0.0, "", "", 0, False)
            return

        self._latest_text = text or ""
        if self._inflight:
            self._rerun = True
            return

        self._dispatch()

    def _dispatch(self) -> None:
        self._inflight = True
        self._rerun = False

        worker = DifficultyWorker(self._service, self._latest_text)
        self._workers.add(worker)
        worker.signals.succeeded.connect(self._on_succeeded)
        worker.signals.failed.connect(self._on_failed)
        worker.signals.finished.connect(lambda w=worker: self._release(w))
        retain_worker(worker)
        QThreadPool.globalInstance().start(worker)

    @Slot(object)
    def _on_succeeded(self, result: DifficultyResult) -> None:
        self._inflight = False
        log_info(
            f"[DifficultyAdapter] 难度计算完成: {result.display or '无效'} "
            f"({result.char_count} 字)"
        )
        self.difficultyComputed.emit(
            result.score,
            result.rank,
            result.label,
            result.char_count,
            result.is_valid,
        )
        if self._rerun:
            self._dispatch()

    @Slot(str)
    def _on_failed(self, message: str) -> None:
        self._inflight = False
        log_info(f"[DifficultyAdapter] {message}")
        self.difficultyComputed.emit(0.0, "", "", 0, False)
        if self._rerun:
            self._dispatch()

    def _release(self, worker: DifficultyWorker) -> None:
        """worker 完成后释放引用，避免 wrapper 被回收导致信号丢失。"""
        self._workers.discard(worker)
        if self._rerun and not self._inflight:
            self._dispatch()

    @Slot(str, result=str)
    def computeDifficultySync(self, text: str) -> str:
        """同步计算难度，返回形如 ``普 1.55`` 的展示文本（供探针与测试使用）。"""
        if not self._service:
            return ""
        return self._service.compute(text or "").display
