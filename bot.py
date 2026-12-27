import os
import json
from datetime import datetime
import discord
from discord import app_commands
from discord.ext import commands

CONFIG_FILE = "config.json"
WARNINGS_FILE = "warnings.json"

DEFAULT_CONFIG = {
    "permissions": {
        "staff_actions_roles": [],
        "infract_roles": [],
        "promote_roles": [],
        "staff_panel_roles": [],
        "warnings_roles": [],
        "warn_roles": [],
        "kick_roles": [],
        "softban_roles": [],
        "ban_roles": [],
        "unban_roles": []
    },
    "infractions": {
        "channel_id": None,
        "log_channel_id": None,
        "embed_title": "Staff Infraction",
        "embed_description": "**User:** {user}\n**Type:** {type}\n**Reason:** {reason}\n**Issued By:** {moderator}",
        "embed_color": "ED4245"
    },
    "promotions": {
        "channel_id": None,
        "log_channel_id": None,
        "embed_title": "Staff Promotion",
        "embed_description": "Congratulations to {user} on being promoted!\n**New Rank:** {rank}\n**Reason:** {reason}\n**Promoted By:** {moderator}",
        "embed_color": "57F287"
    },
    "staff_panel": {
        "log_channel_id": None,
        "embed_title": "🛡️ Staff Moderation Panel",
        "embed_description": "Welcome, {user}. Select a moderation action below.\n\n• **Warn:** Log an official warning & DM the member\n• **Kick:** Remove the member from the server\n• **Softban:** Ban & immediately unban to clear 7 days of messages\n• **Ban / Unban:** Permanently ban a member or unban by User ID",
        "embed_color": "2B2D31"
    }
}

CMD_PERM_LABELS = {
    "staff_actions_roles": "/staff-actions (Open Menu)",
    "promote_roles": "Staff Actions: Promote",
    "infract_roles": "Staff Actions: Infract",
    "staff_panel_roles": "/staff-panel",
    "warnings_roles": "/warnings"
}

PANEL_PERM_LABELS = {
    "warn_roles": "Warn",
    "kick_roles": "Kick",
    "softban_roles": "Softban",
    "ban_roles": "Ban",
    "unban_roles": "Unban"
}

INFRACTION_LIST = [
    "Warning 1", "Warning 2", "Warning 3",
    "Strike 1", "Strike 2", "Strike 3",
    "Under Investigation", "Suspension", "Termination"
]

def load_config():
    if not os.path.exists(CONFIG_FILE):
        save_config(DEFAULT_CONFIG)
        return json.loads(json.dumps(DEFAULT_CONFIG))
    with open(CONFIG_FILE, "r") as f:
        data = json.load(f)
    for k, v in DEFAULT_CONFIG.items():
        if k not in data:
            data[k] = v
        elif isinstance(v, dict):
            for sub_k, sub_v in v.items():
                if sub_k not in data[k]:
                    data[k][sub_k] = sub_v
    return data

def save_config(data):
    with open(CONFIG_FILE, "w") as f:
        json.dump(data, f, indent=4)

def load_warnings():
    if not os.path.exists(WARNINGS_FILE):
        return {}
    with open(WARNINGS_FILE, "r") as f:
        return json.load(f)

def save_warnings(data):
    with open(WARNINGS_FILE, "w") as f:
        json.dump(data, f, indent=4)

def add_warning_record(guild_id: int, user_id: int, mod_id: int, w_type: str, reason: str):
    data = load_warnings()
    g_key, u_key = str(guild_id), str(user_id)
    data.setdefault(g_key, {}).setdefault(u_key, []).append({
        "type": w_type,
        "reason": reason,
        "moderator_id": mod_id,
        "date": datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
    })
    save_warnings(data)
def build_main_setup_embed():
    return discord.Embed(
        title="Plaza Setup",
        description=(
            "🕓 Select **an option** to setup your server.\n\n"
            "❤️ Community Server\n"
            "> If you ever have any issues with the bot or require assistance come and talk to someone in our Community Server. https://discord.gg"
        ),
        color=discord.Color.blurple()
    )

