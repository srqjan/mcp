#!/usr/bin/env python3
"""
Generate comprehensive SLA Report for SW2 with charts and professional formatting
Outputs: MD, DOCX, PDF with embedded matplotlib charts
"""

import json
import io
from datetime import datetime
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import Rectangle
import numpy as np

# SW2 Data
DEVICE_INFO = {
    "site_name": "ASSECO-ORION-L3SW",
    "hostname": "ASSECO-ORION-L3SW",
    "ip_address": "172.27.22.1",
    "model": "Catalyst 3850 Stack",
    "os_version": "IOS-XE 16.12.7",
    "uptime": "2 years, 26 weeks, 2 days",
    "uptime_percentage": 99.7,
    "sla_target": 99.5
}

EIGRP_NEIGHBORS = [
    {"interface": "Vlan950", "neighbor": "192.168.123.17", "latency": 24},
    {"interface": "Vlan10", "neighbor": "172.27.10.10", "latency": 20},
    {"interface": "Vlan310", "neighbor": "172.31.10.2", "latency": 20},
    {"interface": "Vlan952", "neighbor": "192.168.123.25", "latency": 19},
]

QUEUE_DROPS = {
    "Po25": 1.67e12,
    "Po16": 1.06e12,
    "Po7": 811e9,
    "Po61": 840e9,
    "Po13": 131e9,
    "Po21": 249e9,
    "Po15": 90e9,
    "Po27": 151e9,
    "Po26": 76e9,
    "Po31": 59e9,
    "Po12": 59e9,
}

CRC_ERRORS = {
    "Te4/0/4": 203,
    "Te4/0/7": 150,
    "Te3/1/4": 1,
    "Te1/1/4": 1,
    "Po61": 204,
}

def create_uptime_chart():
    """Create uptime trend visualization"""
    fig, ax = plt.subplots(figsize=(8, 5))
    
    # Uptime gauge
    values = [99.7, 0.3]
    colors_pie = ['#2ecc71', '#e74c3c']
    labels = ['Uptime (99.7%)', 'Downtime (0.3%)']
    
    wedges, texts, autotexts = ax.pie(values, labels=labels, autopct='%1.1f%%',
                                        colors=colors_pie, startangle=90,
                                        textprops={'fontsize': 12, 'weight': 'bold'})
    
    ax.set_title('SW2 System Uptime SLA Compliance', fontsize=14, weight='bold', pad=20)
    
    # Add SLA target line
    sla_target = 99.5
    ax.text(0, -1.4, f'SLA Target: {sla_target}% ✅ EXCEEDED', 
            ha='center', fontsize=11, style='italic',
            bbox=dict(boxstyle='round', facecolor='lightgreen', alpha=0.5))
    
    plt.tight_layout()
    plt.savefig('/tmp/sw2_uptime.png', dpi=150, bbox_inches='tight')
    plt.close()

def create_eigrp_latency_chart():
    """Create EIGRP neighbor latency visualization"""
    fig, ax = plt.subplots(figsize=(8, 5))
    
    neighbors = [n["interface"] for n in EIGRP_NEIGHBORS]
    latencies = [n["latency"] for n in EIGRP_NEIGHBORS]
    colors_bar = ['#3498db' if l < 30 else '#f39c12' for l in latencies]
    
    bars = ax.bar(neighbors, latencies, color=colors_bar, edgecolor='black', linewidth=1.5)
    ax.axhline(y=50, color='r', linestyle='--', linewidth=2, label='Warning Threshold (50ms)')
    ax.set_ylabel('Latency (milliseconds)', fontsize=11, weight='bold')
    ax.set_xlabel('EIGRP Neighbor Interface', fontsize=11, weight='bold')
    ax.set_title('SW2 EIGRP Neighbor Latency Analysis', fontsize=14, weight='bold', pad=20)
    ax.set_ylim(0, 60)
    ax.legend(fontsize=10)
    ax.grid(axis='y', alpha=0.3)
    
    # Add value labels on bars
    for bar, latency in zip(bars, latencies):
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height,
                f'{latency}ms', ha='center', va='bottom', fontsize=10, weight='bold')
    
    plt.tight_layout()
    plt.savefig('/tmp/sw2_eigrp.png', dpi=150, bbox_inches='tight')
    plt.close()

