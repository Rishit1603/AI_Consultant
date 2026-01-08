import os
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_community.document_loaders import PyPDFLoader
import time
import gc
import pdf2image
import cv2
import numpy as np
from typing import List
import fitz  # PyMuPDF

# Optional imports for OCR functionality - imported inside functions to avoid import errors
OCR_AVAILABLE = None
pytesseract = None

def _check_ocr_availability():
    """Check if pytesseract is available"""
    global OCR_AVAILABLE, pytesseract
    if OCR_AVAILABLE is None:
        try:
            import pytesseract
            OCR_AVAILABLE = True
        except (ImportError, ValueError):
            OCR_AVAILABLE = False
            pytesseract = None
    return OCR_AVAILABLE

def extract_text_with_ocr(image_path: str, preprocess: bool = True) -> str:
    """
    Extract text from an image using Tesseract OCR with optional preprocessing
    
    Args:
        image_path: Path to the image file
        preprocess: Whether to apply image preprocessing for better OCR results
    
    Returns:
        Extracted text from the image
    """
    if not _check_ocr_availability():
        print("OCR functionality not available. Please install pytesseract and Tesseract OCR.")
        return ""
    
    import pytesseract
    try:
        # Read the image
        image = cv2.imread(image_path)
        if image is None:
            return ""
        
        if preprocess:
            # Convert to grayscale
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            
            # Apply thresholding to get black text on white background
            _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            
            # Apply morphological operations to remove noise
            kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
            cleaned = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
            
            # Use the preprocessed image for OCR
            image_for_ocr = cleaned
        else:
            # Use original image
            image_for_ocr = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Perform OCR
        text = pytesseract.image_to_string(image_for_ocr, lang='eng')
        
        return text.strip()
    
    except Exception as e:
        print(f"Error in OCR processing: {str(e)}")
        return ""

def pdf_to_images(pdf_path: str, dpi: int = 300) -> List[str]:
    """
    Convert PDF pages to images
    
    Args:
        pdf_path: Path to the PDF file
        dpi: Resolution for image conversion
    
    Returns:
        List of paths to generated image files
    """
    try:
        # Convert PDF to images
        images = pdf2image.convert_from_path(pdf_path, dpi=dpi)
        
        # Create temporary directory for images
        temp_dir = os.path.join(os.path.dirname(pdf_path), 'temp_images')
        os.makedirs(temp_dir, exist_ok=True)
        
        image_paths = []
        for i, image in enumerate(images):
            image_path = os.path.join(temp_dir, f'page_{i+1}.png')
            image.save(image_path, 'PNG')
            image_paths.append(image_path)
        
        return image_paths
    
    except Exception as e:
        print(f"Error converting PDF to images: {str(e)}")
        return []

def is_scanned_pdf(pdf_path):
    doc = fitz.open(pdf_path)
    for page in doc:
        text = page.get_text()
        if text.strip():  # If there's any actual text
            return False  # It's a normal PDF
    return True  # No text found → likely a scanned PDF

def extract_text_from_pdf(pdf_path: str) -> str:
    """
    Extract text from PDF: use OCR if scanned, else extract text directly.
    Args:
        pdf_path: Path to the PDF file
    Returns:
        Combined text from the PDF
    """
    try:
        if is_scanned_pdf(pdf_path):
            print(f"{pdf_path} appears to be a scanned PDF. Performing OCR on all pages...")
            image_paths = pdf_to_images(pdf_path)
            extracted_text = ""
            if image_paths:
                for page_num, image_path in enumerate(image_paths):
                    ocr_text = extract_text_with_ocr(image_path)
                    if ocr_text:
                        extracted_text += f"Page {page_num + 1} (OCR):\n{ocr_text}\n\n"
                        print(f"✓ OCR extracted text from page {page_num + 1}")
                    else:
                        print(f"✗ OCR failed to extract text from page {page_num + 1}")
                # Clean up temporary images
                for image_path in image_paths:
                    try:
                        os.remove(image_path)
                    except:
                        pass
                temp_dir = os.path.join(os.path.dirname(pdf_path), 'temp_images')
                try:
                    os.rmdir(temp_dir)
                except:
                    pass
            return extracted_text
        else:
            print(f"{pdf_path} is a digital PDF. Extracting text directly...")
            loader = PyPDFLoader(pdf_path)
            docs = loader.load()
            extracted_text = ""
            for doc in docs:
                page_text = doc.page_content.strip()
                if page_text:
                    extracted_text += page_text + "\n\n"
            return extracted_text
    except Exception as e:
        print(f"Error extracting text from PDF: {str(e)}")
        return ""

