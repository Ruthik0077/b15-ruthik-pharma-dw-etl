# ============================================================
# SCRIPT NAME        : generate_docs.py
#
# OBJECTIVE          : Generate STTM, star diagrams and the executed validation report.
#
# INPUT              : Model metadata and evidence/validation.json
#
# OUTPUT             : PDF files in docs/
#
# LOG OUTPUT         : logs/<script>_YYYYMMDD_HHMMSS_microseconds.log
# CREATED BY         : Ruthik
# CREATED DATE       : 2026-12-21
# MODIFIED BY        : Ruthik
# ============================================================

# ============================================================
# PSEUDOCODE
# ============================================================
#
# START
#
# 1. Read column mapping metadata.
#
# 2. Generate the STTM PDF.
#
# 3. Draw logical and physical models.
#
# 4. Render the executed validation report.
#
# END
# ============================================================


"""Generate the STTM, model diagrams and executed validation report."""
import json
import textwrap
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, A3, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfgen import canvas
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer, PageBreak, Preformatted
from model_spec import MODELS

ROOT=Path(__file__).resolve().parents[1]
DOC=ROOT/"docs"
NAVY="#173654"
TEAL="#087F8C"
LIGHT="#EAF2F5"
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name="CellText",fontName="Helvetica",fontSize=8.5,leading=11,spaceAfter=0))
styles.add(ParagraphStyle(name="SmallText",fontName="Helvetica",fontSize=9,leading=12))
styles.add(ParagraphStyle(name="DocTitle",fontName="Helvetica-Bold",fontSize=22,leading=26,textColor=colors.HexColor(NAVY),spaceAfter=12))
styles.add(ParagraphStyle(name="SectionTitle",fontName="Helvetica-Bold",fontSize=14,leading=18,textColor=colors.HexColor(TEAL),spaceAfter=8))

# ============================================================
# STEP 1: PARA
# ============================================================

def para(t,style="CellText"):
    return Paragraph(escape(str(t)),styles[style])

# ============================================================
# STEP 2: FOOTER
# ============================================================

def footer(c,doc):
    c.setFont("Helvetica",8); c.setFillColor(colors.HexColor(NAVY))
    c.drawString(30,18,"Commercial Pharma | Batch 15 case study")
    c.drawRightString(doc.pagesize[0]-30,18,str(doc.page))

# ============================================================
# STEP 3: TABLE
# ============================================================

def table(data,widths):
    t=Table([[para(x) for x in row] for row in data],colWidths=widths,repeatRows=1,hAlign="LEFT")
    t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#CFE3E9")),
      ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#F3F7F8")]),
      ("VALIGN",(0,0),(-1,-1),"TOP"),("LINEBELOW",(0,0),(-1,0),1,colors.HexColor(TEAL)),
      ("LEFTPADDING",(0,0),(-1,-1),6),("RIGHTPADDING",(0,0),(-1,-1),6),
      ("TOPPADDING",(0,0),(-1,-1),5),("BOTTOMPADDING",(0,0),(-1,-1),5)]))
    return t

# ============================================================
# STEP 4: STTM
# ============================================================

def sttm():
    doc=SimpleDocTemplate(str(DOC/"B15_Ruthik_Pharma_STTM_v1.0.pdf"),pagesize=landscape(A4),leftMargin=30,rightMargin=30,topMargin=30,bottomMargin=32)
    story=[]
    for i,(name,(grain,fields)) in enumerate(MODELS.items()):
        if i: story.append(PageBreak())
        story += [para("Source-to-target mapping","DocTitle"),para(name,"SectionTitle"),
                  para("Grain: "+grain+". All business columns are NOT NULL.","SmallText"),Spacer(1,9)]
        if name=="Dim_HCP":
            story += [para("Sources: src_hcp_master_day1 and src_hcp_master_day2. Track territory_code, tier, specialty and clinic_city for Type 2. Update other attributes in place.","SmallText"),Spacer(1,8)]
        elif name=="Dim_Product":
            story += [para("Source: src_product_master. Type 1 upsert on product_id.","SmallText"),Spacer(1,8)]
        elif name=="Fact_Rx_Sales":
            story += [para("Source: src_rx_sales.csv. Resolve product_id against Dim_Product. Reject unknown products. HCP lookups use inclusive calendar dates. Catalog prices and rebates govern calculated amounts.","SmallText"),Spacer(1,8)]
            story += [para("Source unit_price and discount_amt are reconciled against the catalog calculation. source created_date is validated and retained in the reconciliation extract; the target fact has no created_date column.","SmallText"),Spacer(1,8)]
        story.append(table([["Target column","Type / key","Source column","Transformation and business rule"]]+
          [[n,typ+(" | "+key if key else ""),src,rule] for n,typ,key,src,rule in fields],
          [120,105,145,410]))
        if name=="Dim_HCP":
            story += [Spacer(1,8),para("Watermark filter: created_date > max_created_date OR modified_date > max_modified_date. Deduplicate before filtering. The event effective timestamp is supplied by the case configuration. Baseline starts at source created_date.","SmallText")]
    doc.build(story,onFirstPage=footer,onLaterPages=footer)

# ============================================================
# STEP 5: DIAGRAM
# ============================================================

