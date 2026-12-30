from pathlib import Path

chat = Path("/app/aqaar/cogs/chat.py")
source = chat.read_text(encoding="utf-8")

old = """        if not self._is_mentioned(message):
            return
"""
new = """        channel_topic = str(getattr(message.channel, "topic", "") or "")
        in_ai_room = bool(message.guild and "AQAR_AI_ROOM" in channel_topic)
        if not in_ai_room and not self._is_mentioned(message):
            return
"""

if new not in source:
    if old not in source:
        raise RuntimeError("Could not locate the AQAR ChatCog mention check")
    source = source.replace(old, new, 1)

chat.write_text(source, encoding="utf-8")
print("Enabled automatic AI replies in the channel marked AQAR_AI_ROOM.")
