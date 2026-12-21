# agi_evolution/learning/generative/analog_gan.py
"""
[ru] GAN-адаптер оценки соответствия кандидата-аналога задаче.

Тяжёлые зависимости (``torch``) импортируются лениво только в момент оценки;
если torch недоступен, используется детерминированный косинусный fallback.
Метрика соответствия — косинус между эмбеддингом уточнённой задачи и
эмбеддингом конкатенации описаний/параметров кандидата; нормализованная
релевантность ``(cosine + 1) / 2`` сравнивается с порогом 0.75.

Слой learning может зависеть от domain и knowledge (stdlib-импорты).
[en] GAN adapter for evaluating candidate-analog alignment with the task.

``torch`` is imported lazily; when unavailable a deterministic cosine fallback
is used. Alignment remains cosine between the clarified task embedding and the
concatenated candidate embedding.
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Sequence

from agi_evolution.knowledge.hypotheses.analog_generator import (
    CosineAnalogGenerator,
    TASK_RELEVANCE_THRESHOLD,
)


class AnalogGANGenerator:
    """
    [ru] GAN-генератор/матчер аналогов с ленивым torch-бэкендом.

    При наличии torch косинус считается тензорами (и при наличии
    обученной модели/дискриминатора может быть добавлена её оценка), при
    отсутствии — используется :class:`CosineAnalogGenerator`.
    [en] Analog GAN generator/matcher with a lazy torch backend.
    """

    def __init__(
        self,
        *,
        threshold: float = TASK_RELEVANCE_THRESHOLD,
        use_torch: bool = True,
        model: Any = None,
        device: Optional[str] = None,
    ) -> None:
        self.threshold = float(threshold)
        self.use_torch = bool(use_torch)
        self.model = model
        self.device = device
        self._torch = None
        self._torch_checked = False
        self._fallback = CosineAnalogGenerator(self.threshold)

    def _load_torch(self) -> Any:
        if not self.use_torch:
            return None
        if not self._torch_checked:
            self._torch_checked = True
            try:
                import torch  # lazy heavy dependency

                self._torch = torch
            except Exception:
                self._torch = None
        return self._torch

    def _cosine(self, first: Sequence[float], second: Sequence[float]) -> Optional[float]:
        torch = self._load_torch()
        if torch is None:
            return None
        try:
            left = torch.tensor(list(first), dtype=torch.float32)
            right = torch.tensor(list(second), dtype=torch.float32)
            if self.device:
                left = left.to(self.device)
                right = right.to(self.device)
            denominator = float(torch.linalg.norm(left) * torch.linalg.norm(right))
            if denominator <= 0.0:
                return 0.0
            value = float(torch.dot(left, right)) / denominator
            return max(-1.0, min(1.0, value))
        except Exception:
            return None

    def evaluate(
        self,
        task_embedding: Sequence[float],
        candidate_embedding: Sequence[float],
        *,
        task_text: str = "",
        candidate_text: str = "",
        graph: Any = None,
        node_ids: Sequence[str] = (),
        threshold: Optional[float] = None,
    ) -> Dict[str, Any]:
        """
        [ru] Оценить кандидата: косинус эмбеддингов и нормализованная
        релевантность. ``satisfactory`` — строго выше порога.
        [en] Evaluate candidate: embedding cosine and normalized relevance.
        """
        active_threshold = float(
            self.threshold if threshold is None else threshold
        )
        cosine = self._cosine(task_embedding, candidate_embedding)
        backend = "torch"
        if cosine is None:
            result = self._fallback.evaluate(
                task_embedding,
                candidate_embedding,
                task_text=task_text,
                candidate_text=candidate_text,
                graph=graph,
                node_ids=node_ids,
                threshold=active_threshold,
            )
            result["generator"] = "analog_gan_cosine_fallback"
            result["torch_available"] = False
            return result

        relevance = max(0.0, min(1.0, (cosine + 1.0) / 2.0))
        result: Dict[str, Any] = {
            "generator": "analog_gan_cosine_torch",
            "torch_available": True,
            "backend": backend,
            "cosine": cosine,
            "raw_cosine": cosine,
            "relevance_score": relevance,
            "satisfactory": relevance > active_threshold,
            "threshold": active_threshold,
        }
        # [ru] Обученная GAN-модель (если передана) может уточнить вероятность,
        #     но базовая метрика соответствия остаётся косинусом эмбеддингов.
        # [en] An optional trained GAN model may refine a probability, while
        #     the core alignment metric stays embedding cosine.
        if self.model is not None:
            torch = self._load_torch()
            try:
                left = torch.tensor(list(task_embedding), dtype=torch.float32)
                right = torch.tensor(list(candidate_embedding), dtype=torch.float32)
                with torch.no_grad():
                    output = self.model(left, right)
                value = float(output.reshape(-1)[0]) if hasattr(output, "reshape") else float(output)
                if 0.0 <= value <= 1.0:
                    result["gan_score"] = value
            except Exception:
                pass
        return result


__all__ = ["AnalogGANGenerator", "TASK_RELEVANCE_THRESHOLD"]
