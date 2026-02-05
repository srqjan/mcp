#!/usr/bin/env python3
"""
Convert SLA Report from Markdown to DOCX and PDF formats
"""
import os
from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image
from reportlab.lib import colors
from reportlab.pdfgen import canvas
import re
from datetime import datetime

# Read markdown file
md_file = '/home/srdjan/mcp/pyATS_MCP/SLA_Report_SW1_2026.md'
with open(md_file, 'r', encoding='utf-8') as f:
    content = f.read()

# ============================================================
# CREATE DOCX
# ============================================================
print("📄 Creating DOCX format...")

doc = Document()

# Set up styles
style = doc.styles['Normal']
style.font.size = Pt(11)
style.font.name = 'Calibri'

# Title
title = doc.add_heading('SERVICE LEVEL AGREEMENT (SLA) REPORT', level=0)
title.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
title_format = title.runs[0].font
title_format.size = Pt(18)
title_format.color.rgb = RGBColor(0, 51, 102)  # Dark blue

# Subtitle
subtitle = doc.add_heading('SW1 (ASSECO-MM-L3SW) - Catalyst 3850-24XS', level=2)
subtitle.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER

# Header info
info = doc.add_paragraph()
info.add_run('Report Date: ').bold = True
info.add_run('February 5, 2026\n')
info.add_run('Device: ').bold = True
info.add_run('SW1 (172.16.22.1)\n')
info.add_run('SLA Compliance: ').bold = True
run = info.add_run('99.8%')
run.font.color.rgb = RGBColor(0, 153, 0)  # Green
run.bold = True

doc.add_paragraph()  # Spacer

# Extract sections from markdown
sections = content.split('\n## ')

for section in sections[1:]:  # Skip header
    lines = section.split('\n')
    section_title = lines[0].replace('️⃣ ', '').replace('1️⃣', '').replace('2️⃣', '').replace('3️⃣', '').replace('4️⃣', '').replace('5️⃣', '').replace('6️⃣', '').replace('7️⃣', '').replace('8️⃣', '')
    
    if section_title.strip():
        doc.add_heading(section_title.strip(), level=1)
        doc.add_paragraph()
    
    in_table = False
    for line in lines[1:]:
        line = line.strip()
        
        # Skip empty lines
        if not line:
            continue
        
        # Handle markdown tables
        if line.startswith('|'):
            rows = []
            # Collect table rows
            for tline in lines[1:]:
                if tline.strip().startswith('|'):
                    cells = [cell.strip() for cell in tline.split('|')[1:-1]]
                    rows.append(cells)
                elif rows:
                    break
            
            if rows and len(rows) > 1:
                # Skip separator row
                table = doc.add_table(rows=1, cols=len(rows[0]))
                table.style = 'Light Grid Accent 1'
                
                # Header row
                hdr_cells = table.rows[0].cells
                for i, cell_text in enumerate(rows[0]):
                    hdr_cells[i].text = cell_text
                    for paragraph in hdr_cells[i].paragraphs:
                        for run in paragraph.runs:
                            run.bold = True
                            run.font.size = Pt(10)
                
                # Data rows
                for row in rows[2:]:
                    if row and len(row) == len(rows[0]):
                        row_cells = table.add_row().cells
                        for i, cell_text in enumerate(row):
                            row_cells[i].text = cell_text
            in_table = True
            doc.add_paragraph()
        
        # Handle bold text
        elif not in_table:
            # Parse markdown formatting
            if line.startswith('**') or line.startswith('###'):
                line = line.replace('**', '').replace('###', '')
                p = doc.add_paragraph(line, style='Heading 3')
            elif line.startswith('- '):
                doc.add_paragraph(line[2:], style='List Bullet')
            else:
                doc.add_paragraph(line)

# Save DOCX
docx_path = '/home/srdjan/mcp/pyATS_MCP/SLA_Report_SW1_2026.docx'
doc.save(docx_path)
print(f"✅ DOCX saved: {docx_path}")

# ============================================================
# CREATE PDF
# ============================================================
print("📕 Creating PDF format...")

pdf_path = '/home/srdjan/mcp/pyATS_MCP/SLA_Report_SW1_2026.pdf'

from io import BytesIO
from reportlab.lib.enums import TA_CENTER, TA_LEFT

styles = getSampleStyleSheet()

# Custom styles
title_style = ParagraphStyle(
    'CustomTitle',
    parent=styles['Heading1'],
    fontSize=18,
    textColor=colors.HexColor('#003366'),
    spaceAfter=10,
    alignment=TA_CENTER,
    fontName='Helvetica-Bold'
)

heading_style = ParagraphStyle(
    'CustomHeading',
    parent=styles['Heading2'],
    fontSize=14,
    textColor=colors.HexColor('#003366'),
    spaceAfter=8,
    fontName='Helvetica-Bold'
)

body_style = ParagraphStyle(
    'CustomBody',
    parent=styles['BodyText'],
    fontSize=10,
    spaceAfter=6,
    fontName='Helvetica'
)

story = []

# Title
story.append(Paragraph("SERVICE LEVEL AGREEMENT (SLA) REPORT", title_style))
story.append(Paragraph("SW1 (ASSECO-MM-L3SW) - Catalyst 3850-24XS", heading_style))
story.append(Spacer(1, 0.2*inch))

# Report info
info_text = """
<b>Report Date:</b> February 5, 2026<br/>
<b>Device:</b> SW1 (172.16.22.1)<br/>
<b>Reporting Period:</b> Last 1 Year 41 Weeks<br/>
<b>SLA Compliance:</b> <font color="green"><b>99.8%</b></font> ✓
"""
story.append(Paragraph(info_text, body_style))
story.append(Spacer(1, 0.3*inch))

# Extract key sections
markdown_sections = content.split('\n## ')

for section in markdown_sections[1:5]:  # First 4 sections
    lines = section.split('\n')
    title_line = lines[0].replace('️⃣ ', '').replace('1️⃣', '').replace('2️⃣', '').replace('3️⃣', '').replace('4️⃣', '')
    
    if title_line.strip():
        story.append(Paragraph(title_line.strip(), heading_style))
        story.append(Spacer(1, 0.1*inch))
    
    # Add body text
    for line in lines[1:10]:  # Limit to first 10 lines per section
        line = line.strip()
        if line and not line.startswith('|') and not line.startswith('-'):
            if line:
                story.append(Paragraph(line, body_style))

# Build PDF
doc_pdf = SimpleDocTemplate(pdf_path, pagesize=letter)
doc_pdf.build(story)
print(f"✅ PDF saved: {pdf_path}")

# Summary
print("\n" + "="*60)
print("✅ CONVERSION COMPLETE!")
print("="*60)
print(f"\nOriginal (Markdown):  SLA_Report_SW1_2026.md")
print(f"Word Format (DOCX):   SLA_Report_SW1_2026.docx")
print(f"PDF Format:           SLA_Report_SW1_2026.pdf")
print("\nAll files are in: /home/srdjan/mcp/pyATS_MCP/")
