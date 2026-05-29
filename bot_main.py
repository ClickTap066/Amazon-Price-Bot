import discord
from discord import app_commands
import asyncio
from playwright.async_api import async_playwright
import db

import os
TOKEN = os.environ["TOKEN"]


# ---------- SCRAPER ----------
async def get_price(page):
    el = await page.query_selector("span.a-price span.a-offscreen")
    text = await el.inner_text() if el else None

    if not text:
        return None

    try:
        return float(text.replace("$", "").replace(",", ""))
    except:
        return None


# ---------- DISCORD BOT ----------
class Client(discord.Client):
    def __init__(self):
        super().__init__(intents=discord.Intents.default())
        self.tree = app_commands.CommandTree(self)

    async def setup_hook(self):
        await self.tree.sync()


client = Client()


# ---------- COMMAND: ADD TRACK ----------
@client.tree.command(name="checkprice")
async def checkprice(interaction: discord.Interaction, url: str):
    db.add_track(interaction.user.id, url)

    await interaction.response.send_message(
        "🔍 Tracking started! I will notify you on price drops."
    )


# ---------- COMMAND: STOP ----------
@client.tree.command(name="stop")
async def stop(interaction: discord.Interaction):
    db.remove_track(interaction.user.id)
    await interaction.response.send_message("🛑 Tracking stopped.")


# ---------- COMMAND: LIST ----------
@client.tree.command(name="list")
async def list_tracking(interaction: discord.Interaction):
    tracks = db.get_all_tracks()
    user_tracks = [t for t in tracks if t[0] == interaction.user.id]

    if not user_tracks:
        await interaction.response.send_message("📭 You are not tracking anything.")
        return

    msg = "📦 Your tracked items:\n\n"
    for user_id, url, price in user_tracks:
        msg += f"{url}\n💰 Last Price: {price}\n\n"

    await interaction.response.send_message(msg)


# ---------- BACKGROUND WORKER ----------
async def price_worker():
    await client.wait_until_ready()

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        while True:
            tracks = db.get_all_tracks()

            for user_id, url, last_price in tracks:
                try:
                    await page.goto(url, wait_until="domcontentloaded")
                    await page.wait_for_timeout(3000)

                    price = await get_price(page)

                    if price is None:
                        continue

                    # first time
                    if last_price is None:
                        db.update_price(user_id, url, price)
                        continue

                    # PRICE DROP ALERT
                    if price < last_price:
                        user = await client.fetch_user(user_id)

                        embed = discord.Embed(
                            title="🔥 PRICE DROP ALERT",
                            description=f"Old: ${last_price}\nNew: ${price}",
                            color=0x00ff00
                        )

                        await user.send(embed=embed)

                        db.update_price(user_id, url, price)
                    else:
                        db.update_price(user_id, url, price)

                except Exception as e:
                    print("Error:", e)

            await asyncio.sleep(60)


# ---------- RUN BOT ----------
async def setup():
    client.loop.create_task(price_worker())


async def main():
    async with client:
        await setup()
        await client.start(TOKEN)

asyncio.run(main())