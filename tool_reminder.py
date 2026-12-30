#!/usr/bin/env python3
"""Door VI The Reindeer Stables: give Euthymia (0gm-2.0) one function-calling
tool of her own that uses what she remembers.

Tool: create_reminder_from_memory
The model must recall a rule/decision from its 0GM-2.0 memory (nothing about
the answer is in the prompt), then call the tool to register a reminder based
on that memory. The tool really executes locally: it appends the reminder to
data/reminders.jsonl with an id and returns that record as the tool result.
The model then answers finally, confirming what it remembered and stored.

Model 0gm-2.0, header X-0G-Source-Id: advent-of-0g on every call, API key from
the claim pc.0g.ai account via the custom.0g-router connector surrogate.
The key value is never printed or recorded.
"""
import datetime
import json
import pathlib
import sys
import urllib.request
import uuid

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response

BASE = pathlib.Path(__file__).resolve().parent
DATA = BASE / "data"
REMINDERS = DATA / "reminders.jsonl"
TRANSCRIPT = DATA / "transcript.json"

PROMPT = (
    "Euthymia, today I am giving you a tool of your own: "
    "create_reminder_from_memory. Use it now. From what you remember about me, "
    "what is my rule when I say stop or park? Do not ask me and do not guess "
    "from this message; use your memory. Then call create_reminder_from_memory "
    "to register a reminder for yourself based on that remembered rule: the "
    "title should name the rule, and the detail should state the rule exactly "
    "as you remember it, so future-you honors it. After the tool returns, "
    "confirm briefly what you remembered and the reminder id you received."
)

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "create_reminder_from_memory",
            "description": (
                "Register a reminder for Euthymia based on a rule or decision "
                "she recalls from her long-term memory. Writes the reminder to "
                "local storage and returns its id."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {
                        "type": "string",
                        "description": "Short title naming the remembered rule or decision.",
                    },
                    "detail": {
                        "type": "string",
                        "description": "The remembered rule or decision, stated exactly as recalled, so it can be honored later.",
                    },
                    "remind_when": {
                        "type": "string",
                        "description": "When this reminder applies, e.g. 'whenever Qiqizein says stop or park'.",
                    },
                },
                "required": ["title", "detail", "remind_when"],
            },
        },
    }
]


def execute_tool(name, arguments):
    if name != "create_reminder_from_memory":
        return {"ok": False, "error": f"unknown tool {name}"}
    record = {
        "id": "rem-" + uuid.uuid4().hex[:12],
        "tool": name,
        "title": arguments.get("title", ""),
        "detail": arguments.get("detail", ""),
        "remind_when": arguments.get("remind_when", ""),
        "created_at": datetime.datetime.now(datetime.timezone.utc)
        .isoformat()
        .replace("+00:00", "Z"),
        "source": "0gm-2.0 memory, Advent of 0G Door VI",
    }
    DATA.mkdir(parents=True, exist_ok=True)
    with REMINDERS.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return {"ok": True, "reminder": record}


def call_model(messages, tool_choice="auto"):
    body = json.dumps(
        {
            "model": "0gm-2.0",
            "messages": messages,
            "tools": TOOLS,
            "tool_choice": tool_choice,
            "max_tokens": 1200,
            "stream": False,
        }
    ).encode()
    req = urllib.request.Request(
        "https://router-api.0g.ai/v1/chat/completions",
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "X-0G-Source-Id": "advent-of-0g",
        },
    )
    add_surrogate_to_request(req, "custom.0g-router", allowed_hosts=["router-api.0g.ai"])

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a):
            raise RuntimeError("redirect refused")

    import http.client
    import time

    last_err = None
    for attempt in range(3):
        try:
            # rebuild request each attempt so the surrogate is attached fresh
            req2 = urllib.request.Request(
                "https://router-api.0g.ai/v1/chat/completions",
                data=body,
                method="POST",
                headers={
                    "Content-Type": "application/json",
                    "X-0G-Source-Id": "advent-of-0g",
                },
            )
            add_surrogate_to_request(
                req2, "custom.0g-router", allowed_hosts=["router-api.0g.ai"]
            )
            with urllib.request.build_opener(NoRedirect()).open(req2, timeout=600) as resp:
                return resp.status, read_json_response(resp)
        except (http.client.RemoteDisconnected, ConnectionResetError, TimeoutError) as e:
            last_err = e
            print(f"transient connection error attempt {attempt+1}: {e}; retrying")
            time.sleep(5 * (attempt + 1))
    raise last_err


