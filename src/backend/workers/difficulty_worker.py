"""后台计算文本难度的 worker。"""

from ..domain.services.difficulty_service import DifficultyResult, DifficultyService
from .base_worker import BaseWorker


class DifficultyWorker(BaseWorker):
    """在后台线程做分词动态规划，避免阻塞 UI。"""

    def __init__(self, difficulty_service: DifficultyService, text: str):
        self._service = difficulty_service
        self._text = text
        super().__init__(task=self._compute, error_prefix="文本难度计算失败")

    def _compute(self) -> DifficultyResult:
        return self._service.compute(self._text)
