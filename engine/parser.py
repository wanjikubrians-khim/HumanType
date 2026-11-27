import os
import zipfile
import subprocess
import xml.etree.ElementTree as ET


def extract_text_from_docx(file_path: str) -> str:
    """Extract clean text from a .docx file using standard library zipfile and XML parsing."""
    try:
        with zipfile.ZipFile(file_path, 'r') as docx_zip:
            xml_content = docx_zip.read('word/document.xml')
            tree = ET.fromstring(xml_content)
            
            # XML namespace for WordprocessingML
            namespaces = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
            
            paragraphs = []
            for p in tree.iterfind('.//w:p', namespaces):
                texts = [node.text for node in p.iterfind('.//w:t', namespaces) if node.text]
                if texts:
                    paragraphs.append(''.join(texts))
                else:
                    # Preserve blank lines between sections
                    paragraphs.append('')

            return '\n'.join(paragraphs)
    except Exception as e:
        raise ValueError(f"Failed to read DOCX file: {e}")


def extract_text_from_pdf(file_path: str) -> str:
    """Extract clean text from a PDF file using pdftotext CLI utility."""
    try:
        result = subprocess.run(
            ['pdftotext', file_path, '-'],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=True
        )
        return result.stdout
    except subprocess.CalledProcessError as e:
        raise ValueError(f"pdftotext failed: {e.stderr}")
    except FileNotFoundError:
        raise ValueError("pdftotext utility is not installed. Please paste the text directly.")


def parse_document(file_path: str) -> str:
    """Parse text from TXT, MD, DOCX, or PDF document."""
    if not os.path.isfile(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    ext = os.path.splitext(file_path)[1].lower()

    if ext in ('.txt', '.md', '.rtf', '.log', '.csv', '.json'):
        with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
            return f.read()
    elif ext == '.docx':
        return extract_text_from_docx(file_path)
    elif ext == '.pdf':
        return extract_text_from_pdf(file_path)
    else:
        # Attempt UTF-8 plain text read as fallback
        with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
            return f.read()
