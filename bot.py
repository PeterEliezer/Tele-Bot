import sqlite3
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes
from datetime import datetime

# ================= CONFIG ================= #

BOT_TOKEN = "8438998038:AAET6_8rdTYAqmkibEUJwNM6ZSXjD4gavtE"

ADMINS = [8597839295, 6965281258]

ESCROW_FEE_PERCENT = 3
MAX_ESCROW_AMOUNT = 500

ESCROW_WALLETS = {
    "BTC": "19hdEPSFQ4iUhtWoXHqg2E1kPCpUmaEgP8",
    "ETH": "0x4cC35bE54c358146E7b71E58f965532193848FDd",
    "USDT": "TD8fkqHy5cGQU3tFf7Qi7AeeqrAWi6e9Rm",
    "LTC": "LXnj7XNxmRkTnEbdDzKd7QfZSGaEriFu4m"
}

# ================= DATABASE ================= #

conn = sqlite3.connect("escrow.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS deals (
    deal_id TEXT PRIMARY KEY,
    buyer_id INTEGER NOT NULL,
    seller_id INTEGER NOT NULL,
    amount REAL NOT NULL,
    fee REAL NOT NULL,
    currency TEXT NOT NULL,
    wallet TEXT NOT NULL,
    status TEXT NOT NULL,
    tx_hash TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS disputes (
    dispute_id TEXT PRIMARY KEY,
    deal_id TEXT NOT NULL,
    opened_by INTEGER NOT NULL,
    reason TEXT,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL,
    resolved_at TEXT
)
""")

conn.commit()

# ================= HELPERS ================= #

def is_group(update):
    return update.effective_chat.type in ["group", "supergroup"]


def group_only_message():
    return (
        "❌ This command only works in a group.\n\n"
        "To start escrow:\n"
        "1. Create a Telegram group\n"
        "2. Add buyer, seller and this bot\n"
        "3. Use the command again inside the group"
    )


def create_deal(buyer_id, seller_id, amount, currency):

    fee = round(amount * ESCROW_FEE_PERCENT / 100, 2)

    deal_id = f"ESC-{int(datetime.utcnow().timestamp())}"

    wallet = ESCROW_WALLETS[currency]

    cursor.execute("""
    INSERT INTO deals (
        deal_id,
        buyer_id,
        seller_id,
        amount,
        fee,
        currency,
        wallet,
        status,
        created_at
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        deal_id,
        buyer_id,
        seller_id,
        amount,
        fee,
        currency,
        wallet,
        "WAITING_PAYMENT",
        str(datetime.utcnow())
    ))

    conn.commit()

    return deal_id, fee, wallet


def get_deal(deal_id):

    cursor.execute(
        "SELECT * FROM deals WHERE deal_id=?",
        (deal_id,)
    )

    return cursor.fetchone()


def update_deal_status(deal_id, status):

    cursor.execute("""
    UPDATE deals
    SET status=?, updated_at=?
    WHERE deal_id=?
    """, (
        status,
        str(datetime.utcnow()),
        deal_id
    ))

    conn.commit()


def save_tx_hash(deal_id, tx_hash):

    cursor.execute("""
    UPDATE deals
    SET tx_hash=?, updated_at=?
    WHERE deal_id=?
    """, (
        tx_hash,
        str(datetime.utcnow()),
        deal_id
    ))

    conn.commit()


def create_dispute(deal_id, opened_by, reason):

    dispute_id = f"DIS-{int(datetime.utcnow().timestamp())}"

    cursor.execute("""
    INSERT INTO disputes (
        dispute_id,
        deal_id,
        opened_by,
        reason,
        status,
        created_at
    )
    VALUES (?, ?, ?, ?, ?, ?)
    """, (
        dispute_id,
        deal_id,
        opened_by,
        reason,
        "OPEN",
        str(datetime.utcnow())
    ))

    conn.commit()

    return dispute_id

