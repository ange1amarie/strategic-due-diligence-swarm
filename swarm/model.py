"""Every call to Claude goes through here, so cost is counted in one place."""
import os
import threading

from . import config


class NotConfigured(RuntimeError):
    """The model cannot be used, so the agent did not run."""


class CostLimitReached(RuntimeError):
    pass


class Budget:
    """Reserves the worst-case cost before a call, then records the real one."""

    def __init__(self, limit):
        self.limit, self.spent, self.calls = limit, 0.0, 0
        self._reserved = 0.0
        self._lock = threading.Lock()

    def reserve(self, amount):
        with self._lock:
            if self.spent + self._reserved + amount > self.limit:
                raise CostLimitReached(
                    f"the next call could take this run past its ${self.limit:.2f} limit")
            self._reserved += amount
            self.calls += 1

    def settle(self, reserved, actual):
        with self._lock:
            self._reserved -= reserved
            self.spent += actual


def _cost(input_tokens, output_tokens):
    return (input_tokens * config.INPUT_PRICE + output_tokens * config.OUTPUT_PRICE) / 1_000_000


class Claude:
    def __init__(self, budget):
        self.budget = budget
        self._client = None
        self._lock = threading.Lock()

    def _connect(self):
        key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
        if not key:
            raise NotConfigured("ANTHROPIC_API_KEY is not set")
        with self._lock:
            if self._client is None:
                import anthropic
                # No automatic retries: a retried call could cost more than was reserved.
                self._client = anthropic.Anthropic(
                    api_key=key, max_retries=0, timeout=config.MODEL_TIMEOUT_SECONDS)
            return self._client

    def _send(self, reserved, max_tokens=config.MAX_OUTPUT_TOKENS, **request):
        """Make one call, recording its cost even when it fails."""
        client = self._connect()
        self.budget.reserve(reserved)
        actual = reserved            # if the call fails, assume the worst
        try:
            reply = client.messages.create(
                model=config.MODEL, max_tokens=max_tokens, **request)
            tools = getattr(reply.usage, "server_tool_use", None)
            searches = tools.web_search_requests if tools else 0
            actual = (_cost(reply.usage.input_tokens, reply.usage.output_tokens)
                      + searches * config.WEB_SEARCH_PRICE)
        finally:
            self.budget.settle(reserved, actual)
        if reply.stop_reason != "end_turn":
            raise RuntimeError(f"the model stopped early ({reply.stop_reason})")
        return reply

    def ask(self, system, prompt, answer_type, max_tokens=config.MAX_OUTPUT_TOKENS):
        """Return an answer_type object, or raise. Never returns a partial answer."""
        self._connect()
        from anthropic import transform_schema

        # Two characters per token overstates the count, which is the safe direction.
        reserved = _cost((len(system) + len(prompt)) / 2 + 2_000, max_tokens)
        reply = self._send(
            reserved, max_tokens, system=system, messages=[{"role": "user", "content": prompt}],
            output_config={"format": {"type": "json_schema", "schema": transform_schema(answer_type)}})
        text = "".join(block.text for block in reply.content if block.type == "text")
        return answer_type.model_validate_json(text)

    def search(self, system, prompt):
        """Let Claude search the web. Return the reply's blocks, with their citations."""
        reserved = (_cost(config.WEB_INPUT_TOKENS, config.MAX_OUTPUT_TOKENS)
                    + config.MAX_WEB_SEARCHES * config.WEB_SEARCH_PRICE)
        return self._send(
            reserved, system=system, messages=[{"role": "user", "content": prompt}],
            tools=[{"type": config.WEB_SEARCH_TOOL, "name": "web_search",
                    "max_uses": config.MAX_WEB_SEARCHES,
                    "blocked_domains": config.WEB_BLOCKED_DOMAINS}]).content
