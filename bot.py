import os
import json
import discord
from discord import app_commands
from discord.ext import commands

CONFIG_FILE = "config.json"

DEFAULT_CONFIG = {
    "permissions": {
        "infract_roles": [],
        "promote_roles": []
    },
    "infractions": {
        "channel_id": None,
        "log_channel_id": None,
        "embed_title": "Staff Infraction",
        "embed_description": "**User:** {user}\n**Action:** {reason}\n**Issued By:** {moderator}",
        "embed_color": "ED4245"
    },
    "promotions": {
        "channel_id": None,
        "log_channel_id": None,
        "embed_title": "Staff Promotion",
        "embed_description": "Congratulations to {user} on being promoted!\n**Details:** {reason}\n**Promoted By:** {moderator}",
        "embed_color": "57F287"
    }
}

def load_config():
    if not os.path.exists(CONFIG_FILE):
        save_config(DEFAULT_CONFIG)
        return json.loads(json.dumps(DEFAULT_CONFIG))
    with open(CONFIG_FILE, "r") as f:
        return json.load(f)

def save_config(data):
    with open(CONFIG_FILE, "w") as f:
        json.dump(data, f, indent=4)

def build_main_setup_embed():
    return discord.Embed(
        title="Plaza Setup",
        description=(
            "🕓 Select **an option** to setup your server.\n\n"
            "❤️ Community Server\n"
            "> If you ever have any issues with the bot or require assistance come and talk to someone in our Community Server. https://discord.gg/GJbP8asQXu"
        ),
        color=discord.Color.blurple()
    )
def build_permissions_embed(guild: discord.Guild, config: dict):
    inf_roles = [f"<@&{r}>" for r in config["permissions"]["infract_roles"]]
    pro_roles = [f"<@&{r}>" for r in config["permissions"]["promote_roles"]]
    embed = discord.Embed(
        title="Manage Permissions",
        description="Select which roles can use the bot's commands below.",
        color=discord.Color.blurple()
    )
    embed.add_field(
        name="Infraction Command Roles (`/infract`)",
        value=", ".join(inf_roles) if inf_roles else "*Administrator only (none set)*",
        inline=False
    )
    embed.add_field(
        name="Promotion Command Roles (`/promote`)",
        value=", ".join(pro_roles) if pro_roles else "*Administrator only (none set)*",
        inline=False
    )
    return embed

def build_module_embed(module_key: str, title_label: str, config: dict):
    data = config[module_key]
    ch = f"<#{data['channel_id']}>" if data["channel_id"] else "*Not set*"
    log_ch = f"<#{data['log_channel_id']}>" if data["log_channel_id"] else "*Not set*"
    return discord.Embed(
        title=f"{title_label} Settings",
        description=(
            f"**Announcement Channel:** {ch}\n"
            f"**Logs Channel:** {log_ch}\n\n"
            f"**Embed Title:** `{data['embed_title']}`\n"
            f"**Embed Color:** `#{data['embed_color']}`\n"
            f"**Embed Description:**\n```{data['embed_description']}```\n"
            "*Variables: `{user}`, `{reason}`, `{moderator}`*"
        ),
        color=int(data["embed_color"], 16)
    )
class EmbedCustomizeModal(discord.ui.Modal):
    def __init__(self, module_key: str, title_label: str):
        super().__init__(title=f"Customize {title_label} Embed")
        self.module_key = module_key
        self.title_label = title_label
        config = load_config()[module_key]

        self.embed_title = discord.ui.TextInput(
            label="Embed Title",
            default=config["embed_title"],
            max_length=256
        )
        self.embed_desc = discord.ui.TextInput(
            label="Embed Description ({user}, {reason}, {moderator})",
            style=discord.TextStyle.paragraph,
            default=config["embed_description"],
            max_length=2000
        )
        self.embed_color = discord.ui.TextInput(
            label="Hex Color (6 characters, e.g. 5865F2)",
            default=config["embed_color"],
            min_length=6,
            max_length=6
        )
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

        await interaction.response.edit_message(
            embed=build_module_embed(self.module_key, self.title_label, config),
            view=ModuleConfigView(self.module_key, self.title_label)
        )

class MainConfigSelect(discord.ui.Select):
    def __init__(self):
        options = [
            discord.SelectOption(
                label="Manage Permissions",
                value="permissions",
                description="Manage what commands roles can use",
                emoji="🛡️"
            ),
            discord.SelectOption(
                label="Infractions",
                value="infractions",
                description="Set infraction channels and customize the embed",
                emoji="⚠️"
            ),
            discord.SelectOption(
                label="Promotions",
                value="promotions",
                description="Set promotion channels and customize the embed",
                emoji="🎉"
            )
        ]
        super().__init__(placeholder="Config Menu", min_values=1, max_values=1, options=options)

    async def callback(self, interaction: discord.Interaction):
        config = load_config()
        choice = self.values[0]
        if choice == "permissions":
            await interaction.response.edit_message(
                embed=build_permissions_embed(interaction.guild, config),
                view=PermissionsView()
            )
        elif choice == "infractions":
            await interaction.response.edit_message(
                embed=build_module_embed("infractions", "Infractions", config),
                view=ModuleConfigView("infractions", "Infractions")
            )
        elif choice == "promotions":
            await interaction.response.edit_message(
                embed=build_module_embed("promotions", "Promotions", config),
                view=ModuleConfigView("promotions", "Promotions")
            )
class MainSetupView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=300)
        self.add_item(MainConfigSelect())

