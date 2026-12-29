from __future__ import annotations

from datetime import datetime, timezone

import discord


QUESTIONS = [
    {
        "key": "language",
        "ar": "ما اللغة التي تتحدثها؟",
        "en": "Which language do you speak?",
        "options": [
            ("Arabic", "للتحدث بالعربية", "ar"),
            ("English", "للتحدث بالإنجليزية", "en"),
        ],
    },
    {
        "key": "interests",
        "ar": "ما الأشياء التي تهمك في السيرفر؟",
        "en": "What are you interested in?",
        "options": [
            ("الألعاب", "Gaming and game discussions", "gaming"),
            ("الدردشة والمجتمع", "Chatting and meeting people", "community"),
            ("الأخبار والإعلانات", "News and announcements", "news"),
            ("الفعاليات والمسابقات", "Events and competitions", "events"),
            ("الدعم والمساعدة", "Help and technical support", "support"),
        ],
    },
    {
        "key": "participation",
        "ar": "كيف تفضّل المشاركة؟",
        "en": "How do you prefer to participate?",
        "options": [
            ("المحادثات الكتابية", "Text channels", "text"),
            ("المحادثات الصوتية", "Voice channels", "voice"),
            ("المسابقات والتحديات", "Games and competitions", "competitions"),
            ("مساعدة الأعضاء", "Helping other members", "helping"),
        ],
    },
    {
        "key": "notifications",
        "ar": "ما التنبيهات التي تريد استلامها؟",
        "en": "Which notifications would you like to receive?",
        "options": [
            ("الإعلانات المهمة", "Important announcements", "announcements"),
            ("الفعاليات", "Events and activities", "events"),
            ("السحوبات", "Giveaways", "giveaways"),
            ("بدون إشعارات", "No optional notifications", "none"),
        ],
    },
]


class OnboardingState:
    def __init__(self, bot, guild_id: int, user_id: int) -> None:
        self.bot = bot
        self.guild_id = guild_id
        self.user_id = user_id
        self.answers: dict[str, list[str]] = {}

    def embed(self, step: int) -> discord.Embed:
        question = QUESTIONS[step]
        embed = discord.Embed(
            title=f"Question {step + 1} of {len(QUESTIONS)}",
            description=(
                f"**{question['ar']}**\n"
                f"{question['en']}\n\n"
                "حدد إجابة واحدة أو أكثر من القائمة، ثم اضغط التالي."
            ),
            colour=discord.Colour.blurple(),
        )
        selected = self.answers.get(question["key"], [])
        if selected:
            labels = [
                option[0] for option in question["options"] if option[2] in selected
            ]
            embed.add_field(name="اختياراتك الحالية", value="، ".join(labels), inline=False)
        embed.set_footer(text="Choose all that apply • اختر كل ما ينطبق")
        return embed

    def completion_embed(self) -> discord.Embed:
        embed = discord.Embed(
            title="اكتملت أسئلة الانضمام | You're all set!",
            description="تم حفظ إجاباتك بنجاح. أهلاً بك في المجتمع!",
            colour=discord.Colour.green(),
        )
        for question in QUESTIONS:
            chosen = set(self.answers.get(question["key"], []))
            labels = [option[0] for option in question["options"] if option[2] in chosen]
            embed.add_field(
                name=f"{question['ar']}\n{question['en']}",
                value="، ".join(labels) if labels else "لم يتم الاختيار",
                inline=False,
            )
        return embed

    async def save(self) -> None:
        await self.bot.db.set_setting(
            self.guild_id,
            f"onboarding_member:{self.user_id}",
            {
                "answers": self.answers,
                "completed_at": datetime.now(timezone.utc).isoformat(),
            },
        )


