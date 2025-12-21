import pdfplumber
import re
import logging

# Set up logging to catch issues without crashing the whole program
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def extract_resume_content(pdf_path: str) -> str:
    """
    Extracts and cleans text from a PDF. 
    Includes error handling for corrupted files or empty pages.
    """
    full_text = []
    
    try:
        with pdfplumber.open(pdf_path) as pdf:
            # Check if PDF is encrypted or empty
            if not pdf.pages:
                logger.warning(f"File {pdf_path} appears to be empty.")
                return ""
                
            for i, page in enumerate(pdf.pages):
                page_text = page.extract_text()
                if page_text:
                    full_text.append(page_text)
                else:
                    logger.info(f"No text found on page {i+1} of {pdf_path}")
                    
    except Exception as e:
        logger.error(f"Failed to process PDF {pdf_path}: {str(e)}")
        return ""

    # Join pages with a space and clean
    raw_content = " ".join(full_text)
    return refine_text(raw_content)

def refine_text(text: str) -> str:
    """
    Advanced cleaning: 
    1. Normalizes whitespace
    2. Preserves technical characters like C++ or .NET
    3. Standardizes case
    """
    if not text:
        return ""

    # Convert to lowercase
    text = text.lower()

    # Remove URLs and Emails (usually not needed for AI matching)
    text = re.sub(r'\S*@\S*\s?', '', text)
    text = re.sub(r'http\S+', '', text)

    # Clean special characters but KEEP '+', '#', and '.' for tech (C++, C#, .NET)
    text = re.sub(r'[^a-zA-Z0-9+#.\s]', ' ', text)

    # Collapse multiple spaces into one
    text = re.sub(r'\s+', ' ', text).strip()
    
    return text