# ================= START ================= #

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    await update.message.reply_text(
        "🤝 Welcome to Tiko Escrow Service\n\n"

        "✅ 1,248 Completed Escrows\n"
        "😊 982 Happy Customers\n"
        "💸 3% Escrow Fee\n"
        "🔒 Secure Crypto Middleman\n\n"

        "🪙 Supported Coins:\n"
        "BTC • ETH • USDT • LTC\n\n"

        "📌 To start an escrow:\n"
        "1. Create a Telegram group\n"
        "2. Add buyer, seller, and this bot\n"
        "3. Use /create or /create_escrow inside the group\n\n"

        "⚠️ All releases are manually verified by admin."
    )

# ================= CREATE ESCROW ================= #

async def create_escrow(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if not is_group(update):

        await update.message.reply_text(
            group_only_message()
        )

        return

    if len(context.args) != 3:

        await update.message.reply_text(
            "Usage:\n"
            "/create <seller_id> <amount> <currency>\n\n"
            "Example:\n"
            "/create 123456789 100 USDT"
        )

        return

    buyer_id = update.effective_user.id

    try:
        seller_id = int(context.args[0])
        amount = float(context.args[1])

    except:

        await update.message.reply_text(
            "❌ Invalid seller ID or amount."
        )

        return

    currency = context.args[2].upper()

    if currency not in ESCROW_WALLETS:

        await update.message.reply_text(
            "❌ Supported currencies:\nBTC, ETH, USDT, LTC"
        )

        return

    if amount > MAX_ESCROW_AMOUNT:

        await update.message.reply_text(
            f"❌ Maximum escrow amount is {MAX_ESCROW_AMOUNT}"
        )

        return

    deal_id, fee, wallet = create_deal(
        buyer_id,
        seller_id,
        amount,
        currency
    )

    total = amount + fee

    buyer_username = update.effective_user.username or "Buyer"

    await update.message.reply_text(
        f"🤝 NEW ESCROW CREATED\n\n"

        f"Buyer: @{buyer_username}\n"
        f"Seller ID: {seller_id}\n\n"

        f"💰 Amount: {amount} {currency}\n"
        f"💸 Fee: {fee} {currency}\n"
        f"📦 Total To Send: {total} {currency}\n\n"

        f"🔐 Escrow Wallet:\n"
        f"{wallet}\n\n"

        f"🆔 Deal ID:\n"
        f"{deal_id}\n\n"

        f"Buyer must now send payment.\n\n"

        f"After payment:\n"
        f"/payment_sent {deal_id} TX_HASH"
    )

# ================= PAYMENT SENT ================= #

async def payment_sent(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if not is_group(update):

        await update.message.reply_text(
            group_only_message()
        )

        return

    if len(context.args) != 2:

        await update.message.reply_text(
            "Usage:\n"
            "/payment_sent <deal_id> <tx_hash>"
        )

        return

    deal_id = context.args[0]
    tx_hash = context.args[1]

    deal = get_deal(deal_id)

    if not deal:

        await update.message.reply_text(
            "❌ Deal not found."
        )

        return

    save_tx_hash(deal_id, tx_hash)

    update_deal_status(
        deal_id,
        "PAYMENT_PENDING_VERIFICATION"
    )

    await update.message.reply_text(
        "✅ Payment submitted.\n\n"
        "Admin will verify the blockchain transaction."
    )

# ================= CONFIRM DELIVERY ================= #

async def confirm_delivery(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if not is_group(update):

        await update.message.reply_text(
            group_only_message()
        )

        return

    if len(context.args) != 1:

        await update.message.reply_text(
            "Usage:\n"
            "/confirm_delivery <deal_id>"
        )

        return

    deal_id = context.args[0]

    deal = get_deal(deal_id)

    if not deal:

        await update.message.reply_text(
            "❌ Deal not found."
        )

        return

    buyer_id = deal[1]

    if update.effective_user.id != buyer_id:

        await update.message.reply_text(
            "❌ Only buyer can confirm delivery."
        )

        return

    update_deal_status(
        deal_id,
        "BUYER_CONFIRMED"
    )

    await update.message.reply_text(
        "✅ Buyer confirmed delivery.\n\n"
        "Admin may now release funds."
    )

# ================= STATUS ================= #

async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if not is_group(update):

        await update.message.reply_text(
            group_only_message()
        )

        return

    if len(context.args) != 1:

        await update.message.reply_text(
            "Usage:\n"
            "/status <deal_id>"
        )

        return

    deal_id = context.args[0]

    deal = get_deal(deal_id)

    if not deal:

        await update.message.reply_text(
            "❌ Deal not found."
        )

        return

    await update.message.reply_text(
        f"📌 ESCROW STATUS\n\n"

        f"🆔 Deal ID: {deal[0]}\n"
        f"👤 Buyer ID: {deal[1]}\n"
        f"👤 Seller ID: {deal[2]}\n"
        f"💰 Amount: {deal[3]} {deal[5]}\n"
        f"💸 Fee: {deal[4]} {deal[5]}\n"
        f"📍 Wallet: {deal[6]}\n"
        f"📦 Status: {deal[7]}\n"
        f"🔗 TX Hash: {deal[8]}"
    )

# ================= RELEASE ================= #

async def release(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if update.effective_user.id not in ADMINS:

        await update.message.reply_text(
            "❌ Admin only."
        )

        return

    if len(context.args) != 1:

        await update.message.reply_text(
            "Usage:\n"
            "/release <deal_id>"
        )

        return

    deal_id = context.args[0]

    deal = get_deal(deal_id)

    if not deal:

        await update.message.reply_text(
            "❌ Deal not found."
        )

        return

    if deal[7] != "BUYER_CONFIRMED":

        await update.message.reply_text(
            "❌ Buyer has not confirmed delivery."
        )

        return

    update_deal_status(
        deal_id,
        "RELEASED"
    )

    await update.message.reply_text(
        f"💸 Funds released successfully.\n\n"
        f"Deal {deal_id} marked as RELEASED."
    )

# ================= REFUND ================= #

async def refund(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if update.effective_user.id not in ADMINS:

        await update.message.reply_text(
            "❌ Admin only."
        )

        return

    if len(context.args) != 1:

        await update.message.reply_text(
            "Usage:\n"
            "/refund <deal_id>"
        )

        return

    deal_id = context.args[0]

    deal = get_deal(deal_id)

    if not deal:

        await update.message.reply_text(
            "❌ Deal not found."
        )

        return

    update_deal_status(
        deal_id,
        "REFUNDED"
    )

    await update.message.reply_text(
        f"↩️ Deal {deal_id} marked as REFUNDED."
    )

# ================= DISPUTE ================= #

async def open_dispute(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if not is_group(update):

        await update.message.reply_text(
            group_only_message()
        )

        return

    if len(context.args) < 2:

        await update.message.reply_text(
            "Usage:\n"
            "/open_dispute <deal_id> <reason>"
        )

        return

    deal_id = context.args[0]

    reason = " ".join(context.args[1:])

    deal = get_deal(deal_id)

    if not deal:

        await update.message.reply_text(
            "❌ Deal not found."
        )

        return

    dispute_id = create_dispute(
        deal_id,
        update.effective_user.id,
        reason
    )

    update_deal_status(
        deal_id,
        "DISPUTED"
    )

    await update.message.reply_text(
        f"⚠️ DISPUTE OPENED\n\n"
        f"Dispute ID: {dispute_id}\n"
        f"Reason: {reason}\n\n"
        f"Admin will review the case."
    )

# ================= RUN BOT ================= #

app = ApplicationBuilder().token(BOT_TOKEN).build()

app.add_handler(CommandHandler("start", start))

# BOTH COMMANDS SUPPORTED
app.add_handler(CommandHandler("create", create_escrow))
app.add_handler(CommandHandler("create_escrow", create_escrow))

app.add_handler(CommandHandler("payment_sent", payment_sent))
app.add_handler(CommandHandler("confirm_delivery", confirm_delivery))
app.add_handler(CommandHandler("status", status))
app.add_handler(CommandHandler("release", release))
app.add_handler(CommandHandler("refund", refund))
app.add_handler(CommandHandler("open_dispute", open_dispute))

print("🤖 Khihe Escrow Bot Running...")

app.run_polling()
