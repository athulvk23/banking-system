"""Write a user's own transactions to CSV or PDF."""
import csv

HEADERS = ["ID", "Type", "Amount", "Date (UTC)"]


def export_csv(rows, path):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(HEADERS)
        writer.writerows(rows)
    return path


def export_pdf(rows, path, title="Transaction report"):
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    columns = (50, 110, 210, 330)
    page = canvas.Canvas(str(path), pagesize=A4)
    top = A4[1] - 50

    def draw_header():
        page.setFont("Helvetica-Bold", 14)
        page.drawString(50, top, title)
        page.setFont("Helvetica-Bold", 10)
        for x, header in zip(columns, HEADERS):
            page.drawString(x, top - 30, header)
        page.setFont("Helvetica", 10)
        return top - 50

    y = draw_header()
    for number, kind, amount, date in rows:
        if y < 50:
            page.showPage()
            y = draw_header()
        for x, value in zip(columns, (number, kind, f"INR {amount:,.2f}", date)):
            page.drawString(x, y, str(value))
        y -= 15
    if not rows:
        page.drawString(50, y, "No transactions.")
    page.save()
    return path
