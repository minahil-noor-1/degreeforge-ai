"""Read-only reporting endpoints; no mutations or credentials in exports."""
from __future__ import annotations

import csv
from io import BytesIO, StringIO
from xml.sax.saxutils import escape

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from .core import ReportSourceNotFound, build_report

router = APIRouter(prefix='/api/reports', tags=['Insights & Reports — Synthetic'])


def _report(academic_version: str | None, faculty_version: str | None) -> dict:
    try:
        return build_report(academic_version=academic_version, faculty_version=faculty_version)
    except ReportSourceNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get('/overview')
def report_overview(academic_version: str | None = None, faculty_version: str | None = None):
    return _report(academic_version, faculty_version)


def _csv_safe(value: object) -> str:
    # Prevent CSV formula injection when viewed in Excel/other spreadsheet tools.
    text = str(value if value is not None else '')
    if text.lstrip().startswith(('=', '+', '-', '@', '\t', '\r', '\n')):
        return "'" + text
    return text


def _csv_bytes(rows: list[list[object]]) -> bytes:
    stream = StringIO(newline='')
    writer = csv.writer(stream, lineterminator='\r\n')
    writer.writerows([[_csv_safe(v) for v in row] for row in rows])
    return ('\ufeff' + stream.getvalue()).encode('utf-8')


@router.get('/export/csv')
def export_csv(kind: str = 'faculty', academic_version: str | None = None, faculty_version: str | None = None):
    if kind not in ('faculty','student','rooms','conflicts'):
        raise HTTPException(status_code=422, detail='Use faculty, student, rooms, or conflicts')
    r = _report(academic_version, faculty_version)
    if kind == 'faculty':
        rows = [['Instructor', 'ID', 'Hours/week', 'Maximum hours', 'Load %', 'Preferred-meeting match %', 'Explicit preferences', 'Source', 'Validation status']]
        for t in r['faculty']['teachers']:
            rows.append([t['name'], t['id'], t['hours'], t['capacity'], t['utilization_percentage'],
                         t['preference_match_percentage'], t['has_explicit_preferences'], r['faculty']['source']['name'], r['faculty']['status']])
    elif kind == 'rooms':
        rows = [['Room', 'Type', 'Capacity', 'Occupied slots', 'Available slots', 'Utilization %', 'Source', 'Validation status']]
        for room in r['faculty']['rooms']:
            rows.append([room['name'], room['type'], room['capacity'], room['occupied_slots'],
                         room['available_slots'], room['utilization_percentage'], r['faculty']['source']['name'], r['faculty']['status']])
    elif kind == 'conflicts':
        rows = [['Rule', 'Section', 'Meeting', 'Issue', 'Source', 'Validation status']]
        for issue in r['faculty']['conflicts']:
            rows.append([issue['code'], issue['section_id'], issue['occurrence'], issue['message'], r['faculty']['source']['name'], r['faculty']['status']])
        if not r['faculty']['conflicts']:
            rows.append(['', '', '', 'No hard-rule violations detected', r['faculty']['source']['name'], r['faculty']['status']])
    else:
        rows = [['Semester', 'Course', 'Course name', 'Credits', 'Plan validation', 'Plan complete', 'Source', 'Validation status']]
        for term in r['academic']['semester_details']:
            for course in term['courses']:
                rows.append([term['label'], course['code'], course['name'], course['credits'],
                             r['academic']['valid'], r['academic']['complete'], r['academic']['source']['name'], r['academic']['status']])
    content = _csv_bytes(rows)
    return Response(content=content, media_type='text/csv; charset=utf-8',
                    headers={'Content-Disposition': f'attachment; filename="DegreeForge_{kind}_report.csv"',
                             'Cache-Control': 'no-store'})