class BackToConfigSelect(discord.ui.Select):
    def __init__(self):
        options = [
            discord.SelectOption(
                label="Back to Plaza Setup",
                value="main",
                description="Return to the main Config Menu",
                emoji="↩️"
            )
        ]
        super().__init__(placeholder="Config menu", min_values=1, max_values=1, options=options)

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.edit_message(
            embed=build_main_setup_embed(),
            view=MainSetupView()
        )

class InfractRoleSelect(discord.ui.RoleSelect):
    def __init__(self):
        super().__init__(placeholder="Select roles allowed to use /infract", min_values=0, max_values=10)

    async def callback(self, interaction: discord.Interaction):
        config = load_config()
        config["permissions"]["infract_roles"] = [r.id for r in self.values]
        save_config(config)
        await interaction.response.edit_message(
            embed=build_permissions_embed(interaction.guild, config),
            view=PermissionsView()
        )

class PromoteRoleSelect(discord.ui.RoleSelect):
    def __init__(self):
        super().__init__(placeholder="Select roles allowed to use /promote", min_values=0, max_values=10)

    async def callback(self, interaction: discord.Interaction):
        config = load_config()
        config["permissions"]["promote_roles"] = [r.id for r in self.values]
        save_config(config)
        await interaction.response.edit_message(
            embed=build_permissions_embed(interaction.guild, config),
            view=PermissionsView()
        )

class PermissionsView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=300)
        self.add_item(InfractRoleSelect())
        self.add_item(PromoteRoleSelect())
        self.add_item(BackToConfigSelect())

class ModuleChannelSelect(discord.ui.ChannelSelect):
    def __init__(self, module_key: str, title_label: str, field_key: str, placeholder: str):
        super().__init__(
            placeholder=placeholder,
            channel_types=[discord.ChannelType.text],
            min_values=1,
            max_values=1
        )
        self.module_key = module_key
        self.title_label = title_label
        self.field_key = field_key

    async def callback(self, interaction: discord.Interaction):
        config = load_config()
        config[self.module_key][self.field_key] = self.values[0].id
        save_config(config)
        await interaction.response.edit_message(
            embed=build_module_embed(self.module_key, self.title_label, config),
            view=ModuleConfigView(self.module_key, self.title_label)
        )
class CustomizeEmbedButton(discord.ui.Button):
    def __init__(self, module_key: str, title_label: str):
        super().__init__(label="Customize Embed", style=discord.ButtonStyle.primary, emoji="🎨")
        self.module_key = module_key
        self.title_label = title_label

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.send_modal(EmbedCustomizeModal(self.module_key, self.title_label))

class ModuleConfigView(discord.ui.View):
    def __init__(self, module_key: str, title_label: str):
        super().__init__(timeout=300)
        self.add_item(ModuleChannelSelect(module_key, title_label, "channel_id", f"Select where {title_label.lower()} go"))
        self.add_item(ModuleChannelSelect(module_key, title_label, "log_channel_id", f"Select where {title_label.lower()} logs go"))
        self.add_item(CustomizeEmbedButton(module_key, title_label))
        self.add_item(BackToConfigSelect())

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)

def has_command_permission(interaction: discord.Interaction, perm_key: str) -> bool:
    if interaction.user.guild_permissions.administrator:
        return True
    allowed_roles = load_config()["permissions"][perm_key]
    user_role_ids = [r.id for r in interaction.user.roles]
    return any(role_id in user_role_ids for role_id in allowed_roles)

@bot.event
async def on_ready():
    await bot.tree.sync()
    print(f"Logged in as {bot.user}")

@bot.tree.command(name="setup", description="Open the Plaza Setup menu")
@app_commands.default_permissions(administrator=True)
async def setup(interaction: discord.Interaction):
    await interaction.response.send_message(
        embed=build_main_setup_embed(),
        view=MainSetupView(),
        ephemeral=True
    )

async def execute_action(interaction: discord.Interaction, module_key: str, perm_key: str, user: discord.Member, reason: str):
    if not has_command_permission(interaction, perm_key):
        await interaction.response.send_message("You do not have permission to use this command.", ephemeral=True)
        return

    config = load_config()[module_key]
    if not config["channel_id"]:
        await interaction.response.send_message("No channel configured yet. Run `/setup` first.", ephemeral=True)
        return

    formatted_desc = (
        config["embed_description"]
        .replace("{user}", user.mention)
        .replace("{reason}", reason)
        .replace("{moderator}", interaction.user.mention)
    )
    embed = discord.Embed(
        title=config["embed_title"],
        description=formatted_desc,
        color=int(config["embed_color"], 16)
    )

    target_channel = interaction.guild.get_channel(config["channel_id"])
    if target_channel:
        await target_channel.send(embed=embed)

    if config["log_channel_id"]:
        log_channel = interaction.guild.get_channel(config["log_channel_id"])
        if log_channel:
            await log_channel.send(embed=embed)

    await interaction.response.send_message(f"Successfully logged for {user.mention}.", ephemeral=True)

@bot.tree.command(name="infract", description="Issue an infraction to a member")
async def infract(interaction: discord.Interaction, user: discord.Member, reason: str):
    await execute_action(interaction, "infractions", "infract_roles", user, reason)

@bot.tree.command(name="promote", description="Promote a member")
async def promote(interaction: discord.Interaction, user: discord.Member, reason: str):
    await execute_action(interaction, "promotions", "promote_roles", user, reason)

bot.run(os.environ["DISCORD_TOKEN"])
