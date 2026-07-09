"""CSV + PDF exports. reportlab imported lazily — only when a PDF is built."""
import csv
from datetime import date, datetime

from app import config
from app.db.models import SplitType


class ReportService:
    def __init__(self, expense_repo, balance_service, settlement_service,
                 member_repo, settings_service):
        self.expenses = expense_repo
        self.balances = balance_service
        self.settlements = settlement_service
        self.members = member_repo
        self.settings = settings_service

    # ---- CSV ----

    def export_expenses_csv(self, path: str, group_id: int,
                            date_from: date | None = None,
                            date_to: date | None = None) -> int:
        expenses = self.expenses.list_filtered(group_id, date_from=date_from, date_to=date_to)
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["ID", "Date", "Description", "Category", "Amount",
                             "Paid by", "Split type", "Shares"])
            for e in expenses:
                shares = "; ".join(
                    f"{s.member.name}: {s.share_amount:.2f}" for s in e.shares)
                writer.writerow([
                    e.id, e.expense_date.isoformat(), e.description, e.category,
                    f"{e.amount:.2f}", e.paid_by.name if e.paid_by else "",
                    SplitType.LABELS.get(e.split_type, e.split_type), shares,
                ])
        return len(expenses)

    # ---- PDF helpers ----

    def _pdf_doc(self, path: str, title: str, subtitle: str):
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import mm
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle("TitleBig", parent=styles["Title"], fontSize=20, spaceAfter=4)
        sub_style = ParagraphStyle("Sub", parent=styles["Normal"], textColor=colors.HexColor("#6b665c"))
        doc = SimpleDocTemplate(path, pagesize=A4, topMargin=18 * mm, bottomMargin=18 * mm)
        story = [
            Paragraph(config.APP_NAME, title_style),
            Paragraph(f"{title} · {subtitle} · Generated {datetime.now():%d %b %Y %H:%M}", sub_style),
            Spacer(1, 8 * mm),
        ]
        return doc, story, styles

    @staticmethod
    def _styled_table(rows, col_widths):
        from reportlab.lib import colors
        from reportlab.platypus import Table, TableStyle

        table = Table(rows, colWidths=col_widths, repeatRows=1)
        table.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9.5),
            ("LINEBELOW", (0, 0), (-1, 0), 0.75, colors.HexColor("#1a1814")),
            ("LINEBELOW", (0, 1), (-1, -2), 0.4, colors.HexColor("#e4e0d8")),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f7f6f2")]),
        ]))
        return table

    # ---- PDF reports ----

    def export_balances_pdf(self, path: str, group_id: int, group_name: str) -> None:
        from reportlab.lib.units import mm

        cur = self.settings.currency
        balances = self.balances.calculate(group_id)
        doc, story, _ = self._pdf_doc(path, "Balance Sheet", group_name)

        rows = [["Member", "Paid", "Share of expenses", "Settled", "Net balance", "Standing"]]
        for b in balances:
            settled = b.settled_paid - b.settled_received
            standing = "is owed" if b.net > 0.005 else ("owes" if b.net < -0.005 else "settled up")
            rows.append([
                b.name, f"{cur}{b.paid:.2f}", f"{cur}{b.owed:.2f}",
                f"{cur}{settled:+.2f}", f"{cur}{b.net:+.2f}", standing,
            ])
        story.append(self._styled_table(rows, [40 * mm, 26 * mm, 34 * mm, 26 * mm, 28 * mm, 24 * mm]))
        doc.build(story)

    def export_settlement_plan_pdf(self, path: str, group_id: int, group_name: str) -> None:
        from reportlab.lib.units import mm

        cur = self.settings.currency
        plan = self.settlements.suggested_plan(group_id)
        names = {m.id: m.name for m in self.members.list_by_group(group_id)}
        doc, story, styles = self._pdf_doc(path, "Settlement Plan", group_name)

        if not plan:
            from reportlab.platypus import Paragraph
            story.append(Paragraph("Everyone is settled up — no payments required.", styles["Normal"]))
        else:
            rows = [["#", "Who pays", "Receives", "Amount"]]
            for i, (frm, to, amount) in enumerate(plan, start=1):
                rows.append([str(i), names.get(frm, f"#{frm}"), names.get(to, f"#{to}"),
                             f"{cur}{amount:.2f}"])
            story.append(self._styled_table(rows, [12 * mm, 55 * mm, 55 * mm, 30 * mm]))
        doc.build(story)