def build_permissions_embed(config: dict, selected_key: str):
    embed = discord.Embed(
        title="Manage Command Permissions",
        description=f"Editing: **`{CMD_PERM_LABELS[selected_key]}`**\nPick an option from the first dropdown, then select which roles can use it.",
        color=discord.Color.blurple()
    )
    for key, label in CMD_PERM_LABELS.items():
        roles = [f"<@&{r}>" for r in config["permissions"].get(key, [])]
        embed.add_field(name=f"`{label}`", value=", ".join(roles) if roles else "*Admin only*", inline=False)
    return embed

def build_module_embed(module_key: str, title_label: str, config: dict):
    data = config[module_key]
    ch = f"<#{data['channel_id']}>" if data["channel_id"] else "*Not set*"
    log_ch = f"<#{data['log_channel_id']}>" if data["log_channel_id"] else "*Not set*"
    vars_hint = "`{user}`, `{rank}`, `{reason}`, `{moderator}`, `{proof}`" if module_key == "promotions" else "`{user}`, `{type}`, `{reason}`, `{moderator}`, `{proof}`"
    return discord.Embed(
        title=f"{title_label} Settings",
        description=(
            f"**Announcement Channel:** {ch}\n"
            f"**Logs Channel:** {log_ch}\n\n"
            f"**Embed Title:** `{data['embed_title']}`\n"
            f"**Embed Color:** `#{data['embed_color']}`\n"
            f"**Embed Description:**\n```{data['embed_description']}```\n"
            f"*Vars: {vars_hint}*"
        ),
        color=int(data["embed_color"], 16)
    )

def build_staff_panel_setup_embed(config: dict, selected_action: str = "warn_roles"):
    sp = config["staff_panel"]
    log_ch = sp["log_channel_id"]
    ch_text = f"<#{log_ch}>" if log_ch else "*Not set*"
    embed = discord.Embed(
        title="Staff Panel Settings",
        description=(
            f"**Moderation Logs Channel:** {ch_text}\n"
            f"**Editing Action:** **{PANEL_PERM_LABELS[selected_action]}**\n"
            "Pick an action in the dropdown below and select which roles can use it."
        ),
        color=int(sp["embed_color"], 16)
    )
    for key, label in PANEL_PERM_LABELS.items():
        roles = [f"<@&{r}>" for r in config["permissions"].get(key, [])]
        embed.add_field(name=label, value=", ".join(roles) if roles else "*Admin only*", inline=True)
    return embed

def build_staff_panel_embed(user: discord.Member):
    sp = load_config()["staff_panel"]
    desc = sp["embed_description"].replace("{user}", user.mention)
    return discord.Embed(title=sp["embed_title"], description=desc, color=int(sp["embed_color"], 16))

def build_staff_actions_embed(user: discord.Member):
    return discord.Embed(
        title="📋 Staff Actions",
        description=(
            f"Welcome, {user.mention}. Choose an action below:\n\n"
            "• **Promote:** Issue a staff promotion & update roles\n"
            "• **Infract:** Issue a warning, strike, investigation, suspension, or termination"
        ),
        color=discord.Color.blurple()
    )

def build_warnings_embed(guild_id: int, member: discord.Member):
    records = load_warnings().get(str(guild_id), {}).get(str(member.id), [])
    embed = discord.Embed(title=f"📋 History for {member.display_name}", color=discord.Color.orange())
    if not records:
        embed.description = "No active warnings or infractions recorded."
        return embed
    lines = []
    for idx, r in enumerate(records[-15:], start=max(1, len(records) - 14)):
        lines.append(f"**{idx}. [{r['type']}]** {r['reason']}\n> By <@{r['moderator_id']}> • `{r['date']}`")
    embed.description = "\n\n".join(lines)
    embed.set_footer(text=f"Total entries: {len(records)}")
    return embed