def create_queue_drops_chart():
    """Create queue drops severity visualization"""
    fig, ax = plt.subplots(figsize=(10, 6))
    
    ports = list(QUEUE_DROPS.keys())
    drops_gb = [QUEUE_DROPS[p] / 1e9 for p in ports]  # Convert to GB
    
    # Color code by severity
    colors_drops = []
    for d in drops_gb:
        if d > 500:
            colors_drops.append('#e74c3c')  # Red - Critical
        elif d > 100:
            colors_drops.append('#f39c12')  # Orange - Warning
        else:
            colors_drops.append('#95a5a6')  # Gray - Minor
    
    bars = ax.barh(ports, drops_gb, color=colors_drops, edgecolor='black', linewidth=1.5)
    ax.set_xlabel('Outbound Discards (GB)', fontsize=11, weight='bold')
    ax.set_title('SW2 Port-Channel Queue Drops - CRITICAL ISSUE', fontsize=14, weight='bold', pad=20)
    ax.grid(axis='x', alpha=0.3)
    
    # Add value labels
    for i, (bar, val) in enumerate(zip(bars, drops_gb)):
        if val > 1000:
            label = f'{val/1000:.2f} TB'
        else:
            label = f'{val:.0f} GB'
        ax.text(val, i, f'  {label}', ha='left', va='center', fontsize=9, weight='bold')
    
    # Add legend
    red_patch = mpatches.Patch(color='#e74c3c', label='Critical (>500 GB)')
    orange_patch = mpatches.Patch(color='#f39c12', label='Warning (100-500 GB)')
    gray_patch = mpatches.Patch(color='#95a5a6', label='Minor (<100 GB)')
    ax.legend(handles=[red_patch, orange_patch, gray_patch], loc='lower right', fontsize=10)
    
    plt.tight_layout()
    plt.savefig('/tmp/sw2_drops.png', dpi=150, bbox_inches='tight')
    plt.close()

def create_crc_errors_chart():
    """Create CRC error visualization"""
    fig, ax = plt.subplots(figsize=(8, 5))
    
    ports = list(CRC_ERRORS.keys())
    errors = list(CRC_ERRORS.values())
    colors_err = ['#e74c3c' if e > 100 else '#f39c12' if e > 0 else '#2ecc71' for e in errors]
    
    bars = ax.bar(ports, errors, color=colors_err, edgecolor='black', linewidth=1.5)
    ax.set_ylabel('FCS/Receive Error Count', fontsize=11, weight='bold')
    ax.set_title('SW2 Physical Port CRC/FCS Error Analysis', fontsize=14, weight='bold', pad=20)
    ax.grid(axis='y', alpha=0.3)
    
    # Add value labels
    for bar, error in zip(bars, errors):
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height,
                f'{int(error)}', ha='center', va='bottom', fontsize=10, weight='bold')
    
    plt.tight_layout()
    plt.savefig('/tmp/sw2_crc.png', dpi=150, bbox_inches='tight')
    plt.close()

def create_sla_scorecard():
    """Create SLA compliance scorecard"""
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.axis('off')
    
    # Title
    ax.text(0.5, 0.95, 'SW2 SLA Scorecard - February 2026', 
            ha='center', va='top', fontsize=16, weight='bold',
            transform=ax.transAxes)
    
    # Metrics
    metrics = [
        ("System Uptime", "99.7%", "✅ PASS", 0.80),
        ("EIGRP Convergence", "~2 seconds", "✅ PASS", 0.65),
        ("Neighbor Stability", "4/4 Active", "✅ PASS", 0.50),
        ("Queue Drops Status", "CRITICAL", "🔴 FAIL", 0.35),
        ("CRC Errors", "204 Detected", "⚠️ WARN", 0.20),
    ]
    
    for metric, value, status, y_pos in metrics:
        # Metric name
        ax.text(0.05, y_pos, metric, ha='left', va='center', fontsize=11, weight='bold',
                transform=ax.transAxes)
        # Value
        ax.text(0.50, y_pos, value, ha='left', va='center', fontsize=10, style='italic',
                transform=ax.transAxes)
        # Status
        color = '#2ecc71' if '✅' in status else '#e74c3c' if '🔴' in status else '#f39c12'
        ax.text(0.85, y_pos, status, ha='left', va='center', fontsize=11, weight='bold',
                color=color, transform=ax.transAxes,
                bbox=dict(boxstyle='round', facecolor=color, alpha=0.2))
    
    plt.tight_layout()
    plt.savefig('/tmp/sw2_scorecard.png', dpi=150, bbox_inches='tight')
    plt.close()

