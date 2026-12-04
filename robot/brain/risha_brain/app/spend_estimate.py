"""Spend of a model turn that never reached its result message (review I-4).

A turn cut off by a lost connection (the Claude Code process killed, the network gone, a turn timeout)
never gets the ResultMessage that carries `total_cost_usd`, so it used to count USD 0 toward the owner's
monthly cap. This module estimates it from what the brain saw of the stream:

* tokens sent: every `message_start` stream event carries the request's input usage as the API counted
  it (input, cache write, cache read). Those figures are exact. A request whose `message_start` never
  arrived is estimated from the characters the brain sent with it (system prompt + prompt) at 4
  characters per token, all at the uncached input price.
* tokens received: a `message_delta` event carries the output tokens of its message (exact). For a
  message cut off before its `message_delta`, the streamed characters (text, tool input JSON, thinking)
  are counted at 4 characters per token, plus one token per content block.

The background worker (agent role) gets no stream events: there each AssistantMessage's `usage`, when the SDK
gives one, is taken as exact for its request (one per message_id), and otherwise its characters count at 4 per
token, with the task and the worker's prompt counted as sent.

Prices are the per-role list prices in model_routing.json (`price_usd_per_mtok`).

Error of the estimate (stated in FIXES-leftovers-brain.md item d):
* requests with a message_start: input exact; output exact if the message_delta came, else +-30 %
  (4 characters per token is a mean for English; tool JSON and other languages differ), and the tokens
  the server generated but had not yet delivered when the connection broke are missed (a few hundred
  milliseconds of generation at most, under 100 tokens for the voice model);
* a request with no message_start: the tool definitions and the earlier conversation are not counted
  (under-count), and a cached prefix is priced as uncached (over-count, up to 10 times on that part). In
  the brain's own sessions the system prompt is the largest part and is usually cached, so this branch
  usually over-counts. The owner's cap prefers an over-count to a zero.
"""
from __future__ import annotations

CHARS_PER_TOKEN = 4.0


def role_price(routing: dict, model: str | None) -> dict | None:
    """The price row (USD per million tokens) of the role whose model is `model`."""
    for row in (routing or {}).get("roles", {}).values():
        if row.get("model") == model and row.get("price_usd_per_mtok"):
            return row["price_usd_per_mtok"]
    return None


class StreamTally:
    """Feed it the stream events of one model turn; ask it for an estimate if no result message came."""

    def __init__(self):
        self.requests: list[dict] = []        # one per message_start
        self.sent_chars_unanswered = 0        # characters sent with a request not yet started
        self.result_seen = False

    def sent(self, chars: int):
        """A request left with this many characters of prompt (its message_start may never come)."""
        self.sent_chars_unanswered += max(0, int(chars))

    def feed(self, ev: dict):
        et = ev.get("type")
        if et == "message_start":
            u = (ev.get("message") or {}).get("usage") or {}
            self.requests.append({"input": int(u.get("input_tokens") or 0),
                                  "cache_write": int(u.get("cache_creation_input_tokens") or 0),
                                  "cache_read": int(u.get("cache_read_input_tokens") or 0),
                                  "output": None, "chars": 0, "blocks": 0})
            self.sent_chars_unanswered = 0     # this request's input is now known exactly
        elif not self.requests:
            return
        elif et == "content_block_start":
            self.requests[-1]["blocks"] += 1
        elif et == "content_block_delta":
            d = ev.get("delta") or {}
            for k in ("text", "partial_json", "thinking"):
                if isinstance(d.get(k), str):
                    self.requests[-1]["chars"] += len(d[k])
        elif et == "message_delta":
            u = ev.get("usage") or {}
            if u.get("output_tokens") is not None:
                self.requests[-1]["output"] = int(u["output_tokens"])

    def assistant(self, message_id: str | None, usage: dict | None, chars: int = 0):
        """An AssistantMessage without stream events (the background worker): its usage, when the SDK gives one,
        is exact for its request; several messages of one request share a message_id and the same usage, so the
        last one of an id replaces the earlier. Without usage its characters count at 4 per token."""
        ids = self.__dict__.setdefault("_ids", {})
        if usage and usage.get("input_tokens") is not None:
            rec = {"input": int(usage.get("input_tokens") or 0),
                   "cache_write": int(usage.get("cache_creation_input_tokens") or 0),
                   "cache_read": int(usage.get("cache_read_input_tokens") or 0),
                   "output": None if usage.get("output_tokens") is None else int(usage["output_tokens"]),
                   "chars": 0, "blocks": 0}
            if rec["output"] is None:                 # no output count yet: its characters at 4 per token
                rec["chars"] = int(chars)
            if message_id and message_id in ids:
                self.requests[ids[message_id]] = rec
            else:
                if message_id:
                    ids[message_id] = len(self.requests)
                self.requests.append(rec)
            self.sent_chars_unanswered = 0
        elif chars:
            if not self.requests or self.requests[-1]["output"] is not None:
                self.requests.append({"input": 0, "cache_write": 0, "cache_read": 0, "output": None,
                                      "chars": 0, "blocks": 0})
            self.requests[-1]["chars"] += int(chars)
            self.requests[-1]["blocks"] += 1

    def estimate(self, price: dict | None) -> tuple[float, dict]:
        """(USD, details). USD 0 only when nothing was sent."""
        tin = sum(r["input"] for r in self.requests)
        tcw = sum(r["cache_write"] for r in self.requests)
        tcr = sum(r["cache_read"] for r in self.requests)
        out_exact = sum(r["output"] for r in self.requests if r["output"] is not None)
        out_est = sum(r["chars"] / CHARS_PER_TOKEN + r["blocks"] for r in self.requests if r["output"] is None)
        in_est = self.sent_chars_unanswered / CHARS_PER_TOKEN
        details = {"requests_started": len(self.requests), "input_tokens": tin, "cache_write_tokens": tcw,
                   "cache_read_tokens": tcr, "output_tokens_exact": out_exact,
                   "output_tokens_estimated": round(out_est), "input_tokens_estimated": round(in_est),
                   "method": "stream usage where reported, else 4 characters per token at list price"}
        if price is None:
            details["method"] += "; no price for this model: counted at USD 0"
            return 0.0, details
        p_in = float(price["input"])
        usd = ((tin + in_est) * p_in + tcw * float(price.get("cache_write", 1.25 * p_in))
               + tcr * float(price.get("cache_read", 0.1 * p_in))
               + (out_exact + out_est) * float(price["output"])) / 1e6
        return usd, details