async def publish_staff_action(interaction: discord.Interaction, module_key: str, target: discord.Member, rank: str, reason: str, inf_type: str, proof_url: str, add_role: discord.Role, remove_role: discord.Role):
    config = load_config()[module_key]
    if not config["channel_id"]:
        await interaction.response.send_message("No channel configured yet. Run `/setup` first.", ephemeral=True)
        return
    role_notes = []
    try:
        if add_role:
            await target.add_roles(add_role, reason=f"{inf_type} by {interaction.user}")
            role_notes.append(f"+{add_role.name}")
        if remove_role:
            await target.remove_roles(remove_role, reason=f"{inf_type} by {interaction.user}")
            role_notes.append(f"-{remove_role.name}")
    except discord.Forbidden:
        role_notes.append("⚠️ Role update failed (check bot role hierarchy)")
    if module_key == "infractions":
        add_warning_record(interaction.guild.id, target.id, interaction.user.id, inf_type, reason)
    clean_proof = proof_url.strip() if proof_url else ""
    desc = (
        config["embed_description"]
        .replace("{user}", target.mention).replace("{rank}", rank).replace("{type}", inf_type)
        .replace("{reason}", reason).replace("{moderator}", interaction.user.mention)
        .replace("{proof}", clean_proof if clean_proof else "None provided")
    )
    embed = discord.Embed(title=config["embed_title"], description=desc, color=int(config["embed_color"], 16))
    if clean_proof.startswith("http"):
        if any(clean_proof.lower().split("?")[0].endswith(ext) for ext in (".png", ".jpg", ".jpeg", ".gif", ".webp")):
            embed.set_image(url=clean_proof)
        else:
            embed.add_field(name="Proof Link", value=clean_proof, inline=False)
    for ch_key in ("channel_id", "log_channel_id"):
        if config[ch_key]:
            ch = interaction.guild.get_channel(config[ch_key])
            if ch:
                await ch.send(embed=embed)
    note = f" ({', '.join(role_notes)})" if role_notes else ""
    await interaction.response.send_message(f"✅ Logged for {target.mention}{note}.", ephemeral=True)

class PromoteSubmitModal(discord.ui.Modal):
    def __init__(self, target: discord.Member, add_role: discord.Role, remove_role: discord.Role):
        super().__init__(title=f"Promote {target.display_name}")
        self.target, self.add_role, self.remove_role = target, add_role, remove_role
        self.rank_input = discord.ui.TextInput(label="New Rank", max_length=100)
        self.reason_input = discord.ui.TextInput(label="Reason", style=discord.TextStyle.paragraph, max_length=1000)
        self.proof_input = discord.ui.TextInput(label="Proof Image/Link URL (Optional)", required=False, max_length=500)
        self.add_item(self.rank_input)
        self.add_item(self.reason_input)
        self.add_item(self.proof_input)

    async def on_submit(self, interaction: discord.Interaction):
        await publish_staff_action(
            interaction, "promotions", self.target, self.rank_input.value,
            self.reason_input.value, "Promotion", self.proof_input.value, self.add_role, self.remove_role
        )

class InfractSubmitModal(discord.ui.Modal):
    def __init__(self, target: discord.Member, inf_type: str, add_role: discord.Role, remove_role: discord.Role):
        super().__init__(title=f"Infract {target.display_name} ({inf_type})")
        self.target, self.inf_type, self.add_role, self.remove_role = target, inf_type, add_role, remove_role
        self.reason_input = discord.ui.TextInput(label="Reason", style=discord.TextStyle.paragraph, max_length=1000)
        self.proof_input = discord.ui.TextInput(label="Proof Image/Link URL (Optional)", required=False, max_length=500)
        self.add_item(self.reason_input)
        self.add_item(self.proof_input)

    async def on_submit(self, interaction: discord.Interaction):
        await publish_staff_action(
            interaction, "infractions", self.target, "",
            self.reason_input.value, self.inf_type, self.proof_input.value, self.add_role, self.remove_role
        )

