import os
import re
import sqlite3
import discord
from discord.ext import commands

TOKEN = os.environ["DISCORD_TOKEN"]
CHANNEL_ID = int(os.environ.get("TRACKED_CHANNEL_ID", "0"))

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

db = sqlite3.connect("sefbot.db")
db.execute("""
CREATE TABLE IF NOT EXISTS totals (
user_id INTEGER PRIMARY KEY,
total INTEGER NOT NULL DEFAULT 0
)
""")
db.commit()

@bot.event
async def on_ready():
print(f"SEF-BOT online: {bot.user}")

@bot.event
async def on_message(message):
if message.author.bot:
return

# Ako je postavljen kanal, prati +broj samo u tom kanalu
if CHANNEL_ID and message.channel.id != CHANNEL_ID:
return

match = re.fullmatch(r"\+(\d+)", message.content.strip())

if match:
amount = int(match.group(1))

db.execute("""
INSERT INTO totals (user_id, total)
VALUES (?, ?)
ON CONFLICT(user_id)
DO UPDATE SET total = total + ?
""", (message.author.id, amount, amount))
db.commit()

total = db.execute(
"SELECT total FROM totals WHERE user_id = ?",
(message.author.id,)
).fetchone()[0]

embed = discord.Embed(
title="✅ Unos zabilježen",
color=discord.Color.green()
)

embed.add_field(
name="Korisnik",
value=message.author.mention,
inline=False
)
embed.add_field(
name="Iznos",
value=f"+{amount}",
inline=True
)
embed.add_field(
name="Ukupno",
value=f"**{total:,}**".replace(",", "."),
inline=True
)

await message.reply(embed=embed, mention_author=False)

@bot.command()
async def ukupno(ctx, member: discord.Member = None):
member = member or ctx.author

row = db.execute(
"SELECT total FROM totals WHERE user_id = ?",
(member.id,)
).fetchone()

total = row[0] if row else 0

await ctx.send(
f"📊 {member.mention} ukupno: **{total:,}**".replace(",", ".")
)

@bot.command()
async def top(ctx):
rows = db.execute(
"SELECT user_id, total FROM totals ORDER BY total DESC LIMIT 10"
).fetchall()

if not rows:
await ctx.send("Još nema unosa.")
return

tekst = []

for i, (user_id, total) in enumerate(rows, 1):
tekst.append(
f"**{i}.** <@{user_id}> — **{total:,}**".replace(",", ".")
)

embed = discord.Embed(
title="🏆 TOP 10",
description="\n".join(tekst),
color=discord.Color.gold()
)

await ctx.send(embed=embed)

bot.run(TOKEN)
