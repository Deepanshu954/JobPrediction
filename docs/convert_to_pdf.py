import re
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER, TA_LEFT

def convert_md_to_pdf(source_md, output_pdf):
    doc = SimpleDocTemplate(output_pdf, pagesize=A4,
                            rightMargin=72, leftMargin=72,
                            topMargin=72, bottomMargin=72)
    
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name='Justify', alignment=TA_JUSTIFY, fontName='Times-Roman', fontSize=12, leading=18))
    styles.add(ParagraphStyle(name='CustomTitle', alignment=TA_CENTER, fontName='Times-Bold', fontSize=24, spaceAfter=20))
    styles.add(ParagraphStyle(name='Header1', parent=styles['Heading1'], fontName='Times-Bold', fontSize=18, spaceBefore=20, spaceAfter=10))
    styles.add(ParagraphStyle(name='Header2', parent=styles['Heading2'], fontName='Times-Bold', fontSize=14, spaceBefore=15, spaceAfter=10))
    styles.add(ParagraphStyle(name='Header3', parent=styles['Heading3'], fontName='Times-Italic', fontSize=12, spaceBefore=10, spaceAfter=5))
    styles.add(ParagraphStyle(name='CustomCode', fontName='Courier', fontSize=10, backColor=colors.whitesmoke, borderPadding=5))

    story = []
    
    with open(source_md, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    # Simple Markdown Parser
    in_code_block = False
    code_block_content = []
    
    for line in lines:
        line = line.rstrip()
        
        # Code Blocks
        if line.startswith('```'):
            if in_code_block:
                # End of code block
                p = Paragraph('<br/>'.join(code_block_content), styles['CustomCode'])
                story.append(p)
                story.append(Spacer(1, 12))
                code_block_content = []
                in_code_block = False
            else:
                in_code_block = True
            continue
            
        if in_code_block:
            code_block_content.append(line.replace('<', '&lt;').replace('>', '&gt;'))
            continue

        # Headers
        if line.startswith('# '):
            story.append(Paragraph(line[2:], styles['CustomTitle']))
            story.append(Spacer(1, 12))
        elif line.startswith('## '):
            story.append(Paragraph(line[3:], styles['Header1']))
        elif line.startswith('### '):
            story.append(Paragraph(line[4:], styles['Header2']))
        elif line.startswith('#### '):
            story.append(Paragraph(line[5:], styles['Header3']))
        
        # Horizontal Rule
        elif line.startswith('---'):
            story.append(PageBreak())
            
        # Lists
        elif line.strip().startswith('* ') or line.strip().startswith('- '):
            text = line.strip()[2:]
            # Bold formatting
            text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', text)
            story.append(Paragraph(f"• {text}", styles['Justify']))
            story.append(Spacer(1, 6))
            
        # Tables (Very basic support - just skipping or printing as text for now to avoid crash)
        elif line.startswith('|'):
            # Skipping complex table parsing for this simple script
            pass
            
        # Normal Text
        elif line.strip():
            text = line
            # Bold formatting
            text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', text)
            # Italic formatting
            text = re.sub(r'\*(.*?)\*', r'<i>\1</i>', text)
            
            story.append(Paragraph(text, styles['Justify']))
            story.append(Spacer(1, 12))

    doc.build(story)
    print(f"Successfully created {output_pdf}")

if __name__ == "__main__":
    import os
    source = "docs/research_paper.md"
    output = "docs/research_paper.pdf"
    if os.path.exists(source):
        try:
            convert_md_to_pdf(source, output)
        except Exception as e:
            print(f"Error: {e}")
    else:
        print(f"Source file {source} not found.")