class EmbedCustomizeModal(discord.ui.Modal):
    def __init__(self, module_key: str, title_label: str):
        super().__init__(title=f"Customize {title_label} Embed")
        self.module_key, self.title_label = module_key, title_label
        config = load_config()[module_key]
        self.embed_title = discord.ui.TextInput(label="Embed Title", default=config["embed_title"], max_length=256)
        self.embed_desc = discord.ui.TextInput(label="Embed Description", style=discord.TextStyle.paragraph, default=config["embed_description"], max_length=2000)
        self.embed_color = discord.ui.TextInput(label="Hex Color (6 chars)", default=config["embed_color"], min_length=6, max_length=6)
        self.add_item(self.embed_title)
        self.add_item(self.embed_desc)
        self.add_item(self.embed_color)

    async def on_submit(self, interaction: discord.Interaction):
        config = load_config()
        clean_hex = self.embed_color.value.strip().lstrip("#")
        try:
            int(clean_hex, 16)
        except ValueError:
            clean_hex = "5865F2"
        config[self.module_key]["embed_title"] = self.embed_title.value
        config[self.module_key]["embed_description"] = self.embed_desc.value
        config[self.module_key]["embed_color"] = clean_hex.upper()
        save_config(config)
        if self.module_key == "staff_panel":
            await interaction.response.edit_message(embed=build_staff_panel_setup_embed(config), view=StaffPanelSetupView())
        else:
            await interaction.response.edit_message(embed=build_module_embed(self.module_key, self.title_label, config), view=ModuleConfigView(self.module_key, self.title_label))
async def send_mod_log(guild: discord.Guild, title: str, target_str: str, moderator: discord.Member, reason: str, color: discord.Color):
    log_id = load_config()["staff_panel"].get("log_channel_id")
    if not log_id:
        return
    ch = guild.get_channel(log_id)
    if ch:
        embed = discord.Embed(title=title, color=color)
        embed.add_field(name="Target", value=target_str, inline=True)
        embed.add_field(name="Moderator", value=moderator.mention, inline=True)
        embed.add_field(name="Reason", value=reason, inline=False)
        await ch.send(embed=embed)

class ModActionModal(discord.ui.Modal):
    def __init__(self, action: str, target: discord.Member):
        super().__init__(title=f"{action.capitalize()} {target.display_name}")
        self.action, self.target = action, target
        self.reason_input = discord.ui.TextInput(label="Reason", style=discord.TextStyle.paragraph, max_length=500)
        self.add_item(self.reason_input)

    async def on_submit(self, interaction: discord.Interaction):
        reason, guild, target = self.reason_input.value, interaction.guild, self.target
        try:
            if self.action == "warn":
                add_warning_record(guild.id, target.id, interaction.user.id, "Panel Warning", reason)
                try:
                    await target.send(f"⚠️ You were warned in **{guild.name}** for: {reason}")
                except discord.Forbidden:
                    pass
                await send_mod_log(guild, "⚠️ Member Warned", f"{target.mention} (`{target.id}`)", interaction.user, reason, discord.Color.gold())
            elif self.action == "kick":
                await target.kick(reason=reason)
                await send_mod_log(guild, "👢 Member Kicked", f"{target} (`{target.id}`)", interaction.user, reason, discord.Color.orange())
            elif self.action == "softban":
                await target.ban(reason=f"Softban: {reason}", delete_message_days=7)
                await guild.unban(target, reason="Softban release")
                await send_mod_log(guild, "🧹 Member Softbanned", f"{target} (`{target.id}`)", interaction.user, reason, discord.Color.purple())
            elif self.action == "ban":
                await target.ban(reason=reason, delete_message_days=1)
                await send_mod_log(guild, "🔨 Member Banned", f"{target} (`{target.id}`)", interaction.user, reason, discord.Color.red())
            await interaction.response.send_message(f"✅ **{self.action.capitalize()}** executed on **{target}**.", ephemeral=True)
        except discord.Forbidden:
            await interaction.response.send_message("❌ Missing Discord permissions or target has a higher role.", ephemeral=True)

class UnbanModal(discord.ui.Modal):
    def __init__(self):
        super().__init__(title="Unban User by ID")
        self.user_id_input = discord.ui.TextInput(label="User ID (numbers only)", max_length=25)
        self.reason_input = discord.ui.TextInput(label="Reason", style=discord.TextStyle.paragraph, max_length=500)
        self.add_item(self.user_id_input)
        self.add_item(self.reason_input)

    async def on_submit(self, interaction: discord.Interaction):
        try:
            uid = int(self.user_id_input.value.strip())
            await interaction.guild.unban(discord.Object(id=uid), reason=self.reason_input.value)
            await send_mod_log(interaction.guild, "🔓 User Unbanned", f"<@{uid}> (`{uid}`)", interaction.user, self.reason_input.value, discord.Color.green())
            await interaction.response.send_message(f"✅ Unbanned user ID `{uid}`.", ephemeral=True)
        except ValueError:
            await interaction.response.send_message("❌ Invalid User ID.", ephemeral=True)
        except discord.NotFound:
            await interaction.response.send_message("❌ That user is not currently banned.", ephemeral=True)
        except discord.Forbidden:
            await interaction.response.send_message("❌ Missing Ban Members permission.", ephemeral=True)

