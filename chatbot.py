"""Banking assistant: OpenAI when a key is set, built-in answers otherwise."""
import os

from dotenv import load_dotenv

from utils import log_error

load_dotenv()

FAQ = {
    "How to open a savings account?": (
        ("savings", "open"),
        "Choose a bank, then apply online or at a branch with proof of identity and address (Aadhaar and PAN are "
        "usual), a photo and any minimum deposit. The bank completes KYC before the account is active."),
    "What is the difference between FD and RD?": (
        ("fd", "rd", "fixed deposit", "recurring deposit"),
        "A fixed deposit (FD) invests one lump sum for a set term. A recurring deposit (RD) invests a fixed amount "
        "every month. Both pay a rate agreed at the start, and closing early usually costs a penalty."),
    "Explain NEFT, RTGS, and IMPS.": (
        ("neft", "rtgs", "imps"),
        "NEFT settles in half-hourly batches and suits any amount. RTGS settles instantly and is for large transfers, "
        "from ₹2 lakh. IMPS is instant, for smaller amounts. All three run 24x7."),
    "How to apply for a loan?": (
        ("loan",),
        "Check your eligibility and credit score, compare interest rates and fees, then apply with identity, address "
        "and income proof. Read the repayment schedule and foreclosure charges before signing."),
    "What is credit score and how to improve it?": (
        ("credit score", "cibil"),
        "It is a number, 300 to 900 in India, that shows how reliably you repay. Pay every bill on time, use well "
        "under your credit limit, avoid many applications close together, and check your report for errors."),
}


def offline_answer(query):
    words = f" {''.join(c if c.isalnum() else ' ' for c in query.lower())} "
    words = " ".join(words.split()).join("  ")
    best, hits = None, 0
    for keywords, answer in FAQ.values():
        found = sum(f" {keyword} " in words for keyword in keywords)
        if found > hits:
            best, hits = answer, found
    return best or ("I can answer offline about savings accounts, FD and RD, NEFT/RTGS/IMPS, loans and credit scores. "
                    "Set OPENAI_API_KEY in .env for other questions.")


def chatbot_response(query):
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        return offline_answer(query)
    try:
        from openai import OpenAI

        response = OpenAI(api_key=key, timeout=20).chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            messages=[
                {"role": "system", "content": "You are a helpful banking assistant. Never ask for passwords, PINs or OTPs."},
                {"role": "user", "content": query},
            ],
        )
        return response.choices[0].message.content
    except Exception as error:
        log_error(f"AI request failed: {type(error).__name__}")
        return "The AI service is unavailable, so here is the built-in answer.\n\n" + offline_answer(query)
