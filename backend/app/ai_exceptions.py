class AIProviderError(Exception):
    pass


class AIProviderUnavailableError(AIProviderError):
    pass


class AIProviderTimeoutError(AIProviderError):
    pass


class AIInvalidResponseError(AIProviderError):
    pass


class ToolValidationError(Exception):
    pass


class ToolExecutionError(Exception):
    pass


class ActionExpiredError(Exception):
    pass


class ActionAlreadyExecutedError(Exception):
    pass