class MainConfigSelect(discord.ui.Select):
    def __init__(self):
        options = [
            discord.SelectOption(label="Manage Permissions", value="permissions", description="Manage what commands roles can use", emoji="🛡️"),
            discord.SelectOption(label="Infractions", value="infractions", description="Set infraction channels and customize the embed", emoji="⚠️"),
            discord.SelectOption(label="Promotions", value="promotions", description="Set promotion channels and customize the embed", emoji="🎉"),
            discord.SelectOption(label="Staff Panel", value="staff_panel", description="Logs, permissions & embed for /staff-panel", emoji="🔨")
        ]
        super().__init__(placeholder="Config Menu", min_values=1, max_values=1, options=options)

    async def callback(self, interaction: discord.Interaction):
        config = load_config()
        choice = self.values[0]
        if choice == "permissions":
            await interaction.response.edit_message(embed=build_permissions_embed(config, "staff_actions_roles"), view=PermissionsView("staff_actions_roles"))
        elif choice == "infractions":
            await interaction.response.edit_message(embed=build_module_embed("infractions", "Infractions", config), view=ModuleConfigView("infractions", "Infractions"))
        elif choice == "promotions":
            await interaction.response.edit_message(embed=build_module_embed("promotions", "Promotions", config), view=ModuleConfigView("promotions", "Promotions"))
        elif choice == "staff_panel":
            await interaction.response.edit_message(embed=build_staff_panel_setup_embed(config, "warn_roles"), view=StaffPanelSetupView("warn_roles"))

class MainSetupView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=300)
        self.add_item(MainConfigSelect())

class BackToConfigSelect(discord.ui.Select):
    def __init__(self):
        options = [discord.SelectOption(label="Back to Plaza Setup", value="main", description="Return to the main Config Menu", emoji="↩️")]
        super().__init__(placeholder="Config menu", min_values=1, max_values=1, options=options)

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.edit_message(embed=build_main_setup_embed(), view=MainSetupView())
class PermOptionSelect(discord.ui.Select):
    def __init__(self, current_key: str):
        options = [discord.SelectOption(label=label, value=key, default=(key == current_key)) for key, label in CMD_PERM_LABELS.items()]
        super().__init__(placeholder="Select command to edit", min_values=1, max_values=1, options=options)

    async def callback(self, interaction: discord.Interaction):
        key = self.values[0]
        await interaction.response.edit_message(embed=build_permissions_embed(load_config(), key), view=PermissionsView(key))

class PermRoleSelect(discord.ui.RoleSelect):
    def __init__(self, perm_key: str):
        super().__init__(placeholder=f"Select roles for {CMD_PERM_LABELS[perm_key]}", min_values=0, max_values=10)
        self.perm_key = perm_key

    async def callback(self, interaction: discord.Interaction):
        config = load_config()
        config["permissions"][self.perm_key] = [r.id for r in self.values]
        save_config(config)
        await interaction.response.edit_message(embed=build_permissions_embed(config, self.perm_key), view=PermissionsView(self.perm_key))

class PermissionsView(discord.ui.View):
    def __init__(self, perm_key: str):
        super().__init__(timeout=300)
        self.add_item(PermOptionSelect(perm_key))
        self.add_item(PermRoleSelect(perm_key))
        self.add_item(BackToConfigSelect())

class ModuleChannelSelect(discord.ui.ChannelSelect):
    def __init__(self, module_key: str, title_label: str, field_key: str, placeholder: str):
        super().__init__(placeholder=placeholder, channel_types=[discord.ChannelType.text], min_values=1, max_values=1)
        self.module_key, self.title_label, self.field_key = module_key, title_label, field_key

    async def callback(self, interaction: discord.Interaction):
        config = load_config()
        config[self.module_key][self.field_key] = self.values[0].id
        save_config(config)
        await interaction.response.edit_message(embed=build_module_embed(self.module_key, self.title_label, config), view=ModuleConfigView(self.module_key, self.title_label))