def extract_metadata(text, filename, title):
    """Extract metadata (domain, region, intent) from paper content using rule-based classification"""
    
    # Convert to lowercase for matching
    text_lower = text.lower()
    
    # Domain classification
    domains = {
        'edtech': ['education', 'learning', 'teaching', 'student', 'academic', 'pedagogy', 'curriculum', 'classroom'],
        'healthcare': ['health', 'medical', 'patient', 'clinical', 'treatment', 'diagnosis', 'hospital', 'medicine'],
        'finance': ['financial', 'banking', 'investment', 'economic', 'market', 'trading', 'revenue', 'profit'],
        'technology': ['technology', 'digital', 'software', 'hardware', 'innovation', 'automation', 'artificial intelligence'],
        'sustainability': ['environmental', 'sustainable', 'green', 'climate', 'renewable', 'energy', 'carbon'],
        'manufacturing': ['manufacturing', 'production', 'industrial', 'factory', 'supply chain', 'operations'],
        'retail': ['retail', 'commerce', 'e-commerce', 'shopping', 'consumer', 'marketplace', 'sales'],
        'transportation': ['transport', 'logistics', 'mobility', 'vehicle', 'infrastructure', 'delivery']
    }
    
    # Region classification
    regions = {
        'southeast_asia': ['southeast asia', 'asean', 'singapore', 'malaysia', 'indonesia', 'thailand', 'vietnam', 'philippines'],
        'north_america': ['north america', 'united states', 'canada', 'usa', 'us', 'american'],
        'europe': ['europe', 'european', 'eu', 'uk', 'germany', 'france', 'italy', 'spain'],
        'asia_pacific': ['asia pacific', 'china', 'japan', 'korea', 'india', 'australia', 'new zealand'],
        'middle_east': ['middle east', 'gulf', 'saudi arabia', 'uae', 'qatar', 'kuwait'],
        'africa': ['africa', 'african', 'nigeria', 'south africa', 'kenya', 'egypt'],
        'latin_america': ['latin america', 'brazil', 'mexico', 'argentina', 'chile', 'colombia']
    }
    
    # Intent classification
    intents = {
        'challenges': ['challenge', 'problem', 'issue', 'difficulty', 'obstacle', 'barrier', 'limitation'],
        'opportunities': ['opportunity', 'potential', 'prospect', 'advantage', 'benefit', 'growth'],
        'solutions': ['solution', 'strategy', 'approach', 'method', 'technique', 'framework'],
        'trends': ['trend', 'development', 'evolution', 'emerging', 'future', 'prediction'],
        'analysis': ['analysis', 'study', 'research', 'investigation', 'examination', 'assessment'],
        'implementation': ['implementation', 'deployment', 'execution', 'adoption', 'integration']
    }
    
    # Determine domain
    domain_scores = {}
    for domain, keywords in domains.items():
        score = sum(1 for keyword in keywords if keyword in text_lower)
        domain_scores[domain] = score
    
    detected_domain = max(domain_scores, key=domain_scores.get) if max(domain_scores.values()) > 0 else 'general'
    
    # Determine region
    region_scores = {}
    for region, keywords in regions.items():
        score = sum(1 for keyword in keywords if keyword in text_lower)
        region_scores[region] = score
    
    detected_region = max(region_scores, key=region_scores.get) if max(region_scores.values()) > 0 else 'global'
    
    # Determine intent
    intent_scores = {}
    for intent, keywords in intents.items():
        score = sum(1 for keyword in keywords if keyword in text_lower)
        intent_scores[intent] = score
    
    detected_intent = max(intent_scores, key=intent_scores.get) if max(intent_scores.values()) > 0 else 'general'
    
    return {
        'domain': detected_domain,
        'region': detected_region,
        'intent': detected_intent,
        'source': filename,
        'title': title
    }

