"""Render the one-page submission note with ReportLab."""
from pathlib import Path
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph
from .run import read
from .calibrate import ROOT, LIMIT

INK = "#173438"
ACCENT = "#A33F23"
MINT = "#D0EBE0"
PAPER = "#FBFAF5"


def render(destination, training, evaluation, baseline):
    width, height = A4
    c = Canvas(str(destination), pagesize=A4)
    c.setTitle("Crosspress | Learning from three readers")
    c.setAuthor("Radheya Shetty")
    c.setFillColor(HexColor(PAPER))
    c.rect(0, 0, width, height, fill=1, stroke=0)

    def text(x, top, value, size=10, font="Helvetica", color=INK):
        c.setFont(font, size)
        c.setFillColor(HexColor(color))
        c.drawString(x, height-top, str(value))

    def paragraph(top, value):
        style = ParagraphStyle("body", fontName="Helvetica", fontSize=11.3, leading=15.5,
                               textColor=HexColor(INK))
        p = Paragraph(value, style)
        _, h = p.wrap(width-86, height)
        p.drawOn(c, 43, height-top-h)
        return top+h

    def rule(y):
        c.setStrokeColor(HexColor(INK))
        c.setLineWidth(.6)
        c.line(43,height-y,width-43,height-y)

    text(43, 40, "CROSSPRESS    /    DUBDUB", 10, "Helvetica-Bold", ACCENT)
    text(410, 40, "RADHEYA SHETTY", 10, "Helvetica-Bold")
    rule(52)
    text(43, 90, "Can three readers teach a crossword?", 30, "Times-Bold")
    y = paragraph(104, "I aimed for five or six correct answers out of eight per reader. "
                  "A perfect score signals that the puzzle is too easy. I used five news days "
                  "to train the creator, then froze its policy for three other dates.")
    text(43, y+28, "What changed", 17, "Times-Bold")
    y = paragraph(y+37, "My first rule reacted to total scores. It kept requesting easier clues even when "
                  "the grid could not fit them. I added short excerpts with the answer blanked out and made "
                  "the clue mix a placement constraint. Every reader gets headlines and one specialty in full.")
    y = paragraph(y+7, "The creator starts with one article detail. After each round it updates two Bayesian "
                  "solve rates from attempts with and without access to the original passage. Skipped clues do "
                  "not count. It balances details across topics and picks the mix that predicts scores closest "
                  "to 5.5. Only the five training rounds drive the updates.")
    y += 29
    text(43,y,"Eight days of play",17,"Times-Bold")
    text(351,y-1,"Shaded scores meet the target",9,"Helvetica-Oblique")
    cols = [47,133,197,288,377,467]
    y += 22
    for x, t in zip(cols,["DATE","DETAILS","SPORTS","ARTS","AFFAIRS","PHASE"]):
        text(x,y,t,8.5,"Helvetica-Bold",ACCENT)
    rule(y+6)
    for i, r in enumerate(training+evaluation):
        y += 18
        if i==5:
            rule(y-12)
        text(cols[0],y,r["day"],9)
        text(cols[1]+12,y,len(r["details"]),10)
        for j, who in enumerate(LIMIT):
            score = r["scores"][who]
            x = cols[2+j]+8
            if score in (5,6):
                c.setFillColor(HexColor(MINT))
                c.rect(x-7,height-y-3,21,14,stroke=0,fill=1)
            text(x,y,score,10,"Helvetica-Bold")
        text(cols[5],y,"Training" if i<5 else "Final",9)
    rule(y+7)
    hit = lambda rows: sum(r["hits"] for r in rows)
    a, b = training[-1]["after"].values()
    y = paragraph(y+17, f'<b>{hit(training)}/15 training plays and {hit(evaluation)}/9 final plays met the target.</b> '
                  f'The same reader and clue bank with a fixed one-detail request scored {hit(baseline[:5])}/15 and {hit(baseline[5:])}/9. '
                  f'Estimated solve rates were {a[0]/sum(a):.0%} with the passage and {b[0]/sum(b):.0%} without. '
                  f'The creator froze at {training[-1]["next_details"]} detail clues per puzzle.')
    text(43,y+26,"Engineering choices and limits",17,"Times-Bold")
    y = paragraph(y+35, "I used The Indian Express archive for dated articles, Gemini Hydrogen for clue candidates "
                  "and Python backtracking for legal intersections. I rejected fine-tuning because five puzzles "
                  "provide at most 120 attempts. A simple rule makes each change easy to audit.")
    y = paragraph(y+7, "The fixed DistilBERT reader ranks permitted passages and filters candidates by crossing letters. "
                  "Unlike a person it cannot recall words outside its reading material. Earlier prototypes used "
                  "these same evaluation dates. This repeat test measures the effect of learning on this split, "
                  "not reliability for future readers or dates.")
    if y>height-55:
        raise ValueError(f"Report overflow at {y}")
    rule(height-44)
    for x, label, url in [(43,"PLAY THE THREE PUZZLES","https://radheyashetty.github.io/dubdub/"),
                          (400,"REPOSITORY AND CODE","https://github.com/radheyashetty/dubdub")]:
        text(x,height-27,label,9,"Helvetica-Bold",ACCENT)
        c.linkURL(url,(x,22,x+150,39),relative=0)
    c.showPage()
    c.save()


if __name__ == "__main__":
    render(Path("submission/Crosspress.pdf"),read(ROOT/"learning.json"),read(ROOT/"evaluation.json"),
           read(ROOT/"baseline.json"))
