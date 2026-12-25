import os
from threading import Thread
from flask import Flask
import discord
from discord.ext import commands

# Lightweight web server to keep Render's free Web Service alive
app = Flask(__name__)

@app.route("/")
def home():
    return "Bot is online!"

def run_web():
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)

# Discord Bot Setup
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    await bot.tree.sync()
    print(f"Logged in as {bot.user}")

@bot.tree.command(name="ping", description="Check if the bot is online")
async def ping(interaction: discord.Interaction):
    await interaction.response.send_message("Pong!")

if __name__ == "__main__":
    Thread(target=run_web).start()
    bot.run(os.environ["DISCORD_TOKEN"])