class CustomizeEmbedButton(discord.ui.Button):
    def __init__(self, module_key: str, title_label: str):
        super().__init__(label="Customize Embed", style=discord.ButtonStyle.primary, emoji="🎨")
        self.module_key, self.title_label = module_key, title_label

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.send_modal(EmbedCustomizeModal(self.module_key, self.title_label))

class ModuleConfigView(discord.ui.View):
    def __init__(self, module_key: str, title_label: str):
        super().__init__(timeout=300)
        self.add_item(ModuleChannelSelect(module_key, title_label, "channel_id", f"Select where {title_label.lower()} go"))
        self.add_item(ModuleChannelSelect(module_key, title_label, "log_channel_id", f"Select where {title_label.lower()} logs go"))
        self.add_item(CustomizeEmbedButton(module_key, title_label))
        self.add_item(BackToConfigSelect())

class StaffPanelLogSelect(discord.ui.ChannelSelect):
    def __init__(self, action_key: str):
        super().__init__(placeholder="Select moderation logs channel", channel_types=[discord.ChannelType.text], min_values=1, max_values=1)
        self.action_key = action_key

    async def callback(self, interaction: discord.Interaction):
        config = load_config()
        config["staff_panel"]["log_channel_id"] = self.values[0].id
        save_config(config)
        await interaction.response.edit_message(embed=build_staff_panel_setup_embed(config, self.action_key), view=StaffPanelSetupView(self.action_key))

class PanelActionPermSelect(discord.ui.Select):
    def __init__(self, current_key: str):
        options = [discord.SelectOption(label=f"Permissions: {label}", value=key, description=f"Choose roles allowed to {label.lower()}", default=(key == current_key)) for key, label in PANEL_PERM_LABELS.items()]
        super().__init__(placeholder="Select Staff Panel action to edit", min_values=1, max_values=1, options=options)

    async def callback(self, interaction: discord.Interaction):
        key = self.values[0]
        await interaction.response.edit_message(embed=build_staff_panel_setup_embed(load_config(), key), view=StaffPanelSetupView(key))

class PanelActionRoleSelect(discord.ui.RoleSelect):
    def __init__(self, action_key: str):
        super().__init__(placeholder=f"Select roles allowed to use {PANEL_PERM_LABELS[action_key]}", min_values=0, max_values=10)
        self.action_key = action_key

    async def callback(self, interaction: discord.Interaction):
        config = load_config()
        config["permissions"][self.action_key] = [r.id for r in self.values]
        save_config(config)
        await interaction.response.edit_message(embed=build_staff_panel_setup_embed(config, self.action_key), view=StaffPanelSetupView(self.action_key))

class StaffPanelSetupView(discord.ui.View):
    def __init__(self, action_key: str = "warn_roles"):
        super().__init__(timeout=300)
        self.add_item(StaffPanelLogSelect(action_key))
        self.add_item(PanelActionPermSelect(action_key))
        self.add_item(PanelActionRoleSelect(action_key))
        self.add_item(CustomizeEmbedButton("staff_panel", "Staff Panel"))
        self.add_item(BackToConfigSelect())