class OnboardingAnswerSelect(discord.ui.Select):
    def __init__(self, state: OnboardingState, step: int) -> None:
        self.state = state
        self.step = step
        question = QUESTIONS[step]
        selected = set(state.answers.get(question["key"], []))
        options = [
            discord.SelectOption(
                label=label,
                value=value,
                description=description[:100],
                default=value in selected,
            )
            for label, description, value in question["options"]
        ]
        super().__init__(
            placeholder="اختر إجابة أو أكثر | Select your answers",
            min_values=1,
            max_values=len(options),
            options=options,
            row=0,
        )

    async def callback(self, interaction: discord.Interaction) -> None:
        if interaction.user.id != self.state.user_id or interaction.guild_id != self.state.guild_id:
            await interaction.response.send_message("هذه الأسئلة مخصصة لشخص آخر.", ephemeral=True)
            return
        selected = list(self.values)
        if self.step == 3 and "none" in selected and len(selected) > 1:
            await interaction.response.send_message(
                "اختر «بدون إشعارات» وحدها، أو اختر أنواع التنبيهات التي تريدها.",
                ephemeral=True,
            )
            return
        self.state.answers[QUESTIONS[self.step]["key"]] = selected
        await interaction.response.edit_message(
            embed=self.state.embed(self.step),
            view=OnboardingWizardView(self.state, self.step),
        )


class OnboardingNavButton(discord.ui.Button):
    def __init__(self, state: OnboardingState, step: int, action: str) -> None:
        self.state = state
        self.step = step
        self.action = action
        if action == "back":
            super().__init__(label="السابق", style=discord.ButtonStyle.secondary, row=1)
        elif action == "cancel":
            super().__init__(label="إلغاء", style=discord.ButtonStyle.danger, row=1)
        elif step == len(QUESTIONS) - 1:
            super().__init__(label="إنهاء", style=discord.ButtonStyle.success, row=1)
        else:
            super().__init__(label="التالي | Next", style=discord.ButtonStyle.primary, row=1)

    async def callback(self, interaction: discord.Interaction) -> None:
        if interaction.user.id != self.state.user_id or interaction.guild_id != self.state.guild_id:
            await interaction.response.send_message("هذه الأسئلة مخصصة لشخص آخر.", ephemeral=True)
            return
        if self.action == "cancel":
            await interaction.response.edit_message(
                content="تم إلغاء الأسئلة. لم يتم حفظ إجابات جديدة.",
                embed=None,
                view=None,
            )
            return
        if self.action == "back":
            previous_step = max(0, self.step - 1)
            await interaction.response.edit_message(
                embed=self.state.embed(previous_step),
                view=OnboardingWizardView(self.state, previous_step),
            )
            return

        question = QUESTIONS[self.step]
        if not self.state.answers.get(question["key"]):
            await interaction.response.send_message("اختر إجابة واحدة على الأقل قبل المتابعة.", ephemeral=True)
            return
        if self.step < len(QUESTIONS) - 1:
            next_step = self.step + 1
            await interaction.response.edit_message(
                embed=self.state.embed(next_step),
                view=OnboardingWizardView(self.state, next_step),
            )
            return

        await self.state.save()
        await interaction.response.edit_message(
            embed=self.state.completion_embed(),
            view=None,
        )


class OnboardingWizardView(discord.ui.View):
    def __init__(self, state: OnboardingState, step: int) -> None:
        super().__init__(timeout=900)
        self.state = state
        self.step = step
        self.add_item(OnboardingAnswerSelect(state, step))
        if step > 0:
            self.add_item(OnboardingNavButton(state, step, "back"))
        self.add_item(OnboardingNavButton(state, step, "cancel"))
        self.add_item(OnboardingNavButton(state, step, "next"))


class OnboardingStartView(discord.ui.View):
    def __init__(self, bot) -> None:
        super().__init__(timeout=None)
        self.bot = bot

    @discord.ui.button(
        label="ابدأ الأسئلة | Start",
        style=discord.ButtonStyle.primary,
        emoji="📝",
        custom_id="aqaar:onboarding:start",
    )
    async def start(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        if interaction.guild is None:
            await interaction.response.send_message("هذا الزر يعمل داخل السيرفر فقط.", ephemeral=True)
            return
        state = OnboardingState(self.bot, interaction.guild.id, interaction.user.id)
        await interaction.response.send_message(
            embed=state.embed(0),
            view=OnboardingWizardView(state, 0),
            ephemeral=True,
        )
