"""Helper: play scripted user turns against the chatbot and collect the turns."""

from deepeval.test_case import ConversationalTestCase, Turn

from config import load_json


def run_conversation(name: str) -> ConversationalTestCase:
    from apps.chatbot.chatbot import chat

    conversation = next(c for c in load_json("chatbot_conversations_v2.json")["conversations"]
                        if c["name"] == name)
    turns, history = [], []
    for user_msg in conversation["user_turns"]:
        reply, history, _ = chat(user_msg, history)
        turns.append(Turn(role="user", content=user_msg))
        turns.append(Turn(role="assistant", content=reply))
    return ConversationalTestCase(turns=turns)
