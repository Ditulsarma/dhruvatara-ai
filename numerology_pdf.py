"""
ধ্ৰুৱতৰা AI - অংক জ্যোতিষ PDF জেনেৰেটৰ
Numerology PDF Report Generator: Generates stylish Assamese numerology PDF reports
using Playwright (Chromium) for perfect Assamese/Bengali text rendering.
"""

import io
import os
import json
import subprocess
import tempfile
import sys
from datetime import datetime
import base64

# ─── Colors ─────────────────────────────────────────────────────
ORANGE = '#FF6600'
DEEP_BLUE = '#1a237e'
DARK_GREY = '#333333'
LIGHT_BG = '#FFF8F0'
WHITE = '#FFFFFF'
RED = '#C62828'
GREEN = '#2E7D32'
GOLD = '#D4A017'
PURPLE = '#6A1B9A'


def _build_numerology_html(report: dict, selected_sections: list = None,
                           astrologer_profile: dict = None) -> str:
    """Build complete HTML for the numerology PDF report."""

    if selected_sections is None:
        selected_sections = ['lo_shu', 'missing', 'present', 'mulyanka', 'bhagyanka',
                             'namanka', 'name_compat', 'angel', 'pratikar', 'final']

    name = report.get('name', '')
    dob = report.get('dob', '')

    # Format DOB
    try:
        y, m, d = dob.split('-')
        dob_display = f"{d}/{m}/{y}"
    except (ValueError, IndexError):
        dob_display = dob

    html = f'''<!DOCTYPE html>
<html lang="as">
<head>
    <meta charset="UTF-8">
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+Bengali:wght@500;600;700;800;900&family=Noto+Sans+Devanagari:wght@500;600;700;800;900&display=swap');
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: 'Noto Sans Bengali', 'Noto Sans Devanagari', 'Nirmala UI', sans-serif;
            color: #0F172A; background: #FFF8EE; font-size: 11.5px; font-weight: 600;
            line-height: 1.75; padding: 0;
            -webkit-print-color-adjust: exact;
            print-color-adjust: exact;
        }}
        .cover {{
            background: linear-gradient(135deg, #0F1B66, #1E3A8A);
            color: white; padding: 38px 30px; text-align: center;
            border-radius: 0 0 28px 28px; margin-bottom: 20px;
            border-bottom: 4px solid #D84315;
        }}
        .cover h1 {{ font-size: 24px; font-weight: 900; margin-bottom: 4px; }}
        .cover .subtitle {{ font-size: 13.5px; font-weight: 700; opacity: 0.95; }}
        .cover .info {{ margin-top: 16px; font-size: 12.5px; font-weight: 700; }}
        .cover .info span {{ display: inline-block; margin: 0 12px; }}
        .section {{
            background: white; border-radius: 12px; padding: 18px 20px;
            margin: 12px 16px; box-shadow: 0 2px 8px rgba(15,23,42,0.06);
            border: 1.5px solid #D8C8B4; page-break-inside: avoid;
        }}
        .section h2 {{
            font-size: 15.5px; font-weight: 800; color: #0F1B66; margin-bottom: 10px;
            border-bottom: 2.5px solid #D84315; padding-bottom: 6px;
            display: flex; align-items: center; gap: 8px;
        }}
        .section h3 {{
            font-size: 13.5px; font-weight: 800; color: #D84315; margin: 10px 0 6px;
        }}
        .grid-table {{
            border-collapse: collapse; margin: 10px auto; width: 280px;
        }}
        .grid-table td {{
            border: 2.5px solid #0F1B66; width: 80px; height: 80px;
            text-align: center; vertical-align: middle; font-size: 28px;
            font-weight: 900; color: #0F1B66; border-radius: 4px;
        }}
        .grid-table td.empty {{ color: #64748B; font-weight: 700; font-size: 18px; }}
        .grid-table td.highlight {{ background: #FFEDD5; }}
        .number-card {{
            display: inline-block; background: #FFF8EE; border-radius: 8px;
            padding: 8px 14px; margin: 4px; border-left: 4px solid #D84315;
            border-top: 1px solid #FDBA74; border-right: 1px solid #FDBA74; border-bottom: 1px solid #FDBA74;
            font-size: 10.5px; font-weight: 600; color: #0F172A;
        }}
        .number-card .num {{ font-size: 18px; font-weight: 900; color: #D84315; }}
        .remedy-box {{
            background: #ECFDF5; border-radius: 8px; padding: 12px 16px;
            margin: 8px 0; border-left: 4px solid #14532D; border-top: 1px solid #86EFAC;
            color: #0F172A; font-weight: 600;
        }}
        .remedy-box h4 {{ color: #14532D; font-size: 12.5px; font-weight: 800; margin-bottom: 4px; }}
        .warn-box {{
            background: #FFF7ED; border-radius: 8px; padding: 12px 16px;
            margin: 8px 0; border-left: 4px solid #B71C1C; border-top: 1px solid #FDBA74;
            color: #0F172A; font-weight: 600;
        }}
        .info-row {{
            display: flex; gap: 10px; flex-wrap: wrap; margin: 8px 0;
        }}
        .info-chip {{
            background: #EFF6FF; border-radius: 20px; padding: 6px 14px;
            font-size: 10.5px; font-weight: 700; color: #0F1B66; border: 1px solid #93C5FD;
        }}
        .year-row {{
            display: flex; justify-content: space-between; padding: 6px 10px;
            border-bottom: 1px solid #E2E8F0; font-size: 10.5px; font-weight: 600; color: #0F172A;
        }}
        .year-row:nth-child(odd) {{ background: #F8FAFC; }}
        .year-num {{ font-weight: 800; color: #D84315; min-width: 50px; }}
        .footer {{
            text-align: center; padding: 16px; font-size: 9.5px; font-weight: 600;
            color: #334155; border-top: 1.5px solid #D8C8B4; margin-top: 20px;
        }}
        .astro-footer {{
            text-align: center; padding: 8px 16px; font-size: 9.5px; font-weight: 600;
            color: #1E293B;
        }}
        .astro-footer .astro-name {{ font-weight: 800; font-size: 10.5px; color: #0F1B66; }}
        .astro-footer .astro-inst {{ font-size: 10.5px; color: #D84315; font-weight: 700; }}
    </style>
</head>
<body>
<div class="cover">
    <h1>🔢 অংক জ্যোতিষ ৰিপৰ্ট</h1>
    <div class="subtitle">ধ্ৰুৱতৰা AI - Numerology Report</div>
    <div class="info">
        <span>👤 {name}</span>
        <span>📅 {dob_display}</span>
    </div>
</div>
'''

    # ─── Lo Shu Grid ───
    if 'lo_shu' in selected_sections:
        grid = report.get('lo_shu_grid', {}).get('grid', [["", "", ""], ["", "", ""], ["", "", ""]])
        html += '''
<div class="section">
    <h2>🔢 ল' চু গ্ৰীড (Lo Shu Grid)</h2>
    <table class="grid-table">
'''
        for i in range(3):
            html += '<tr>'
            for j in range(3):
                val = grid[i][j]
                has_value = val and str(val).strip() != '' and str(val) != '0'
                cls = 'highlight' if has_value else 'empty'
                display = str(val) if has_value else '—'
                html += f'<td class="{cls}">{display}</td>'
            html += '</tr>'
        html += '''
    </table>
    <p style="text-align:center;font-size:10.5px;font-weight:600;color:#334155;margin-top:6px;">ল' চু গ্ৰীড আপোনাৰ জন্ম তাৰিখৰ সংখ্যাৰ ওপৰত আধাৰিত।</p>
</div>
'''

    # ─── Missing Numbers ───
    if 'missing' in selected_sections:
        missing_analysis = report.get('missing_analysis', [])
        if missing_analysis:
            html += '<div class="section"><h2>❌ অনুপস্থিত সংখ্যা</h2>'
            for m in missing_analysis:
                html += f'''
<div class="number-card">
    <span class="num">{m['number']}</span> — {m['planet']}<br>
    {m['effect']}
</div>'''
            html += '</div>'

    # ─── Present Numbers ───
    if 'present' in selected_sections:
        present_analysis = report.get('present_analysis', [])
        if present_analysis:
            html += '<div class="section"><h2>✅ উপস্থিত সংখ্যা</h2>'
            for p in present_analysis:
                html += f'''
<div class="number-card">
    <span class="num">{p['number']}</span> ({p['count']}×) — {p['planet']}<br>
    {p['effect']}
</div>'''
            html += '</div>'

    # ─── Core Numbers ───
    if 'mulyanka' in selected_sections:
        m = report.get('mulyanka', {})
        html += f'''
<div class="section">
    <h2>🎯 মূল্যাংক (Psychic Number)</h2>
    <div class="info-row">
        <span class="info-chip">সংখ্যা: {m.get('value', '—')}</span>
        <span class="info-chip">গ্ৰহ: {m.get('planet', '—')}</span>
    </div>
    <p>{m.get('description', '')}</p>
    <p><strong>সকাৰাত্মক:</strong> {m.get('positive', '')}</p>
    <p><strong>নকাৰাত্মক:</strong> {m.get('negative', '')}</p>
</div>'''

    if 'bhagyanka' in selected_sections:
        b = report.get('bhagyanka', {})
        html += f'''
<div class="section">
    <h2>🌟 ভাগ্যাংক (Destiny Number)</h2>
    <div class="info-row">
        <span class="info-chip">সংখ্যা: {b.get('value', '—')}</span>
        <span class="info-chip">গ্ৰহ: {b.get('planet', '—')}</span>
    </div>
    <p>{b.get('description', '')}</p>
    <p><strong>সকাৰাত্মক:</strong> {b.get('positive', '')}</p>
    <p><strong>নকাৰাত্মক:</strong> {b.get('negative', '')}</p>
</div>'''

    if 'namanka' in selected_sections:
        n = report.get('namanka', {})
        html += f'''
<div class="section">
    <h2>📛 নামাংক (Name Number)</h2>
    <div class="info-row">
        <span class="info-chip">সংখ্যা: {n.get('value', '—')}</span>
        <span class="info-chip">গ্ৰহ: {n.get('planet', '—')}</span>
        <span class="info-chip">মূল যোগফল: {n.get('raw_total', '—')}</span>
    </div>
    <p>{n.get('description', '')}</p>
</div>'''

    # ─── Name Compatibility ───
    if 'name_compat' in selected_sections:
        nc = report.get('name_compatibility', {})
        compat_icon = '✅' if nc.get('compatible') else '⚠️'
        html += f'''
<div class="section">
    <h2>{compat_icon} নাম সামঞ্জস্য</h2>
    <p>স্ক'ৰ: <strong>{nc.get('score', 0)}%</strong></p>
    <p>{nc.get('description', '')}</p>
'''
        for reason in nc.get('reasons', []):
            html += f'<p>• {reason}</p>'
        if nc.get('correction'):
            html += f'<div class="warn-box"><strong>💡 নাম সংশোধনৰ পৰামৰ্শ:</strong><br>{nc["correction"]}</div>'
        html += '</div>'

    # ─── Angel Number ───
    if 'angel' in selected_sections:
        a = report.get('angel_number', {})
        html += f'''
<div class="section">
    <h2>👼 এঞ্জেল সংখ্যা</h2>
    <div class="info-row">
        <span class="info-chip" style="font-size:16px;font-weight:800;">{a.get('value', '—')}</span>
    </div>
    <p>{a.get('description', '')}</p>
</div>'''

    # ─── Varsha Phal ───
    if 'varsha_phal' in selected_sections:
        vp = report.get('detailed_varsha_phal', report.get('varsha_phal', []))
        if vp:
            html += '<div class="section"><h2>📅 বৰ্ষফল (১০ বছৰ)</h2>'
            for v in vp:
                html += f'''
<div class="year-row">
    <span class="year-num">{v['year']}</span>
    <span style="color:#1E293B;font-weight:700;">ব্যক্তিগত বৰ্ষ: {v['personal_year_number']}</span>
    <span style="flex:1;margin-left:10px;white-space:pre-line;">{v['prediction']}</span>
</div>'''
            html += '</div>'

    # ─── Lo Shu Grid Planes (8 Yogas) ───
    if 'planes' in selected_sections:
        planes = report.get('planes', [])
        if planes:
            html += '<div class="section"><h2>🧩 ল\' চু গ্ৰীডৰ ৮ যোগ (Planes)</h2>'
            for p in planes:
                status_icon = {'complete': '✅', 'partial': '🟡', 'weak': '🟠', 'missing': '❌'}.get(p.get('status_class', ''), '❌')
                html += f'''
<div style="margin-bottom:14px;padding:12px 16px;background:#F8FAFC;border:1px solid #E2E8F0;border-left:4.5px solid #0F1B66;border-radius:6px;">
    <strong style="font-size:12.5px;font-weight:800;color:#0F1B66;">{p.get('name_short', '')}</strong>
    <span style="font-size:10.5px;font-weight:700;margin-left:8px;">{status_icon} {p.get('status_text', '')}</span>
    <div style="font-size:10.5px;font-weight:700;color:#1E293B;">সংখ্যা: {' — '.join([str(n) for n in p.get('numbers', [])])}</div>
    <p style="font-size:10.5px;font-weight:600;color:#0F172A;line-height:1.6;">{p.get('description', '')}</p>'''
                if p.get('status') == 'complete':
                    html += f'''
    <p style="font-size:10.5px;font-weight:600;color:#0F172A;"><strong>✅ শুভ প্ৰভাৱ (Good Effect):</strong> {p.get('personality', '')}</p>
    <p style="font-size:10.5px;font-weight:600;color:#0F172A;"><strong>💼 উপযুক্ত পেচা:</strong> {p.get('career', '')}</p>'''
                else:
                    html += f'''
    <p style="font-size:10.5px;font-weight:600;color:#B71C1C;"><strong>⚠️ কুপ্ৰভাৱ (Bad Effect):</strong> {p.get('bad_effects', '')}</p>'''
                if p.get('partial_note'):
                    html += f'<p style="font-size:9.5px;font-weight:600;color:#334155;">{p.get("partial_note", "")}</p>'
                html += '</div>'
            html += '</div>'

    # ─── Pratikar (Remedies) ───
    if 'pratikar' in selected_sections:
        pr = report.get('pratikar', {})
        html += '<div class="section"><h2>🪬 প্ৰতিকাৰ (Remedies)</h2>'

        if pr.get('gems'):
            html += '<div class="remedy-box"><h4>💎 ৰত্ন</h4>'
            for g in pr['gems']:
                html += f'<p>• {g}</p>'
            html += '</div>'

        if pr.get('mantras'):
            html += '<div class="remedy-box"><h4>🕉️ মন্ত্ৰ</h4>'
            for m_item in pr['mantras']:
                html += f'<p>• {m_item}</p>'
            html += '</div>'

        if pr.get('rudraksha'):
            html += '<div class="remedy-box"><h4>📿 ৰুদ্ৰাক্ষ</h4>'
            for r in pr['rudraksha']:
                html += f'<p>• {r}</p>'
            html += '</div>'

        if pr.get('general'):
            html += '<div class="remedy-box"><h4>🌿 সাধাৰণ উপায়</h4>'
            for g_item in pr['general']:
                html += f'<p>• {g_item}</p>'
            html += '</div>'

        html += '</div>'

    # ─── Final Prediction ───
    if 'final' in selected_sections:
        final = report.get('final_prediction', '')
        if final:
            html += f'''
<div class="section">
    <h2>📋 চূড়ান্ত ভৱিষ্যদ্বাণী</h2>
    <p style="white-space:pre-line;">{final}</p>
</div>'''

    # ─── Footer ───
    html += '<div class="footer">ধ্ৰুৱতৰা AI | অংক জ্যোতিষ ৰিপৰ্ট | ' + datetime.now().strftime('%d/%m/%Y') + '</div>'

    # ─── Astrologer Footer ───
    if astrologer_profile:
        inst = astrologer_profile.get('institution_name', '').strip()
        astro_name = astrologer_profile.get('astrologer_name', '').strip()
        bio = astrologer_profile.get('astrologer_bio', '').strip()
        addr = astrologer_profile.get('address', '').strip()
        mob = astrologer_profile.get('mobile', '').strip()
        footer_lines = []
        if inst:
            footer_lines.append(f'<div class="astro-inst">{inst}</div>')
        if astro_name:
            footer_lines.append(f'<div class="astro-name">{astro_name}</div>')
        if bio:
            footer_lines.append(f'<div>{bio}</div>')
        if addr:
            footer_lines.append(f'<div>{addr}</div>')
        if mob:
            footer_lines.append(f'<div>📞 {mob}</div>')
        if footer_lines:
            html += '<div class="astro-footer">' + ''.join(footer_lines) + '</div>'

    html += '</body></html>'
    return html


def generate_numerology_pdf(report: dict, selected_sections: list = None,
                            astrologer_profile: dict = None) -> bytes:
    """
    Generate a stylish numerology PDF report.
    Uses Playwright subprocess for reliable PDF generation.
    """
    html = _build_numerology_html(report, selected_sections, astrologer_profile)

    # Write HTML to temp file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.html', delete=False, encoding='utf-8') as f:
        f.write(html)
        html_path = f.name

    pdf_path = html_path.replace('.html', '.pdf')

    try:
        # Use the pdf_worker.py script
        worker_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pdf_worker.py')
        result = subprocess.run(
            [sys.executable, worker_path, html_path, pdf_path],
            capture_output=True, text=True, timeout=60
        )

        if result.returncode != 0:
            raise RuntimeError(f"PDF worker failed: {result.stderr}")

        with open(pdf_path, 'rb') as f:
            pdf_bytes = f.read()

        return pdf_bytes

    finally:
        # Cleanup temp files
        try:
            os.unlink(html_path)
        except OSError:
            pass
        try:
            os.unlink(pdf_path)
        except OSError:
            pass
