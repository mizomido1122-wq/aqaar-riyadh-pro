from pathlib import Path

bot_file = Path("/app/aqaar/bot.py")
source = bot_file.read_text(encoding="utf-8")

marker = "AQAR_AI_GAME_GLOBAL_COMMANDS_V1"
if marker in source:
    print("AI/game command publication patch already applied.")
    raise SystemExit(0)

ready_anchor = '''    async def on_ready(self) -> None:
        self.logger.info("Connected as %s | guilds=%s", self.user, len(self.guilds))
'''
if ready_anchor not in source:
    raise RuntimeError("Could not find the patched bot on_ready handler")

publication = '''        # AQAR_AI_GAME_GLOBAL_COMMANDS_V1
        if not getattr(self, "_aqar_ai_game_commands_registered", False):
            try:
                application_id = getattr(self, "application_id", None)
                if not application_id and self.user is not None:
                    application_id = self.user.id
                if not application_id:
                    raise RuntimeError("Discord application ID is unavailable")

                desired_commands = [
                    {
                        "type": 1,
                        "name": "ai-room",
                        "description": "إنشاء أو تحديد غرفة الأسئلة بالذكاء الاصطناعي",
                        "default_member_permissions": "16",
                        "options": [
                            {
                                "type": 7,
                                "name": "channel",
                                "description": "قناة نصية موجودة (اختياري)",
                                "required": False,
                                "channel_types": [0, 5],
                            }
                        ],
                        "contexts": [0],
                        "integration_types": [0],
                    },
                    {
                        "type": 1,
                        "name": "ai-room-stop",
                        "description": "إيقاف الرد التلقائي في غرفة الذكاء الاصطناعي",
                        "default_member_permissions": "16",
                        "options": [
                            {
                                "type": 7,
                                "name": "channel",
                                "description": "القناة المطلوب إيقافها (اختياري)",
                                "required": False,
                                "channel_types": [0, 5],
                            }
                        ],
                        "contexts": [0],
                        "integration_types": [0],
                    },
                    {
                        "type": 1,
                        "name": "game",
                        "description": "ابدأ لعبة تفاعلية لأعضاء السيرفر",
                        "options": [
                            {
                                "type": 3,
                                "name": "mode",
                                "description": "اختر نوع اللعبة",
                                "required": True,
                                "choices": [
                                    {"name": "معلومات عامة", "value": "quiz"},
                                    {"name": "فوازير وألغاز", "value": "riddle"},
                                    {"name": "خمن الرقم", "value": "guess"},
                                    {"name": "حجر ورقة مقص", "value": "rps"},
                                ],
                            }
                        ],
                        "contexts": [0],
                        "integration_types": [0],
                    },
                    {
                        "type": 1,
                        "name": "game-score",
                        "description": "عرض مجموع نقاط الألعاب",
                        "options": [
                            {
                                "type": 6,
                                "name": "user",
                                "description": "عضو آخر (اختياري)",
                                "required": False,
                            }
                        ],
                        "contexts": [0],
                        "integration_types": [0],
                    },
                ]

                get_route = Route(
                    "GET",
                    "/applications/{application_id}/commands",
                    application_id=application_id,
                )
                remote_commands = await self.http.request(get_route)
                if not isinstance(remote_commands, list):
                    raise RuntimeError("Discord returned an invalid global command list")

                existing_names = {
                    str(item.get("name"))
                    for item in remote_commands
                    if isinstance(item, dict) and item.get("name")
                }
                post_route = Route(
                    "POST",
                    "/applications/{application_id}/commands",
                    application_id=application_id,
                )
                published_names = []
                for command in desired_commands:
                    if command["name"] in existing_names:
                        continue
                    await self.http.request(post_route, json=command)
                    existing_names.add(command["name"])
                    published_names.append(command["name"])

                self._aqar_ai_game_commands_registered = True
                self.logger.info(
                    "AQAR AI/game global slash commands ready: %s newly published; all existing commands preserved",
                    len(published_names),
                )
                if published_names:
                    self.logger.info(
                        "Published AQAR global slash commands: %s",
                        ", ".join("/" + name for name in published_names),
                    )
            except Exception:
                self.logger.exception(
                    "Could not publish AQAR AI/game global slash commands; will retry after reconnect"
                )

'''
source = source.replace(ready_anchor, ready_anchor + publication, 1)
bot_file.write_text(source, encoding="utf-8")
print("Added safe global publication for the four AQAR AI/game commands.")