def classify_query(query):
    """Classify user query into domain, region, and intent"""
    
    query_lower = query.lower()
    
    # Domain classification
    domains = {
        'edtech': ['education', 'learning', 'teaching', 'student', 'academic', 'pedagogy', 'curriculum', 'classroom'],
        'healthcare': ['health', 'medical', 'patient', 'clinical', 'treatment', 'diagnosis', 'hospital', 'medicine'],
        'finance': ['financial', 'banking', 'investment', 'economic', 'market', 'trading', 'revenue', 'profit'],
        'technology': ['technology', 'digital', 'software', 'hardware', 'innovation', 'automation', 'artificial intelligence'],
        'sustainability': ['environmental', 'sustainable', 'green', 'climate', 'renewable', 'energy', 'carbon'],
        'manufacturing': ['manufacturing', 'production', 'industrial', 'factory', 'supply chain', 'operations'],
        'retail': ['retail', 'commerce', 'e-commerce', 'shopping', 'consumer', 'marketplace', 'sales'],
        'transportation': ['transport', 'logistics', 'mobility', 'vehicle', 'infrastructure', 'delivery']
    }
    
    # Region classification
    regions = {
        'southeast_asia': ['southeast asia', 'asean', 'singapore', 'malaysia', 'indonesia', 'thailand', 'vietnam', 'philippines'],
        'north_america': ['north america', 'united states', 'canada', 'usa', 'us', 'american'],
        'europe': ['europe', 'european', 'eu', 'uk', 'germany', 'france', 'italy', 'spain'],
        'asia_pacific': ['asia pacific', 'china', 'japan', 'korea', 'india', 'australia', 'new zealand'],
        'middle_east': ['middle east', 'gulf', 'saudi arabia', 'uae', 'qatar', 'kuwait'],
        'africa': ['africa', 'african', 'nigeria', 'south africa', 'kenya', 'egypt'],
        'latin_america': ['latin america', 'brazil', 'mexico', 'argentina', 'chile', 'colombia']
    }
    
    # Intent classification
    intents = {
        'challenges': ['challenge', 'problem', 'issue', 'difficulty', 'obstacle', 'barrier', 'limitation'],
        'opportunities': ['opportunity', 'potential', 'prospect', 'advantage', 'benefit', 'growth'],
        'solutions': ['solution', 'strategy', 'approach', 'method', 'technique', 'framework'],
        'trends': ['trend', 'development', 'evolution', 'emerging', 'future', 'prediction'],
        'analysis': ['analysis', 'study', 'research', 'investigation', 'examination', 'assessment'],
        'implementation': ['implementation', 'deployment', 'execution', 'adoption', 'integration']
    }
    
    # Determine domain
    domain_scores = {}
    for domain, keywords in domains.items():
        score = sum(1 for keyword in keywords if keyword in query_lower)
        domain_scores[domain] = score
    
    detected_domain = max(domain_scores, key=domain_scores.get) if max(domain_scores.values()) > 0 else 'general'
    
    # Determine region
    region_scores = {}
    for region, keywords in regions.items():
        score = sum(1 for keyword in keywords if keyword in query_lower)
        region_scores[region] = score
    
    detected_region = max(region_scores, key=region_scores.get) if max(region_scores.values()) > 0 else 'global'
    
    # Determine intent
    intent_scores = {}
    for intent, keywords in intents.items():
        score = sum(1 for keyword in keywords if keyword in query_lower)
        intent_scores[intent] = score
    
    detected_intent = max(intent_scores, key=intent_scores.get) if max(intent_scores.values()) > 0 else 'general'
    
    return {
        'domain': detected_domain,
        'region': detected_region,
        'intent': detected_intent
    }