class ActionBuilderView(discord.ui.View):
    def __init__(self, mode: str):
        super().__init__(timeout=180)
        self.mode = mode
        self.target: discord.Member = None
        self.inf_type: str = "Warning 1"
        self.add_role: discord.Role = None
        self.remove_role: discord.Role = None

        user_sel = discord.ui.UserSelect(placeholder="1. Select member (Required)", min_values=1, max_values=1)
        user_sel.callback = self.on_user
        self.add_item(user_sel)

        if mode == "infract":
            type_sel = discord.ui.Select(
                placeholder="2. Select infraction type (Default: Warning 1)",
                options=[discord.SelectOption(label=t, value=t, default=(t == "Warning 1")) for t in INFRACTION_LIST]
            )
            type_sel.callback = self.on_type
            self.add_item(type_sel)

        add_sel = discord.ui.RoleSelect(placeholder="Optional: Select role to ADD", min_values=0, max_values=1)
        add_sel.callback = self.on_add_role
        self.add_item(add_sel)

        rem_sel = discord.ui.RoleSelect(placeholder="Optional: Select role to REMOVE", min_values=0, max_values=1)
        rem_sel.callback = self.on_rem_role
        self.add_item(rem_sel)

        cont_btn = discord.ui.Button(label="Continue to Details", style=discord.ButtonStyle.success, emoji="📝")
        cont_btn.callback = self.on_continue
        self.add_item(cont_btn)

    async def on_user(self, interaction: discord.Interaction):
        if not isinstance(interaction.data, dict):
            return
        uid = int(interaction.data["values"][0])
        self.target = interaction.guild.get_member(uid)
        await interaction.response.defer()

    async def on_type(self, interaction: discord.Interaction):
        self.inf_type = interaction.data["values"][0]
        await interaction.response.defer()

    async def on_add_role(self, interaction: discord.Interaction):
        vals = interaction.data.get("values", [])
        self.add_role = interaction.guild.get_role(int(vals[0])) if vals else None
        await interaction.response.defer()

    async def on_rem_role(self, interaction: discord.Interaction):
        vals = interaction.data.get("values", [])
        self.remove_role = interaction.guild.get_role(int(vals[0])) if vals else None
        await interaction.response.defer()

    async def on_continue(self, interaction: discord.Interaction):
        if not self.target:
            await interaction.response.send_message("❌ Please select a server member first.", ephemeral=True)
            return
        if self.mode == "promote":
            await interaction.response.send_modal(PromoteSubmitModal(self.target, self.add_role, self.remove_role))
        else:
            await interaction.response.send_modal(InfractSubmitModal(self.target, self.inf_type, self.add_role, self.remove_role))

class StaffActionsView(discord.ui.View):
    def __init__(self, owner_id: int):
        super().__init__(timeout=300)
        self.owner_id = owner_id

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message("❌ Only the user who ran `/staff-actions` can use this menu.", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="Promote", style=discord.ButtonStyle.success, emoji="🎉")
    async def promote_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not has_perm(interaction, "promote_roles"):
            await interaction.response.send_message("❌ Your rank cannot issue promotions.", ephemeral=True)
            return
        await interaction.response.send_message("**Promote Member** — select options below then click **Continue to Details**:", view=ActionBuilderView("promote"), ephemeral=True)

    @discord.ui.button(label="Infract", style=discord.ButtonStyle.danger, emoji="⚠️")
    async def infract_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not has_perm(interaction, "infract_roles"):
            await interaction.response.send_message("❌ Your rank cannot issue infractions.", ephemeral=True)
            return
        await interaction.response.send_message("**Infract Member** — select options below then click **Continue to Details**:", view=ActionBuilderView("infract"), ephemeral=True)

class TargetMemberSelect(discord.ui.UserSelect):
    def __init__(self, action: str):
        super().__init__(placeholder=f"Select member to {action}", min_values=1, max_values=1)
        self.action = action

    async def callback(self, interaction: discord.Interaction):
        member = self.values[0]
        if not isinstance(member, discord.Member):
            await interaction.response.send_message("❌ Please select a member in this server.", ephemeral=True)
            return
        if (member.id == interaction.user.id or member.top_role >= interaction.user.top_role) and not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("❌ Cannot moderate yourself or an equal/higher role.", ephemeral=True)
            return
        await interaction.response.send_modal(ModActionModal(self.action, member))

class MemberSelectView(discord.ui.View):
    def __init__(self, action: str):
        super().__init__(timeout=120)
        self.add_item(TargetMemberSelect(action))

def has_perm(interaction: discord.Interaction, perm_key: str) -> bool:
    if interaction.user.guild_permissions.administrator:
        return True
    allowed = load_config()["permissions"].get(perm_key, [])
    return any(r.id in allowed for r in interaction.user.roles)

