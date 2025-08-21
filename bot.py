import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters
)
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
import config

logging.basicConfig(level=logging.INFO)

# Memory DB (for demo only)
jobs = {}
claimed_jobs = {}

# Command: /start
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Welcome to the Job Dispatch Demo Bot!\n\n"
        "Use /postjob to create a job.\n"
        "Use /jobs to view open jobs.\n"
    )

# Command: /postjob <job details>
async def post_job(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /postjob <job description>")
        return
    job_id = str(len(jobs) + 1)
    jobs[job_id] = {
        "desc": " ".join(context.args),
        "requester": update.effective_user.id,
        "claimed_by": None,
    }
    await update.message.reply_text(f"✅ Job {job_id} posted: {jobs[job_id]['desc']}")

# Command: /jobs
async def list_jobs(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not jobs:
        await update.message.reply_text("No jobs available right now.")
        return
    for job_id, job in jobs.items():
        if not job["claimed_by"]:
            keyboard = [[InlineKeyboardButton("Claim Job", callback_data=f"claim_{job_id}")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await update.message.reply_text(
                f"📌 Job {job_id}: {job['desc']}", reply_markup=reply_markup
            )

# Button click: claim job
async def claim_job(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    job_id = query.data.split("_")[1]
    if jobs[job_id]["claimed_by"]:
        await query.edit_message_text("❌ Job already claimed.")
        return
    jobs[job_id]["claimed_by"] = query.from_user.id
    claimed_jobs[job_id] = jobs[job_id]

    # Notify requester
    await context.bot.send_message(
        jobs[job_id]["requester"],
        f"✅ Your job {job_id} has been claimed by @{query.from_user.username or query.from_user.id}"
    )
    await query.edit_message_text(f"✅ You claimed Job {job_id}: {jobs[job_id]['desc']}")

    # Generate PDF report
    filename = f"job_{job_id}.pdf"
    c = canvas.Canvas(filename, pagesize=A4)
    c.drawString(100, 750, f"Job Report - ID {job_id}")
    c.drawString(100, 730, f"Description: {jobs[job_id]['desc']}")
    c.drawString(100, 710, f"Requester: {jobs[job_id]['requester']}")
    c.drawString(100, 690, f"Provider: {jobs[job_id]['claimed_by']}")
    c.save()

    # Send PDF to requester
    with open(filename, "rb") as pdf_file:
        await context.bot.send_document(jobs[job_id]["requester"], pdf_file)

# Fallback messages
async def echo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("❓ Unknown command. Try /start")

def main():
    app = ApplicationBuilder().token(config.BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("postjob", post_job))
    app.add_handler(CommandHandler("jobs", list_jobs))
    app.add_handler(CallbackQueryHandler(claim_job, pattern="^claim_"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, echo))

    app.run_polling()

if __name__ == "__main__":
    main()