def create_or_load_index(papers_dir, index_path="faiss_papers_index", batch_size=100, use_ocr=True):
    """Create new index if it doesn't exist, otherwise load existing index"""
    
    print("Initializing embedding model...")
    # Initialize embedding model
    embeddings = HuggingFaceEmbeddings(model_name="BAAI/bge-base-en-v1.5")
    
    # Check if index already exists
    if os.path.exists(index_path):
        print("Loading existing index...")
        vectorstore = FAISS.load_local(index_path, embeddings, allow_dangerous_deserialization=True)
        return vectorstore
    
    print("Creating new index...")
    # Initialize text splitter
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200
    )
    
    all_docs = []
    pdf_files = [f for f in os.listdir(papers_dir) if f.lower().endswith('.pdf')]
    total_files = len(pdf_files)
    
    print(f"\nFound {total_files} PDF files to process.")
    if use_ocr:
        print("OCR will be used for pages that don't have extractable text.")
    
    # Process each PDF
    for idx, filename in enumerate(pdf_files, 1):
        pdf_path = os.path.join(papers_dir, filename)
        try:
            print(f"\nProcessing file {idx}/{total_files}: {filename}")
            start_time = time.time()
            
            # Extract text using enhanced method with OCR
            extracted_text = extract_text_from_pdf(pdf_path)
            
            if not extracted_text.strip():
                print(f"✗ No text extracted from {filename}")
                continue
            
            # Extract title from the first few lines
            lines = extracted_text.split('\n')
            title = lines[0].strip() if lines else filename

            # Split the extracted text into chunks
            chunks = splitter.split_text(extracted_text)
            chunk_count = len(chunks)
            
            for chunk in chunks:
                # Extract metadata for each chunk
                metadata = extract_metadata(chunk, filename, title)
                all_docs.append({"text": chunk, "metadata": metadata})
            
            process_time = time.time() - start_time
            print(f"✓ Successfully processed {chunk_count} chunks in {process_time:.2f} seconds")
            
            # Garbage collection after each file
            gc.collect()
            
        except Exception as e:
            print(f"✗ Error processing {filename}: {str(e)}")
            continue
    
    if not all_docs:
        raise Exception("No documents were processed successfully!")
    
    total_chunks = len(all_docs)
    print(f"\nCreating embeddings for {total_chunks} chunks...")
    start_time = time.time()
    
    # Process in batches to manage memory
    vectorstore = None
    for i in range(0, len(all_docs), batch_size):
        batch = all_docs[i:i+batch_size]
        print(f"\nProcessing batch {(i//batch_size)+1}/{(total_chunks+batch_size-1)//batch_size}")
        
        texts = [doc["text"] for doc in batch]
        metadatas = [doc["metadata"] for doc in batch]
        
        if vectorstore is None:
            vectorstore = FAISS.from_texts(texts, embeddings, metadatas=metadatas)
        else:
            print("Merging batch into index...")
            vectorstore.add_texts(texts, metadatas=metadatas)
        
        # Clear batch from memory
        texts = None
        metadatas = None
        gc.collect()
        
        # Show progress
        progress = min(100, (i + batch_size) / total_chunks * 100)
        print(f"Progress: {progress:.1f}%")
    
    embed_time = time.time() - start_time
    print(f"\nEmbeddings created in {embed_time:.2f} seconds")
    
    print("\nSaving index to disk...")
    save_start = time.time()
    # Save the FAISS index
    try:
        vectorstore.save_local(index_path)
        save_time = time.time() - save_start
        print(f"Index saved in {save_time:.2f} seconds")
    except Exception as e:
        print(f"Error saving index: {str(e)}")
        print("Trying to save with reduced batch size...")
        try:
            vectorstore.save_local(index_path, batch_size=50)
            save_time = time.time() - save_start
            print(f"Index saved successfully with reduced batch size in {save_time:.2f} seconds")
        except Exception as e:
            print(f"Failed to save index: {str(e)}")
            return None
    
    total_time = time.time() - start_time
    print(f"\nAll papers processed and indexed in {total_time:.2f} seconds!")
    print(f"Total chunks: {total_chunks}")
    print(f"Index location: {os.path.abspath(index_path)}")
    
    return vectorstore

def search_papers(vectorstore, query, k=5):
    """Search the vector store with a query"""
    results = vectorstore.similarity_search(query, k=k)
    return results

if __name__ == "__main__":
    # Path to your papers folder
    papers_dir = os.path.join(os.getcwd(), "papers")
    
    try:
        # This will only create new embeddings if the index doesn't exist
        vectorstore = create_or_load_index(papers_dir, use_ocr=True)
        
        if vectorstore is None:
            print("Failed to create or load index. Exiting...")
            exit(1)
        
        # Example search
        while True:
            query = input("\nEnter your search query (or 'quit' to exit): ")
            if query.lower() == 'quit':
                break
                
            results = search_papers(vectorstore, query)
            
            print("\nSearch Results:")
            print("=" * 50)
            for i, res in enumerate(results, 1):
                print(f"\nResult {i}:")
                print(f"Source: {res.metadata['source']}")
                print(f"Title: {res.metadata['title']}")
                print(f"Domain: {res.metadata['domain']}")
                print(f"Region: {res.metadata['region']}")
                print(f"Intent: {res.metadata['intent']}")
                print(f"Content: {res.page_content[:200]}...") 
                print("-" * 50)
    
    except Exception as e:
        print(f"\nAn error occurred: {str(e)}")
        import traceback
        traceback.print_exc() 