class StaffPanelView(discord.ui.View):
    def __init__(self, owner_id: int):
        super().__init__(timeout=300)
        self.owner_id = owner_id

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.owner_id or not has_perm(interaction, "staff_panel_roles"):
            await interaction.response.send_message("❌ You cannot use this panel.", ephemeral=True)
            return False
        return True

    async def start_action(self, interaction: discord.Interaction, action: str, perm_key: str):
        if not has_perm(interaction, perm_key):
            await interaction.response.send_message(f"❌ Your rank cannot use **{action.capitalize()}**.", ephemeral=True)
            return
        await interaction.response.send_message(f"Select member to **{action}**:", view=MemberSelectView(action), ephemeral=True)

    @discord.ui.button(label="Warn", style=discord.ButtonStyle.secondary, emoji="⚠️")
    async def warn_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.start_action(interaction, "warn", "warn_roles")

    @discord.ui.button(label="Kick", style=discord.ButtonStyle.primary, emoji="👢")
    async def kick_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.start_action(interaction, "kick", "kick_roles")

    @discord.ui.button(label="Softban", style=discord.ButtonStyle.primary, emoji="🧹")
    async def softban_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.start_action(interaction, "softban", "softban_roles")

    @discord.ui.button(label="Ban", style=discord.ButtonStyle.danger, emoji="🔨")
    async def ban_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.start_action(interaction, "ban", "ban_roles")

    @discord.ui.button(label="Unban", style=discord.ButtonStyle.success, emoji="🔓")
    async def unban_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not has_perm(interaction, "unban_roles"):
            await interaction.response.send_message("❌ Your rank cannot use **Unban**.", ephemeral=True)
            return
        await interaction.response.send_modal(UnbanModal())

class WarningsView(discord.ui.View):
    def __init__(self, target: discord.Member):
        super().__init__(timeout=120)
        self.target = target

    @discord.ui.button(label="Clear History", style=discord.ButtonStyle.danger, emoji="🗑️")
    async def clear_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("❌ Only Administrators can clear warning history.", ephemeral=True)
            return
        data = load_warnings()
        data.get(str(interaction.guild.id), {}).pop(str(self.target.id), None)
        save_warnings(data)
        await interaction.response.edit_message(embed=build_warnings_embed(interaction.guild.id, self.target), view=None)

intents = discord.Intents.default()
intents.members = True
bot = commands.Bot(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    for guild in bot.guilds:
        bot.tree.copy_global_to(guild=guild)
        await bot.tree.sync(guild=guild)
    bot.tree.clear_commands(guild=None)
    await bot.tree.sync()
    print(f"Synced single copy of commands to {len(bot.guilds)} server(s) as {bot.user}")

@bot.tree.command(name="setup", description="Open the Plaza Setup menu")
@app_commands.default_permissions(administrator=True)
async def setup(interaction: discord.Interaction):
    await interaction.response.send_message(embed=build_main_setup_embed(), view=MainSetupView(), ephemeral=True)

@bot.tree.command(name="staff-panel", description="Open the interactive Staff Moderation Panel")
async def staff_panel(interaction: discord.Interaction):
    if not has_perm(interaction, "staff_panel_roles"):
        await interaction.response.send_message("❌ You do not have permission to use `/staff-panel`.", ephemeral=True)
        return
await interaction.response.send_message(embed=build_staff_panel_embed(interaction.user), view=StaffPanelView(interaction.user.id), ephemeral=True)
@bot.tree.command(name="staff-actions", description="Open the Staff Actions menu (Promote / Infract)")
async def staff_actions(interaction: discord.Interaction):
if not has_perm(interaction, "staff_actions_roles"):
await interaction.response.send_message("❌ You do not have permission to use /staff-actions.", ephemeral=True)
return
await interaction.response.send_message(embed=build_staff_actions_embed(interaction.user), view=StaffActionsView(interaction.user.id), ephemeral=True)
@bot.tree.command(name="warnings", description="View a member's warning and infraction history")
async def warnings(interaction: discord.Interaction, user: discord.Member):
if not has_perm(interaction, "warnings_roles"):
await interaction.response.send_message("❌ You do not have permission to use /warnings.", ephemeral=True)
return
await interaction.response.send_message(embed=build_warnings_embed(interaction.guild.id, user), view=WarningsView(user), ephemeral=True)
bot.run(os.environ["DISCORD_TOKEN"])
