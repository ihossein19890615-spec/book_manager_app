# -*- coding: utf-8 -*-
import os
from db_manager import Database

def export_books_to_excel(path="reports/books.xlsx"):
    import xlsxwriter
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    db = Database()
    rows = db.get_books()
    wb = xlsxwriter.Workbook(path); ws = wb.add_worksheet("Books")
    hdr = wb.add_format({"bold":True, "bg_color":"#D0E2FF", "align":"center"})
    cols = ["ID","Title","Author","Category","Copies","BarcodeBase","QRBase","Notes","CreatedAt"]
    for i,c in enumerate(cols): ws.write(0,i,c,hdr)
    for r, row in enumerate(rows, start=1):
        for c, val in enumerate(row):
            ws.write(r,c,val)
    wb.close()
    return path

def export_summary_pdf(path="reports/summary.pdf"):
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    db = Database(); s = db.stats_overview()
    c = canvas.Canvas(path, pagesize=A4)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(40, 800, "ملخص النظام")
    c.setFont("Helvetica", 12)
    y=770
    for k,v in s.items():
        c.drawString(40, y, f"{k}: {v}"); y-=20
    c.showPage(); c.save()
    return path