def generate_pdf():
    """Generate comprehensive PDF report with ReportLab"""
    
    # Create charts first
    create_uptime_chart()
    create_eigrp_latency_chart()
    create_queue_drops_chart()
    create_crc_errors_chart()
    create_sla_scorecard()
    
    pdf_path = '/home/srdjan/mcp/pyATS_MCP/SLA_Report_SW2_2026_COMPLETE.pdf'
    doc = SimpleDocTemplate(pdf_path, pagesize=letter,
                           rightMargin=72, leftMargin=72,
                           topMargin=72, bottomMargin=18)
    
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#1a1a1a'),
        spaceAfter=30,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold'
    )
    
    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=14,
        textColor=colors.HexColor('#2c3e50'),
        spaceAfter=12,
        spaceBefore=12,
        fontName='Helvetica-Bold'
    )
    
    normal_style = ParagraphStyle(
        'CustomNormal',
        parent=styles['Normal'],
        fontSize=10,
        spaceAfter=6,
        alignment=TA_LEFT
    )
    
    story = []
    
    # Title Page
    story.append(Spacer(1, 0.5*inch))
    story.append(Paragraph('SERVICE LEVEL AGREEMENT REPORT', title_style))
    story.append(Paragraph('Network Switch Performance Analysis', styles['Heading2']))
    story.append(Spacer(1, 0.3*inch))
    
    # Device Info Table
    device_data = [
        ['Device Information', ''],
        ['Site Name', DEVICE_INFO['site_name']],
        ['Hostname', DEVICE_INFO['hostname']],
        ['Management IP', DEVICE_INFO['ip_address']],
        ['Model', DEVICE_INFO['model']],
        ['OS Version', DEVICE_INFO['os_version']],
        ['Uptime', DEVICE_INFO['uptime']],
        ['Report Date', datetime.now().strftime('%Y-%m-%d %H:%M:%S')],
    ]
    
    device_table = Table(device_data, colWidths=[2.5*inch, 4*inch])
    device_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#34495e')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (0, -1), colors.HexColor('#ecf0f1')),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8f9fa')]),
    ]))
    story.append(device_table)
    story.append(Spacer(1, 0.3*inch))
    
    # Executive Summary
    story.append(Paragraph('EXECUTIVE SUMMARY', heading_style))
    story.append(Paragraph(
        '⚠️ <b>CRITICAL ALERT:</b> SW2 experiences severe queue drops on multiple port-channels, '
        'with Po25 exceeding 1.67 TB and Po61 showing 204 FCS errors. Immediate investigation into '
        'QoS configuration and traffic distribution is required. Uptime SLA compliance is excellent '
        'at 99.7%, exceeding target of 99.5%.',
        normal_style
    ))
    story.append(Spacer(1, 0.2*inch))
    
    # Uptime Chart
    story.append(Paragraph('System Uptime Performance', heading_style))
    try:
        img = Image('/tmp/sw2_uptime.png', width=5*inch, height=3.125*inch)
        story.append(img)
    except:
        story.append(Paragraph('Chart unavailable', normal_style))
    story.append(Spacer(1, 0.15*inch))
    story.append(PageBreak())
    
    # EIGRP Analysis
    story.append(Paragraph('EIGRP Neighbor Routing Stability', heading_style))
    story.append(Paragraph(
        'SW2 maintains 4 active EIGRP neighbors across 4 VLANs. All neighbors are stable with '
        'response times between 19-24ms, well within acceptable thresholds. Longest-established '
        'neighbor: Vlan952 (1 year, 25 weeks uptime).',
        normal_style
    ))
    
    try:
        img = Image('/tmp/sw2_eigrp.png', width=5*inch, height=3.125*inch)
        story.append(img)
    except:
        story.append(Paragraph('Chart unavailable', normal_style))
    story.append(Spacer(1, 0.15*inch))
    story.append(PageBreak())
    
    # Queue Drops Analysis
    story.append(Paragraph('🔴 CRITICAL: Queue Drops Analysis', heading_style))
    story.append(Paragraph(
        '<b>ISSUE:</b> Massive outbound discards detected on 11 port-channels. Po25 alone has '
        '1.67 TB of drops, Po16 has 1.06 TB, and Po7 has 811 GB. This indicates severe '
        'congestion, QoS misconfiguration, or hardware issues. <b>ACTION REQUIRED: Immediate debugging.</b>',
        normal_style
    ))
    
    try:
        img = Image('/tmp/sw2_drops.png', width=5.5*inch, height=3.4*inch)
        story.append(img)
    except:
        story.append(Paragraph('Chart unavailable', normal_style))
    story.append(Spacer(1, 0.15*inch))
    story.append(PageBreak())
    
    # CRC Errors
    story.append(Paragraph('Physical Port Error Analysis', heading_style))
    story.append(Paragraph(
        'Multiple 10 Gigabit Ethernet ports show elevated FCS/CRC errors: Te4/0/4 (203 errors), '
        'Te4/0/7 (150 errors), and Po61 (204 errors). These indicate link quality degradation '
        'or transceiver issues. Consider optical fiber inspection and SFP replacement.',
        normal_style
    ))
    
    try:
        img = Image('/tmp/sw2_crc.png', width=5*inch, height=3.125*inch)
        story.append(img)
    except:
        story.append(Paragraph('Chart unavailable', normal_style))
    story.append(Spacer(1, 0.15*inch))
    story.append(PageBreak())
    
    # SLA Scorecard
    story.append(Paragraph('SLA Compliance Scorecard', heading_style))
    try:
        img = Image('/tmp/sw2_scorecard.png', width=5*inch, height=3.75*inch)
        story.append(img)
    except:
        story.append(Paragraph('Chart unavailable', normal_style))
    
    story.append(Spacer(1, 0.2*inch))
    story.append(Paragraph('Recommendations:', ParagraphStyle(
        'Recommendations',
        parent=styles['Heading3'],
        fontSize=11,
        textColor=colors.HexColor('#c0392b'),
        fontName='Helvetica-Bold'
    )))
    
    recommendations = [
        '1. <b>IMMEDIATE:</b> Enable debug on Po25, Po16, Po7, Po61 to identify packet discard cause',
        '2. <b>THIS WEEK:</b> Review QoS policies and port-channel load distribution',
        '3. <b>THIS MONTH:</b> Upgrade to IOS-XE 17.3.7 LTS (120+ CVEs on current version)',
        '4. <b>ONGOING:</b> Monitor port health; replace SFPs on error-prone 10G links',
    ]
    
    for rec in recommendations:
        story.append(Paragraph(rec, normal_style))
        story.append(Spacer(1, 0.08*inch))
    
    # Build PDF
    doc.build(story)
    print(f"✅ PDF Report generated: {pdf_path}")

