"""Shared stage interface for the typing processing pipeline."""
from abc import ABC, abstractmethod

class PipelineStage(ABC):
    name = ''

    @abstractmethod
    def run(self, context):
        """Transform one submission in the shared context."""