def diagram():
    size=landscape(A3)
    width,height=size
    def box(name,x,top,w,physical):
        grain,fields=MODELS[name]
        h=48+len(fields)*20
        c.setFillColor(colors.white); c.setStrokeColor(colors.HexColor("#8DAAB4"))
        c.roundRect(x,top-h,w,h,5,fill=1,stroke=1)
        c.setFillColor(colors.HexColor(NAVY)); c.rect(x,top-29,w,29,fill=1,stroke=0)
        c.setFillColor(colors.white); c.setFont("Helvetica-Bold",13); c.drawString(x+10,top-19,name)
        c.setFont("Helvetica",9); c.setFillColor(colors.HexColor(TEAL)); c.drawString(x+9,top-42,grain)
        for i,(field,typ,key,_,_) in enumerate(fields):
            y=top-59-i*20
            if i%2==0:
                c.setFillColor(colors.HexColor(LIGHT)); c.rect(x+1,y-4,w-2,20,fill=1,stroke=0)
            c.setFillColor(colors.HexColor(NAVY)); c.setFont("Helvetica",10)
            c.drawString(x+9,y,field)
            c.setFont("Helvetica",9)
            label=(typ+" " if physical else "")+(key or ("NN" if physical else ""))
            c.drawRightString(x+w-8,y,label)
    for physical in (False,True):
        label="PDM" if physical else "LDM"
        c=canvas.Canvas(str(DOC/("B15_Ruthik_Pharma_"+label+"_v1.0.pdf")),pagesize=size)
        c.setFillColor(colors.HexColor(NAVY)); c.setFont("Helvetica-Bold",24)
        c.drawString(35,height-44,"Physical data model" if physical else "Logical data model")
        c.setFont("Helvetica",12); c.setFillColor(colors.HexColor(TEAL))
        c.drawString(35,height-65,"HCP territory realignment and prescription revenue attribution")
        top=height-105
        # Draw relationship lines before boxes.
        c.setStrokeColor(colors.HexColor(TEAL)); c.setLineWidth(2)
        c.line(375,top-125,425,top-125); c.line(785,top-165,835,top-165)
        c.setFont("Helvetica",8); c.setFillColor(colors.HexColor(TEAL))
        c.drawCentredString(400,top-116,"1 : N"); c.drawCentredString(810,top-156,"N : 1")
        box("Dim_HCP",35,top,340,physical)
        box("Fact_Rx_Sales",425,top,360,physical)
        box("Dim_Product",835,top,320,physical)
        box("control_table",425,top-300,360,physical)
        c.setFillColor(colors.HexColor(NAVY)); c.setFont("Helvetica",11)
        c.drawString(35,110,"HCP: Type 2 history. Inclusive validity windows. Unknown member uses hcp_sk = -1.")
        c.drawString(35,91,"Product: Type 1 catalog. Fact: one prescription transaction per rx_id.")
        c.drawString(35,72,"Control table: operational watermark, outside the star relationships.")
        c.drawString(35,53,"PK primary key | FK foreign key | NK natural key | SK surrogate key | NN not null")
        if physical:
            c.drawString(35,34,"An invisible generated current_hcp_id column enforces one active version per HCP.")
        c.showPage()
        c.save()

# ============================================================
# STEP 6: VALIDATION
# ============================================================

def validation():
    results=json.loads((ROOT/"evidence"/"validation.json").read_text(encoding="utf8"))
    doc=SimpleDocTemplate(str(DOC/"B15_Ruthik_Pharma_ETL_TestReport_v1.0.pdf"),pagesize=landscape(A4),leftMargin=30,rightMargin=30,topMargin=30,bottomMargin=32)
    story=[]
    for i,r in enumerate(results):
        if i: story.append(PageBreak())
        story += [para(r["test"]+" | "+r["status"],"DocTitle"),para(r["objective"],"SectionTitle"),
                  para("Executed UTC: "+r["timestamp_utc"],"SmallText"),Spacer(1,8),
                  para("Expected: "+r["expected"],"SmallText"),Spacer(1,8),
                  para("SQL executed","SectionTitle")]
        sql="\n".join("\n".join(textwrap.wrap(line,105,subsequent_indent="  ")) or "" for line in r["sql"].splitlines())
        story += [Preformatted(sql,ParagraphStyle(name="SQL",fontName="Courier",fontSize=8,leading=10)),Spacer(1,8),
                  para("Actual output","SectionTitle")]
        if r["actual"]:
            usable=780
            story.append(table([r["columns"]]+r["actual"],[usable/len(r["columns"])]*len(r["columns"])))
        else: story.append(para("0 rows returned.","SmallText"))
        story += [Spacer(1,8),para("Evaluation: "+r["status"],"SmallText")]
    doc.build(story,onFirstPage=footer,onLaterPages=footer)

if __name__=="__main__":
    import sys
    sys.path.insert(0,str(ROOT/"src"))
    from logging_setup import configure_logging
    import logging
    log_file=configure_logging("generate_docs")
    try:
        sttm()
        diagram()
        validation()
        logging.info("Documentation generated")
    except Exception:
        logging.exception("Documentation generation failed")
        raise
    finally:
        print("Log file:",log_file)
