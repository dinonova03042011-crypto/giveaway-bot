import discord
from discord.ext import commands, tasks
import asyncio, random, re, json, os, time
from http.server import BaseHTTPRequestHandler, HTTPServer
import threading

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Bot is alive!")
    def log_message(self, *args):
        pass

def keep_alive():
    port = int(os.environ.get("PORT", 10000))
    server = HTTPServer(("0.0.0.0", port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()

keep_alive()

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
    if d > 0: return f"{d} ngay {h} gio {m} phut"
    if h > 0: return f"{h} gio {m} phut"
    if m > 0: return f"{m} phut {s} giay"
    return f"{s} giay"

async def end_giveaway(mid):
    d = giveaways.get(str(mid))
    if not d or d["ended"]: return
   