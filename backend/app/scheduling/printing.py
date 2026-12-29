"""Printable, source-labelled timetable views for the *submitted* scheduling draft.

This module never writes assignments or claims an incomplete/invalid timetable
has been approved. One meeting represents one teaching contact hour.
"""
from __future__ import annotations

from collections import Counter
from io import BytesIO
from xml.sax.saxutils import escape

from .core import catalog, validate

VALID_SCOPES = ('teacher', 'cohort', 'room')


def timetable_groups(assignments: list[dict], scope: str, resource_id: str = 'all', data: dict | None = None) -> list[dict]:
    data = data if data is not None else catalog()
    if scope not in VALID_SCOPES:
        raise ValueError('Scope must be teacher, cohort, or room.')
    if scope == 'teacher':
        resources = [(row['id'], row['name']) for row in data['teachers']]
    elif scope == 'room':
        resources = [(row['id'], row['name']) for row in data['rooms']]
    else:
        resources = [(cohort, cohort) for cohort in sorted({row['cohort'] for row in data['sections']})]
    allowed = {identifier for identifier, _ in resources}
    if resource_id != 'all' and resource_id not in allowed:
        raise ValueError('Unknown resource for the selected timetable scope.')
    by_section = {row['id']: row for row in data['sections']}
    groups = []
    for identifier, name in resources:
        if resource_id != 'all' and identifier != resource_id:
            continue
        entries = []
        for meeting in assignments:
            section = by_section.get(meeting['section_id'])
            if section is None:
                continue
            if ((scope == 'teacher' and meeting['teacher_id'] == identifier) or
                (scope == 'room' and meeting['room_id'] == identifier) or
                (scope == 'cohort' and section['cohort'] == identifier)):
                entries.append((meeting, section))
        if resource_id != 'all' or entries:
            groups.append({'id': identifier, 'name': name, 'entries': entries, 'meetings': len(entries),
                           'sections': len({m['section_id'] for m, _ in entries})})
    # For an empty draft, still provide a printable empty-state page.
    if not groups and resources:
        identifier, name = resources[0]
        groups.append({'id': identifier, 'name': name, 'entries': [], 'meetings': 0, 'sections': 0})
    return groups


def printable_pdf(assignments: list[dict], scope: str, resource_id: str = 'all') -> bytes:
    """Return a landscape ReportLab PDF of one or more resource-group schedules."""
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer, PageBreak, KeepTogether

    data = catalog()
    groups = timetable_groups(assignments, scope, resource_id, data)
    audit = validate(assignments, data)
    status = 'COMPLETE — VALIDATED' if audit['complete'] else 'INVALID — RULE CONFLICTS' if not audit['valid'] else 'DRAFT — INCOMPLETE'
    teachers = {row['id']: row['name'] for row in data['teachers']}
    rooms = {row['id']: row['name'] for row in data['rooms']}
    page = landscape(A4)
    output = BytesIO()
    doc = SimpleDocTemplate(output, pagesize=page, leftMargin=13 * mm, rightMargin=13 * mm,
                            topMargin=15 * mm, bottomMargin=16 * mm,
                            title=f'DegreeForge AI — {scope.title()} Timetable',
                            author='DegreeForge AI — Developed by Minahil Noor')
    styles = getSampleStyleSheet()
    ink = colors.HexColor('#19213B')
    muted = colors.HexColor('#596583')
    styles.add(ParagraphStyle(name='DF12Title', parent=styles['Heading1'], fontSize=16,
                               leading=20, textColor=ink, spaceAfter=4))
    styles.add(ParagraphStyle(name='DF12Sub', parent=styles['Normal'], fontSize=8,
                               leading=11, textColor=muted, spaceAfter=3))
    styles.add(ParagraphStyle(name='DF12Cell', parent=styles['Normal'], fontSize=7.2,
                               leading=9.2, textColor=ink, alignment=TA_LEFT))
    styles.add(ParagraphStyle(name='DF12Header', parent=styles['Normal'], fontSize=8,
                               leading=10, textColor=ink))
    def p(value: str, style: str = 'DF12Cell'):
        return Paragraph(escape(value).replace('\n', '<br/>'), styles[style])
    def footer(canvas, document):
        canvas.saveState()
        canvas.setFillColor(muted)
        canvas.setFont('Helvetica', 7)
        width, _ = page
        canvas.drawString(13*mm, 10*mm, 'Synthetic timetable · Submitted draft · Developed by Minahil Noor')
        canvas.drawRightString(width-13*mm, 10*mm, f'Page {document.page}')
        canvas.restoreState()
    story = []
    for index, group in enumerate(groups):
        if index:
            story.append(PageBreak())
        story.append(p('DegreeForge AI  |  Weekly Teaching Timetable', 'DF12Title'))
        story.append(p(f"{scope.title()}: {group['name']}  ·  {group['meetings']} contact hours/week  ·  {group['sections']} sections", 'DF12Sub'))
        story.append(p(f"Full submitted draft status: {status}  |  {len(audit['violations'])} rule issue(s)  |  {len(audit['missing'])} meeting(s) unassigned", 'DF12Sub'))
        story.append(p('This is a printable view of the submitted schedule; it is not an official university timetable.', 'DF12Sub'))
        story.append(Spacer(1, 7))
        lookup = {(day, slot): [] for day in data['days'] for slot in data['slots']}
        for a, sec in group['entries']:
            key = (a['day'], a['slot'])
            if key in lookup:
                lookup[key].append((a, sec))
        table_rows = [[p('Time', 'DF12Header')] + [p(day, 'DF12Header') for day in data['days']]]
        for slot in data['slots']:
            row = [p(slot)]
            for day in data['days']:
                entries = sorted(lookup[(day, slot)], key=lambda item:(item[1]['course_code'], item[1]['id']))
                lines = []
                for a, sec in entries:
                    lines.append(f"{sec['short_name']} ({sec['course_code']})\n{sec['label']} · {sec['cohort']}\n{teachers.get(a['teacher_id'],a['teacher_id'])} · {rooms.get(a['room_id'],a['room_id'])}")
                row.append(p('\n────────────\n'.join(lines) if lines else '—'))
            table_rows.append(row)
        width = page[0] - 26 * mm
        timetable = Table(table_rows, colWidths=[width*.115]+[width*.177]*5, repeatRows=1, hAlign='LEFT')
        timetable.setStyle(TableStyle([
            ('BACKGROUND', (0,0),(-1,0), colors.HexColor('#EAE9FB')),
            ('ROWBACKGROUNDS',(0,1),(-1,-1), [colors.white, colors.HexColor('#F5F7FC')]),
            ('GRID',(0,0),(-1,-1),.45,colors.HexColor('#D7DCE9')),
            ('VALIGN',(0,0),(-1,-1),'TOP'),
            ('LEFTPADDING',(0,0),(-1,-1),6), ('RIGHTPADDING',(0,0),(-1,-1),6),
            ('TOPPADDING',(0,0),(-1,-1),7), ('BOTTOMPADDING',(0,0),(-1,-1),7),
        ]))
        story.append(timetable)
        if not group['entries']:
            story.append(Spacer(1, 10))
            story.append(p('No allocated meetings for this resource in the submitted draft.', 'DF12Sub'))
    if not story:
        raise ValueError('No printable resources available.')
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return output.getvalue()
