import discord
from discord.ext import commands
from discord import app_commands
import json
import time
import os

DATA_FILE = "slowmode_settings.json"

if os.path.exists(DATA_FILE):
    with open(DATA_FILE, "r") as file:
        slowmode_settings = json.load(file)
else:
    slowmode_settings = {}

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)
tree = bot.tree

last_message_time = {}

GUILD_ID = 1419698847155884113

ALLOWED_USERS = [348788054791553025, 305052624401727488]

ROLE_PRIORITY = {
    1428103751952109660: 2,
    1420073825697271878: 1
}

@bot.event
async def on_ready():
    guild = discord.Object(id=GUILD_ID)
    await tree.sync(guild=guild)
    print(f"Bot aktif: {bot.user}")

@tree.command(name="slowsetup", description="Bir kanalda rol başına slowmode ayarla.")
@app_commands.describe(
    kanal="Slowmode uygulanacak kanal",
    rol="Bu slowmode'un uygulanacağı rol",
    sure="Bekleme süresi (saniye cinsinden)"
)
async def slowsetup(interaction: discord.Interaction, kanal: discord.TextChannel, rol: discord.Role, sure: int):
    if interaction.user.id not in ALLOWED_USERS:
        return await interaction.response.send_message(
            "Bu komutu kullanmaya yetkiniz yok.", ephemeral=True
        )

    if str(kanal.id) not in slowmode_settings:
        slowmode_settings[str(kanal.id)] = {}

    slowmode_settings[str(kanal.id)][str(rol.id)] = sure

    with open(DATA_FILE, "w") as file:
        json.dump(slowmode_settings, file, indent=4)

    await interaction.response.send_message(
        f"✔ Slowmode ayarlandı!\n"
        f"📌 Kanal: {kanal.mention}\n"
        f"📌 Rol: {rol.mention}\n"
        f"⏳ Süre: **{sure} saniye**"
    )

@bot.event
async def on_message(message):
    if message.author.bot:
        return

    channel_id = str(message.channel.id)
    user_id = message.author.id
    member = message.guild.get_member(user_id)

    if channel_id not in slowmode_settings:
        return

    applicable_roles = [
        (role_id, seconds) for role_id, seconds in slowmode_settings[channel_id].items()
        if member.get_role(int(role_id))
    ]

    if not applicable_roles:
        return

    applicable_roles.sort(key=lambda x: ROLE_PRIORITY.get(int(x[0]), 0), reverse=True)
    cooldown = applicable_roles[0][1]

    now = time.time()
    last_time = last_message_time.get((user_id, channel_id), 0)

    if now - last_time < cooldown:
        try:
            await message.delete()
        except discord.Forbidden:
            print(f"Mesaj silinemedi: {message.content} | Kullanıcı: {message.author} | Kanal: {message.channel}")
        except discord.HTTPException as e:
            print(f"HTTP Hatası: {e}")

        remaining_seconds = int(cooldown - (now - last_time))
        minutes = remaining_seconds // 60
        seconds = remaining_seconds % 60
        if minutes > 0:
            time_text = f"{minutes} dakika {seconds} saniye"
        else:
            time_text = f"{seconds} saniye"

        warn = await message.channel.send(
            f"<@{user_id}> Bu kanalda tekrar mesaj atmak için **{time_text}** beklemelisin."
        )
        await warn.delete(delay=5)

        return

    last_message_time[(user_id, channel_id)] = now

bot.run(os.environ["DISCORD_TOKEN"])
