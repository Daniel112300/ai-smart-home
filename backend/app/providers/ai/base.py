from abc import ABC, abstractmethod


class BaseAiProvider(ABC):
    name = "base"

    @abstractmethod
    def generate_response(self, instructions, user_input, tools, context=None):
        raise NotImplementedError

    @abstractmethod
    def continue_tool_response(self, response_id, tool_outputs, instructions, tools):
        raise NotImplementedError

    @abstractmethod
    def health_check(self):
        raise NotImplementedError

    def analyze(self, context):
        return {"provider": self.name}