def _render_pdf(report: dict) -> bytes:
    # ReportLab is an explicit backend dependency. Build a report from validated source data.
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
    from reportlab.graphics.shapes import Drawing, Rect, String

    buff = BytesIO()
    paper = landscape(A4)
    doc = SimpleDocTemplate(buff, pagesize=paper, leftMargin=16*mm, rightMargin=16*mm,
                            topMargin=17*mm, bottomMargin=15*mm, title='DegreeForge AI Academic Operations Report',
                            author='DegreeForge AI — Developed by Minahil Noor')
    styles = getSampleStyleSheet()
    ink = colors.HexColor('#18213B'); muted = colors.HexColor('#56647E')
    styles.add(ParagraphStyle(name='DFTitle', parent=styles['Title'], fontSize=21, leading=26,
                               textColor=ink, alignment=TA_LEFT, spaceAfter=13))
    styles.add(ParagraphStyle(name='DFHeading', parent=styles['Heading2'], fontSize=12, leading=16,
                               textColor=ink, spaceBefore=13, spaceAfter=6))
    styles.add(ParagraphStyle(name='DFSmall', parent=styles['Normal'], fontSize=8, leading=11, textColor=muted))
    styles.add(ParagraphStyle(name='DFCell', parent=styles['Normal'], fontSize=7.2, leading=9, textColor=ink))
    story = []
    def P(value: object, style='DFCell'):
        return Paragraph(escape(str(value if value is not None else '—')), styles[style])
    def H(value: str):
        story.append(P(value, 'DFHeading'))
    def table(headers: list[str], rows: list[list[object]], widths: list[float] | None = None):
        available = paper[0] - 32*mm
        column_widths = [available/len(headers)]*len(headers) if widths is None else [available*w for w in widths]
        body = [[P(item) for item in headers]] + [[P(item) for item in row] for row in rows]
        t = Table(body, colWidths=column_widths, repeatRows=1, hAlign='LEFT')
        t.setStyle(TableStyle([
            ('BACKGROUND',(0,0),(-1,0),colors.HexColor('#ECECFF')),
            ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white, colors.HexColor('#F6F8FD')]),
            ('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),3.5),
            ('BOTTOMPADDING',(0,0),(-1,-1),3.5),('LEFTPADDING',(0,0),(-1,-1),7),
            ('LINEBELOW',(0,0),(-1,0),0.7,colors.HexColor('#CBD0E6'))]))
        story.append(t)
    def footer(canvas, document):
        canvas.saveState()
        w, _ = paper
        canvas.setStrokeColor(colors.HexColor('#D7DCE9'))
        canvas.line(16*mm, 12*mm, w-16*mm, 12*mm)
        canvas.setFont('Helvetica',7.5);canvas.setFillColor(muted)
        canvas.drawString(16*mm, 8.6*mm,'Synthetic data · Not an official university record · Developed by Minahil Noor')
        canvas.drawRightString(w-16*mm, 8.6*mm, f'Page {document.page}')
        canvas.restoreState()
    story.append(P('DegreeForge AI — Academic Operations Report', 'DFTitle'))
    story.append(P('Generated (UTC): ' + report['generated_at_utc'] + '  |  All records: synthetic demonstration data', 'DFSmall'))
    story.append(Spacer(1,7))
    a=report['academic']; f=report['faculty']
    H('Report sources and integrity')
    table(['Academic plan', 'Faculty schedule', 'Academic status', 'Faculty status'],
          [[a['source']['name'], f['source']['name'], a['status'], f['status']]], [.25,.25,.25,.25])
    story.append(Spacer(1,9))
    H('Academic progression')
    table(['Earned / required', 'Remaining credits', 'Pending courses', 'Retakes', 'Final scheduled term'],
          [[f"{a['credits_earned']} / {a['credits_required']}", a['credits_remaining'], a['courses_remaining'],
            a['courses_to_retake'], a['last_scheduled_term']]], [.2]*5)
    H('Semester credit distribution')
    table(['Semester','Credits','Courses'], [[t['label'],t['credits'],t['courses']] for t in a['term_loads']], [.45,.27,.28])
    # Semester credit-load bars are scaled to selected academic data.
    loads=a['term_loads']
    if loads:
        H('Credit-load visualization')
        drawing=Drawing(720,104)
        ceiling=max(1,max(x['credits'] for x in loads))
        step=min(78,700/max(1,len(loads)))
        for idx,term in enumerate(loads):
            x=17+idx*step
            height=max(1,round(65*term['credits']/ceiling))
            drawing.add(Rect(x,24,step*.65,height,fillColor=colors.HexColor('#8880D9'),strokeColor=None))
            drawing.add(String(x,11,f"S{term['term']}",fontSize=8,fillColor=muted))
            drawing.add(String(x,90,f"{term['credits']} CH",fontSize=7,fillColor=ink))
        story.append(drawing)
    story.append(PageBreak())
    H('Faculty scheduling overview')
    table(['Allocated / required', 'Hard violations', 'Contact hours/week', 'Room utilization', 'Preferred-meeting match'],
          [[f"{f['scheduled_meetings']} / {f['required_meetings']}", f['hard_violations'], f['weekly_contact_hours'],
            f"{f['room_utilization_percentage']}%" if f['room_utilization_percentage'] is not None else 'N/A',
            f"{f['preference_match_percentage']}%" if f['preference_match_percentage'] is not None else 'Not evaluated']], [.2]*5)
    story.append(P('Utilization = distinct occupied available room-slots / available room-slots. '
                   'Preference score covers only instructors with explicitly configured preferences.','DFSmall'))
    H('Instructor workload')
    table(['Instructor', 'Hours', 'Limit', 'Load %', 'Preferences match %', 'Missed subject / day / time'],
          [[t['name'],t['hours'],t['capacity'],t['utilization_percentage'],
            (f"{t['preference_match_percentage']}%" if t['has_explicit_preferences'] and t['preference_match_percentage'] is not None else 'Not set'),
            f"{t['subject_misses']} / {t['day_misses']} / {t['time_misses']}"] for t in f['teachers']],
          [.30,.10,.10,.13,.17,.20])
    story.append(PageBreak())
    H('Room utilization')
    table(['Room', 'Type', 'Seats', 'Occupied / available slots', 'Utilization %'],
          [[r['name'],r['type'],r['capacity'],f"{r['occupied_slots']} / {r['available_slots']}",
            f"{r['utilization_percentage']}%" if r['utilization_percentage'] is not None else 'N/A']
           for r in f['rooms']], [.29,.16,.12,.26,.17])
    # Distinct occupied room slots / room availability per selected source.
    H('Room availability visualization')
    drawing=Drawing(720,82)
    for idx,room in enumerate(f['rooms'][:12]):
        x=12+idx*58
        value=room['utilization_percentage'] or 0
        drawing.add(Rect(x,18,30,max(1,round(46*value/100)),fillColor=colors.HexColor('#77A7D9'),strokeColor=None))
        drawing.add(String(x,5,room['id'],fontSize=7,fillColor=muted))
    story.append(drawing)
    H('Scheduling problems')
    if f['conflicts']:
        table(['Rule', 'Course section', 'Issue'],
              [[v['code'], v['section_id'], v['message']] for v in f['conflicts'][:50]], [.18,.20,.62])
        if len(f['conflicts'])>50:
            story.append(P(f"Showing 50 of {len(f['conflicts'])} violations; use the CSV for full details.",'DFSmall'))
    else:
        story.append(P('No hard-rule violations detected in the selected allocation.','DFSmall'))
    story.append(Spacer(1,8))
    story.append(P('Completeness: academic ' + ('complete' if a['complete'] else 'incomplete') +
                   '; faculty ' + ('complete' if f['complete'] else 'incomplete') +
                   '. Reports are read-only snapshots of the selected current source.','DFSmall'))
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buff.getvalue()


@router.get('/export/pdf')
def export_pdf(academic_version: str | None = None, faculty_version: str | None = None):
    report = _report(academic_version, faculty_version)
    try:
        pdf = _render_pdf(report)
    except ImportError as exc:
        raise HTTPException(status_code=503, detail='ReportLab not installed. Install backend requirements.') from exc
    return Response(content=pdf, media_type='application/pdf',
                    headers={'Content-Disposition':'attachment; filename="DegreeForge_Academic_Operations.pdf"',
                             'Cache-Control': 'no-store'})