def dry_run():
    result = execute_tool(
        "create_reminder_from_memory",
        {
            "title": "DRY RUN placeholder",
            "detail": "Dry-run record only; not from model memory.",
            "remind_when": "never",
        },
    )
    print(json.dumps({"dry_run": True, "tool_result": result}, ensure_ascii=False))
    # remove the dry-run line so the real reminder file stays clean
    lines = REMINDERS.read_text(encoding="utf-8").splitlines()
    lines = [l for l in lines if "DRY RUN placeholder" not in l]
    REMINDERS.write_text(("\n".join(lines) + "\n") if lines else "", encoding="utf-8")
    print("dry-run line removed; tool execution path OK")


def main():
    if "--dry-run" in sys.argv:
        dry_run()
        return
    messages = [{"role": "user", "content": PROMPT}]
    attempts = []
    tool_calls = None
    for choice in ("auto", "required"):
        status, data = call_model(messages, tool_choice=choice)
        msg = (data.get("choices") or [{}])[0].get("message", {})
        attempts.append(
            {
                "tool_choice": choice,
                "http_status": status,
                "usage": data.get("usage"),
                "finish_reason": (data.get("choices") or [{}])[0].get("finish_reason"),
                "content": msg.get("content"),
                "tool_calls": msg.get("tool_calls"),
            }
        )
        print(json.dumps(attempts[-1], ensure_ascii=False))
        if msg.get("tool_calls"):
            tool_calls = msg["tool_calls"]
            assistant_msg = {
                "role": "assistant",
                "content": msg.get("content") or "",
                "tool_calls": tool_calls,
            }
            break
    if not tool_calls:
        TRANSCRIPT.write_text(
            json.dumps({"prompt": PROMPT, "attempts": attempts, "error": "model did not call the tool"}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        raise SystemExit("model did not call the tool")

    follow = messages + [assistant_msg]
    tool_results = []
    for tc in tool_calls:
        fn = tc.get("function", {})
        try:
            args = json.loads(fn.get("arguments") or "{}")
        except json.JSONDecodeError:
            args = {"raw_arguments": fn.get("arguments")}
        result = execute_tool(fn.get("name", ""), args)
        tool_results.append({"tool_call_id": tc.get("id"), "name": fn.get("name"), "arguments": args, "result": result})
        follow.append(
            {
                "role": "tool",
                "tool_call_id": tc.get("id"),
                "content": json.dumps(result, ensure_ascii=False),
            }
        )
    status2, data2 = call_model(follow, tool_choice="auto")
    final_msg = (data2.get("choices") or [{}])[0].get("message", {})
    transcript = {
        "door": "Advent of 0G Door VI The Reindeer Stables",
        "date_wib": "2026-12-29",
        "model": "0gm-2.0",
        "header": "X-0G-Source-Id: advent-of-0g",
        "prompt": PROMPT,
        "tools_offered": TOOLS,
        "attempts": attempts,
        "tool_results": tool_results,
        "final_http_status": status2,
        "final_usage": data2.get("usage"),
        "final_answer": final_msg.get("content"),
    }
    DATA.mkdir(parents=True, exist_ok=True)
    TRANSCRIPT.write_text(json.dumps(transcript, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"tool_results": tool_results, "final_answer": final_msg.get("content"), "final_usage": data2.get("usage")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
