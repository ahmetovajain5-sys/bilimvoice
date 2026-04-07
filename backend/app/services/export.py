import io
import os
import markdown
from xhtml2pdf import pisa
from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

def markdown_to_html(text):
    if not text:
        return ""
    return markdown.markdown(text)

def generate_lecture_pdf(lecture):
    """
    Generates a PDF file for the given lecture.
    Returns a BytesIO object containing the PDF data.
    """
    buffer = io.BytesIO()
    
    # Get absolute path to the font
    current_dir = os.path.dirname(os.path.abspath(__file__))
    font_path = os.path.join(os.path.dirname(current_dir), "static", "fonts", "DejaVuSans.ttf")
    
    # Prepare HTML content
    html_content = f"""
    <html>
    <head>
        <style>
            @font-face {{
                font-family: 'DejaVuSans';
                src: url('{font_path}');
            }}
            @page {{
                size: A4;
                margin: 2cm;
            }}
            body {{
                font-family: 'DejaVuSans', sans-serif;
                font-size: 12pt;
                line-height: 1.5;
            }}
            h1 {{
                color: #2c3e50;
                font-size: 24pt;
                text-align: center;
                margin-bottom: 20px;
                font-family: 'DejaVuSans', sans-serif;
            }}
            h2 {{
                color: #34495e;
                font-size: 18pt;
                margin-top: 20px;
                border-bottom: 1px solid #eee;
                padding-bottom: 5px;
                font-family: 'DejaVuSans', sans-serif;
            }}
            p {{
                margin-bottom: 10px;
                text-align: justify;
            }}
            .section {{
                margin-bottom: 30px;
            }}
        </style>
    </head>
    <body>
        <h1>{lecture.title}</h1>
        
        <div class="section">
            <h2>Краткое содержание</h2>
            {markdown_to_html(lecture.summary)}
        </div>
        
        <div class="section">
            <h2>Конспект лекции</h2>
            {markdown_to_html(lecture.notes)}
        </div>

        <div class="section">
            <h2>Проверочный тест</h2>
            {markdown_to_html(lecture.quiz)}
        </div>
        
        <div class="section">
            <h2>Транскрипция</h2>
            <p style="white-space: pre-wrap;">{lecture.transcription if lecture.transcription else "Not available"}</p>
        </div>
    </body>
    </html>
    """
    
    # Convert HTML to PDF
    pisa_status = pisa.CreatePDF(html_content, dest=buffer)
    
    if pisa_status.err:
        raise Exception("PDF generation failed")
        
    buffer.seek(0)
    return buffer

def generate_lecture_docx(lecture):
    """
    Generates a DOCX file for the given lecture.
    Returns a BytesIO object containing the DOCX data.
    """
    document = Document()
    
    # Title
    heading = document.add_heading(lecture.title, 0)
    heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # Helper to add section
    def add_section(title, content, is_markdown=True):
        if not content:
            return
        document.add_heading(title, level=1)
        # For now, we just add the text. 
        # Ideally, we would parse markdown and format it.
        # As a simple fallback, we just strip basic markdown or add it as is.
        document.add_paragraph(content)

    add_section("Summary", lecture.summary)
    add_section("Notes", lecture.notes)
    add_section("Quiz", lecture.quiz)
    
    if lecture.transcription:
        document.add_heading("Transcription", level=1)
        document.add_paragraph(lecture.transcription)

    buffer = io.BytesIO()
    document.save(buffer)
    buffer.seek(0)
    return buffer
