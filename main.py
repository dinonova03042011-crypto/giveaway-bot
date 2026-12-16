import discord
from discord.ext import commands, tasks
import asyncio, random, re, json, os, time

# Token lấy từ Environment Variables, không để lộ trong code
TOKEN = os.getenv("TOKEN")
EMOJI_ID = 1576069025614663910
EMOJI = "<:c_Chii:1576069025614663910>"

intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.reactions = True
intents.guilds = True

bot = commands.Bot(command_prefix="!", intents=intents, help_command=None)
giveaways = {}

def save():
    with open("giveaways.json", "w") as f:
        json.dump(giveaways, f)

def load():
    global giveaways
    try:
        with open("giveaways.json") as f:
            giveaways = json.load(f)
    except:
        giveaways = {}

def parse_time(s):
    m = re.match(r"^(\d+)([smhd])$", s.lower())
    if not m: return None
    n, u = int(m.group(1)), m.group(2)
    return n * {"s": 1, "m": 60, "h": 3600, "d": 86400}[u]

def format_time(sec):
    sec = max(0, int(sec))
    d, sec = divmod(sec, 86400)
    h, sec = divmod(sec, 3600)
    m, s = divmod(sec, 60)
    if d > 0: return f"{d} ngày {h} giờ {m} phút"
    if h > 0: return f"{h} giờ {m} phút"
    if m > 0: return f"{m} phút {s} giây"
    return f"{s} giây"

async def end_giveaway(mid):
    d = giveaways.get(str(mid))
    if not d or d["ended"]: return
    d["ended"] = True
    save()
    ch = bot.get_channel(d["channel_id"])
    if not ch: return
    try: msg = await ch.fetch_message(int(mid))
    except: return
    react = None
    for r in msg.reactions:
        if hasattr(r.emoji, "id") and r.emoji.id == EMOJI_ID:
            react = r
            break
    users = [u async for u in react.users() if not u.bot] if react else []
    if not users:
        await ch.send("Không có ai tham gia!")
        return
    winners = random.sample(users, min(d["winners"], len(users)))
    await ch.send(f"🎉 Chúc mừng {', '.join(u.mention for u in winners)} đã thắng **{d['prize']}**!")

@tasks.loop(minutes=5)
async def update_loop():
    for mid, d in list(giveaways.items()):
        if d["ended"]: continue
        remain = d["end_time"] - time.time()
        if remain <= 0:
            await end_giveaway(mid)
            continue
        ch = bot.get_channel(d["channel_id"])
        if not ch: continue
        try: msg = await ch.fetch_message(int(mid))
        except: continue
        embed = discord.Embed(
            title="🎉 GIVEAWAY 🎉",
            description=f"React {EMOJI} để tham gia!\n\n**🎁 Giải:** {d['prize']}\n**🏆 Người thắng:** {d['winners']}\n**⏰ Còn lại:** {format_time(remain)}",
            color=0xFF5DA2
        )
        try: await msg.edit(embed=embed)
        except: pass

@bot.event
async def on_ready():
    print(f"Bot online: {bot.user}")
    load()
    for mid, d in list(giveaways.items()):
        if not d["ended"]:
            remain = d["end_time"] - time.time()
            if remain <= 0:
                await end_giveaway(mid)
    if not update_loop.is_running():
        update_loop.start()

@bot.command(name="gstart")
@commands.has_permissions(manage_messages=True)
async def gstart(ctx, channel: discord.TextChannel, time_str: str, winners: int, *, prize: str):
    sec = parse_time(time_str)
    if not sec:
        return await ctx.send("Sai thời gian! VD: `!gstart #giveaway 3d 1 Nitro`")
    embed = discord.Embed(
        title="🎉 GIVEAWAY 🎉",
        description=f"React {EMOJI} để tham gia!\n\n**🎁 Giải:** {prize}\n**🏆 Người thắng:** {winners}\n**⏰ Còn lại:** {format_time(sec)}",
        color=0xFF5DA2
    )
    embed.set_footer(text=f"Host bởi {ctx.author.display_name}")
    if ctx.guild.icon:
        embed.set_thumbnail(url=ctx.guild.icon.url)
    msg = await channel.send(embed=embed)
    await msg.add_reaction(EMOJI)
    giveaways[str(msg.id)] = {"winners": winners, "prize": prize, "channel_id": channel.id, "ended": False, "end_time": time.time() + sec}
    save()
    await ctx.send(f"Đã tạo tại {