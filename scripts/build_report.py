"""Render the companion Markdown on Windows with ReportLab 4.4.9 and Microsoft YaHei.

ReportLab is not a project dependency. Build from the repository root with:
    uv run --no-project --python 3.12 --with "reportlab==4.4.9" python -X utf8 scripts/build_report.py
Requires C:/Windows/Fonts/msyh.ttc and msyhbd.ttc (Microsoft YaHei).
"""
from pathlib import Path
import re
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics as fonts
from reportlab.pdfbase.ttfonts import TTFont

ROOT = Path(__file__).resolve().parents[1]
for f, file in [("CN","msyh.ttc"), ("BD","msyhbd.ttc")]:
    fonts.registerFont(TTFont(f, "C:/Windows/Fonts/" + file))
W, H = A4
L, B = 49, W - 98
ink, teal, gray, navy, light, white = "#193041","#006E6A","#465E70","#102B41","#E7F4F1","#FFFFFF"
pdf = canvas.Canvas(str(ROOT/"FinalReport.pdf"), pagesize=A4, invariant=1)
pdf.setTitle("从测试通过到可以合并 | 选题四")
pdf.setAuthor("李海豪、印伟辰、丘俊")
source = (ROOT/"FinalReport.md").read_text("utf8").strip()
title, *pages = source.split("\n## ")
title = title.strip().removeprefix("# ")


def width(s, fs, f="CN"):
    return fonts.stringWidth(s, f, fs)


def rect(x, y, w, h, color):
    pdf.setFillColor(HexColor(color))
    pdf.rect(x, H-y-h, w, h, stroke=0, fill=1)


def draw(x, y, s, size=11, color=ink, face="CN"):
    pdf.setFillColor(HexColor(color))
    pdf.setFont(face, size)
    pdf.drawString(x, H-y, s)


def wrap(s, w, fs, face="CN"):
    lines, line = [], ""
    for tok in re.findall(r"[a-zA-Z0-9_./:#-]+|.", s):
        if line and width(line+tok, fs, face) > w:
            if tok in "，。！？、）。；”":
                lines.append(line[:-1])
                line = line[-1]
            else:
                lines.append(line.rstrip())
                line = ""
        line = (line + tok).lstrip()
    if line:
        lines.append(line)
    return lines


def paragraph(y, text, fs, x=L, w=B, color=ink, face="CN"):
    for line in wrap(text, w, fs, face):
        draw(x, y+fs, line, fs, color, face)
        y += fs*1.69
    return y


def table(y, body):
    rows = [[v.strip() for v in row.strip("|").split("|")] for row in body.splitlines() if "---" not in row]
    n = len(rows[0])
    weights = {
        "顺序":[.17,.27,.56], "输入":[.23,.32,.45], "判定":[.19,.405,.405],
        "时间点":[.21,.30,.49], "样例":[.105,.331,.12,.09,.09,.158,.106],
        "事后补验":[.21,.42,.37], "功能家族":[.245,.14,.14,.475], "有效 head":[.185,.13,.685],
        "标识":[.105,.71,.185], "成员":[.16,.485,.355], "日期":[.10,.14,.15,.61],
    }.get(rows[0][0], [1/n]*n)
    if n == 6 and rows[0][0] == "流程":
        weights = [.12,.224,.14,.145,.181,.19]
    ws = [B*v for v in weights]
    fs = 10.2 if n >= 6 else 10.6
    for r, row in enumerate(rows):
        face = "BD" if not r else "CN"
        texts = [wrap(v, w-15, fs, face) for v, w in zip(row, ws)]
        h = max(map(len, texts))*15.7 + (7 if len(rows)>10 else 12)
        if len(rows) > 20:
            h = max(map(len, texts))*14.2 + 4
        rect(L,y,B,h,navy if not r else "#EFF4F7" if r%2 else "#F8FAFB")
        if r and row[0] == "09":
            rect(L,y,B,1.15,teal)
        x=L
        for j, lines in enumerate(texts):
            for k, line in enumerate(lines):
                c = white if not r else teal if j==0 or line=="通" else "#A53922" if line in ("阻","审") else ink
                draw(x+7, y+(h-15.7*len(lines))/2+11+15.7*k, line, fs, c, face)
            x += ws[j]
        y += h
    return y


def links(y, block):
    x = L
    for label, url in re.findall(r"\[(.+?)\]\((.+?)\)",block):
        w = width(label,10,"BD")
        draw(x,y+10,label,10,teal,"BD")
        pdf.linkURL(url,(x,H-y-14,x+w,H-y+1),relative=0,thickness=0)
        rect(x,y+14,w,.55,teal)
        x += w + 24
    return y+17


def panel(y, body):
    lines = []
    for s in body.splitlines():
        lines += wrap(s[2:], B-34, 10.8)
    h = 19*len(lines)+18
    rect(L,y,B,h,light)
    rect(L,y,3,h,teal)
    for i,line in enumerate(lines):
        draw(L+15,y+22+i*19,line,10.8,navy)
    return y+h


for i, page in enumerate(pages, 1):
    heading, body = page.split("\n",1)
    pdf.bookmarkPage(str(i))
    pdf.addOutlineEntry(heading, str(i))
    cover = i==1
    if cover:
        rect(0,0,W,183,navy)
        rect(L,39,27,4,"#50CEBA")
        draw(L,66,"HCI   /   CODING AGENT     +     REVIEW ENGINEERING",10,"#8FE7D6","BD")
        draw(L,119,title,32,white,"BD")
        draw(L,151,"人机交互课程项目     /     选题四     /     工程质量与审查体验",11,white)
        y = 202
    else:
        draw(L,38,"HCI    /    04      +      TYPESET-MCP",9,teal,"BD")
        draw(W-L-104,38,"审查流程与实验报告",10,gray)
        rect(L,51,B,.65,"#B7CACF")
        draw(L,93,heading[:2],22,teal,"BD")
        draw(L+46,93,heading[3:],22,navy,"BD")
        y = 117
    rect(L,788,B,.7,"#B7CACF")
    draw(L,808,"复旦大学   /   人机交互     ·     2026",9,gray)
    draw(W-L-38,808,f"{i:02} / {len(pages)}",9,teal,"BD")
    for block in body.strip().split("\n\n"):
        if block.startswith("### "):
            y = paragraph(y,block[4:],14.3,color=teal,face="BD") + 5
        elif block.startswith("|"):
            y = table(y,block) + 14
            if cover:
                for k, (label, count) in enumerate([("A   原测试漏放",4),("B   加探针漏放",1),("C   完整流程漏放",0)]):
                    x = L + k * 168
                    draw(x, y+12, label, 10, gray, "BD")
                    for n in range(6):
                        rect(x+n*24,y+24,20,9,"#B64C2F" if n<count else "#C7DBDD")
                y += 52
        elif block.startswith(">"):
            y = panel(y,block) + 14
        elif block.startswith("["):
            y = links(y,block) + 12
        else:
            note = block.startswith("证据　")
            y = paragraph(y,block,9.6 if note else 11.8,color=gray if note else ink) + 15
    if i == 3:
        y += 8
        for k, step in enumerate(["固定提交", "实际响应", "独立审查", "核验证据", "维护决定"]):
            x = L + k * 103
            rect(x,y,84,35,navy if k < 3 else teal)
            draw(x+20,y+22,step,11,white,"BD")
            if k < 4:
                draw(x+87,y+22,"→",12,teal)
        y += 46
    print(i, round(y))
    pdf.showPage()
pdf.save()