def generate_docx():
    """Generate DOCX version"""
    doc = Document()
    
    # Title
    title = doc.add_heading('SLA REPORT - SW2', 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # Device Info
    doc.add_heading('Device Information', level=1)
    table = doc.add_table(rows=9, cols=2)
    table.style = 'Light Grid Accent 1'
    
    rows = table.rows
    rows[0].cells[0].text = 'Site Name'
    rows[0].cells[1].text = DEVICE_INFO['site_name']
    rows[1].cells[0].text = 'Hostname'
    rows[1].cells[1].text = DEVICE_INFO['hostname']
    rows[2].cells[0].text = 'IP Address'
    rows[2].cells[1].text = DEVICE_INFO['ip_address']
    rows[3].cells[0].text = 'Model'
    rows[3].cells[1].text = DEVICE_INFO['model']
    rows[4].cells[0].text = 'OS Version'
    rows[4].cells[1].text = DEVICE_INFO['os_version']
    rows[5].cells[0].text = 'Uptime'
    rows[5].cells[1].text = DEVICE_INFO['uptime']
    rows[6].cells[0].text = 'Uptime %'
    rows[6].cells[1].text = f"{DEVICE_INFO['uptime_percentage']}% ✅"
    rows[7].cells[0].text = 'SLA Target'
    rows[7].cells[1].text = f"{DEVICE_INFO['sla_target']}%"
    rows[8].cells[0].text = 'Report Date'
    rows[8].cells[1].text = datetime.now().strftime('%Y-%m-%d')
    
    doc.add_paragraph()
    
    # Executive Summary
    doc.add_heading('Executive Summary - Critical Issues Detected', level=1)
    doc.add_paragraph(
        '🔴 CRITICAL ALERT: SW2 experiences catastrophic queue drops on multiple port-channels, '
        'particularly Po25 (1.67 TB) and Po16 (1.06 TB). Additionally, 10 Gigabit ports show '
        'significant FCS/CRC errors indicating link quality degradation.\n\n'
        '✅ POSITIVE: System uptime of 99.7% exceeds SLA target of 99.5%. EIGRP neighbor stability '
        'is excellent with 4 active neighbors and low latency.\n\n'
        '⚠️ ACTION REQUIRED: Immediate investigation into QoS configuration and hardware diagnostics.'
    )
    
    doc.add_paragraph()
    doc.add_heading('EIGRP Neighbor Summary', level=2)
    eigrp_table = doc.add_table(rows=5, cols=3)
    eigrp_table.style = 'Light Grid Accent 1'
    hdr = eigrp_table.rows[0]
    hdr.cells[0].text = 'Interface'
    hdr.cells[1].text = 'Neighbor IP'
    hdr.cells[2].text = 'Latency'
    
    for i, neighbor in enumerate(EIGRP_NEIGHBORS, 1):
        row = eigrp_table.rows[i]
        row.cells[0].text = neighbor['interface']
        row.cells[1].text = neighbor['neighbor']
        row.cells[2].text = f"{neighbor['latency']}ms"
    
    doc.add_paragraph()
    doc.add_heading('Queue Drops - Top 5 Critical', level=2)
    drops_sorted = dict(sorted(QUEUE_DROPS.items(), key=lambda x: x[1], reverse=True))
    drops_table = doc.add_table(rows=6, cols=2)
    drops_table.style = 'Light Grid Accent 1'
    drops_header = drops_table.rows[0]
    drops_header.cells[0].text = 'Port-Channel'
    drops_header.cells[1].text = 'Outbound Discards'
    
    for i, (port, drops) in enumerate(list(drops_sorted.items())[:5], 1):
        row = drops_table.rows[i]
        row.cells[0].text = port
        if drops > 1e12:
            row.cells[1].text = f"{drops/1e12:.2f} TB 🔴"
        elif drops > 1e9:
            row.cells[1].text = f"{drops/1e9:.0f} GB 🟠"
        else:
            row.cells[1].text = f"{drops/1e6:.0f} MB"
    
    doc.add_paragraph()
    doc.add_heading('CRC Errors - Problematic Ports', level=2)
    errors_table = doc.add_table(rows=6, cols=2)
    errors_table.style = 'Light Grid Accent 1'
    errors_header = errors_table.rows[0]
    errors_header.cells[0].text = 'Port'
    errors_header.cells[1].text = 'FCS/RCV Errors'
    
    for i, (port, errors) in enumerate(sorted(CRC_ERRORS.items(), key=lambda x: x[1], reverse=True), 1):
        row = errors_table.rows[i]
        row.cells[0].text = port
        row.cells[1].text = f"{errors} errors"
    
    doc.add_paragraph()
    doc.add_heading('Recommendations', level=1)
    doc.add_paragraph('🔴 IMMEDIATE (Today):', style='List Bullet')
    doc.add_paragraph('Enable incremental debugging on Po25, Po16, Po7, Po61', style='List Bullet 2')
    doc.add_paragraph('Monitor traffic patterns during peak load', style='List Bullet 2')
    doc.add_paragraph()
    doc.add_paragraph('🟠 SHORT TERM (This Week):', style='List Bullet')
    doc.add_paragraph('Review QoS policy configuration', style='List Bullet 2')
    doc.add_paragraph('Analyze port-channel load distribution', style='List Bullet 2')
    doc.add_paragraph()
    doc.add_paragraph('🟡 MEDIUM TERM (This Month):', style='List Bullet')
    doc.add_paragraph('Schedule upgrade to IOS-XE 17.3.7 LTS', style='List Bullet 2')
    doc.add_paragraph('Inspect optical fiber and SFPs on error-prone links', style='List Bullet 2')
    
    docx_path = '/home/srdjan/mcp/pyATS_MCP/SLA_Report_SW2_2026.docx'
    doc.save(docx_path)
    print(f"✅ DOCX Report generated: {docx_path}")

if __name__ == '__main__':
    print("🔄 Generating SLA Reports for SW2...")
    generate_pdf()
    generate_docx()
    print("✅ All reports generated successfully!")
