from collections import defaultdict
from datetime import timedelta
from io import BytesIO

import jdatetime
from django.conf import settings
from django.contrib import admin
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone

from .finance import results
from .models import Deal, Feedback, Receipt, Ticket


def jalali(day):
    return jdatetime.date.fromgregorian(date=day).strftime("%Y/%m/%d")


def data_for(days):
    end = timezone.localdate()
    start = end - timedelta(days=days - 1)
    step = (days + 5) // 6
    periods = [[jalali(start + timedelta(days=i)), 0, 0] for i in range(0, days, step)]
    sales = Deal.objects.filter(stage="won", won_on__range=(start, end), final_amount__isnull=False)
    receipts = Receipt.objects.filter(state="paid", paid_on__range=(start, end))
    for day, amount in sales.values_list("won_on", "final_amount"):
        periods[(day-start).days // step][1] += amount
    contracts = defaultdict(int)
    for day, amount, number in receipts.values_list("paid_on", "amount", "contract__number"):
        periods[(day-start).days // step][2] += amount
        contracts[number or "بدون قرارداد"] += amount
    peak = max([1] + [max(a, b) for _, a, b in periods])
    bars = [(label, a, b, round(a*100/peak), round(b*100/peak)) for label, a, b in periods]
    agents = defaultdict(lambda: [0, 0, 0, 0])
    for name, at, created in Ticket.objects.filter(responded__date__range=(start, end)).values_list(
            "responder__username", "responded", "created"):
        row = agents[name or "ثبت‌نشده"]
        row[0] += 1
        row[1] += (at-created).total_seconds()/60
    for name in Ticket.objects.filter(resolved__date__range=(start, end)).values_list("resolver__username", flat=True):
        agents[name or "ثبت‌نشده"][2] += 1
    scores = [0] * 5
    for score, name in Feedback.objects.filter(created__date__range=(start, end)).values_list("score", "ticket__resolver__username"):
        scores[score-1] += 1
        agents[name or "ثبت‌نشده"][3] += 1
    count = sum(scores)
    avg = round(sum(i*n for i,n in enumerate(scores, 1))/count, 2) if count else None
    team = [(name, n, round(minutes/n, 1) if n else None, solved, votes)
            for name, (n, minutes, solved, votes) in sorted(agents.items())]
    totals = [sum(row[i] for row in periods) for i in (1, 2)]
    return dict(**results(start, end), days=days, start=jalali(start), end=jalali(end), bars=bars, periods=periods,
                team=team, contracts=sorted(contracts.items(), key=lambda x: -x[1]), votes=count,
                rating=avg, sales=totals[0], received=totals[1], solved=sum(x[3] for x in team),
                scores=[(i,n,round(100*n/count) if count else 0) for i,n in enumerate(scores,1)][::-1],
                incomplete=Deal.objects.filter(stage="won", won_on=None).count())


def tables(d):
    return [
        ("خلاصه", ["شاخص", "مقدار"], [("فروش قطعی به تومان", d["sales"]), ("دریافتی به تومان", d["received"]),
         ("فاکتور قطعی", d["billed"]), ("هزینه", d["cost"]), ("سود و زیان", d["profit"]),
         ("رفع مشکل", d["solved"]), ("میانگین رضایت از پنج", d["rating"]), ("تعداد نظر", d["votes"])]),
        ("فروش و وصول", ["ابتدای بازه", "فروش قطعی (تومان)", "وصول (تومان)"], d["periods"]),
        ("قراردادها", ["شماره قرارداد", "وصول (تومان)"], d["contracts"]),
        ("کارشناسان", ["کارشناس", "اولین پاسخ", "میانگین دقیقه", "رفع مشکل", "تعداد نظر"], d["team"]),
        ("رضایت", ["امتیاز", "تعداد", "درصد"], d["scores"]),
    ]


def excel(d):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter
    book = Workbook()
    book.remove(book.active)
    for title, columns, rows in tables(d):
        sheet = book.create_sheet(title)
        sheet.sheet_view.rightToLeft = True
        sheet.freeze_panes = "A3"
        sheet.append([f"{title}  |  {d['start']} تا {d['end']}"])
        sheet.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(columns))
        sheet.append(columns)
        for row in rows:
            sheet.append(row)
        sheet.auto_filter.ref = f"A2:{get_column_letter(len(columns))}{sheet.max_row}"
        for i in range(1,len(columns)+1):
            sheet.column_dimensions[get_column_letter(i)].width = 34 if i == 1 else 24
        for cells in sheet:
            sheet.row_dimensions[cells[0].row].height = 26
            for cell in cells:
                r = cell.row
                if isinstance(cell.value, str):
                    cell.data_type = "s"
                cell.font = Font(name="Tahoma", bold=r<=2, color="FFFFFF" if r<=2 else "12344B")
                cell.fill = PatternFill("solid", fgColor="092A45" if r==1 else "00776C" if r==2 else "EEF7F6" if r%2 else "FFFFFF")
                cell.alignment = Alignment(horizontal="right", vertical="center")
                if isinstance(cell.value, (int,float)):
                    cell.number_format = "#,##0.00" if isinstance(cell.value,float) else "#,##0"
    out = BytesIO()
    book.save(out)
    return out.getvalue()


def pdf(d):
    import arabic_reshaper
    from bidi.algorithm import get_display
    from reportlab.pdfgen.canvas import Canvas
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.lib.pagesizes import A4
    pdfmetrics.registerFont(TTFont("Vazir", str(settings.BASE_DIR/"assets/fonts/7-Vazir/Vazir.ttf")))
    out = BytesIO()
    c = Canvas(out, pagesize=A4)
    c.setTitle("KEAC BI")
    def draw(value, x, y, color="#10324A", size=11, width=520):
        s = "—" if value is None else f"{value:,}" if isinstance(value,int) else str(value)
        s = get_display(arabic_reshaper.reshape(s))
        while pdfmetrics.stringWidth(s,"Vazir",size) > width and size > 7:
            size -= 1
        if pdfmetrics.stringWidth(s,"Vazir",size) > width:
            while pdfmetrics.stringWidth(s,"Vazir",size) > width-12:
                s = s[:-1]
            s += "…"
        c.setFillColor(color)
        c.setFont("Vazir",size)
        c.drawRightString(x,y,s)
    def header():
        c.setFillColor("#082941")
        c.rect(30,750,535,63,fill=1,stroke=0)
        draw("گزارش مدیریتی کیوان",550,787,"white",17)
        draw(d["start"]+" تا "+d["end"],550,763,"#82EAD7")
        draw(c.getPageNumber(),560,20)
        return 723
    y = header()
    for title, columns, rows in tables(d):
        w = 535 / len(columns)
        for i,row in enumerate(rows or [["بدون داده"]]):
            if not i or y < 55:
                if y < 100:
                    c.showPage()
                    y = header()
                draw(title,560,y,"#00776C",14)
                y -= 25
                for j,name in enumerate(columns):
                    draw(name,556-j*w,y,size=10,width=w-10)
                y -= 20
            if i%2==0:
                c.setFillColor("#EDF6F6")
                c.rect(30,y-6,535,19,fill=1,stroke=0)
            for j,value in enumerate(row):
                draw(value,556-j*w,y,width=w-12)
            y -= 20
        y -= 12
    c.save()
    return out.getvalue()


def dashboard(request):
    if not request.user.has_perm("keac.view_bi"):
        raise PermissionDenied
    days = request.GET.get("days", "30")
    d = data_for(int(days) if days in ("30","90","180","365") else 30)
    fmt = request.GET.get("export")
    if fmt in ("xlsx","pdf"):
        mime = "application/pdf" if fmt=="pdf" else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        response = HttpResponse(pdf(d) if fmt=="pdf" else excel(d), content_type=mime)
        response["Content-Disposition"] = f'attachment; filename="keac-{d["days"]}d.{fmt}"'
        return response
    return render(request, "admin/bi.html", {**admin.site.each_context(request), **d, "title":"تحلیل عملکرد شرکت"})
