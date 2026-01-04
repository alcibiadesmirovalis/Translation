import time
from pathlib import Path
import sys
from langdetect import detect
from deep_translator import GoogleTranslator
import logging

class UniversalBookTranslator:
    def __init__(self, target_lang='en', chunk_size=1000):
        self.target_lang = target_lang
        self.chunk_size = chunk_size
        self.translated_chunks = []
        self.failed_chunks = []
        self.source_lang = None
        
        # Configure logging
        logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
        
    def detect_language(self, text):
        """Detect the language of the input text"""
        try:
            return detect(text)
        except Exception as e:
            logging.error(f"Language detection failed: {e}")
            return 'auto'
        
    def create_translator(self, source_lang):
        """Create a new translator instance with the detected language"""
        return GoogleTranslator(source=source_lang, target=self.target_lang)
        
    def split_into_chunks(self, text):
        """Split text into smaller chunks, respecting sentence boundaries"""
        if not text or len(text.strip()) == 0:
            logging.warning("Empty text provided")
            return []
            
        # Common sentence endings for various languages
        endings = ['. ', '! ', '? ', '。', '！', '？', '।', '۔', '։', '؟']
        
        # Replace newlines with spaces and split at sentence endings
        text = ' '.join(text.split())  # Normalize whitespace
        chunks = []
        current_chunk = []
        current_length = 0
        
        # Split into sentences first
        current_pos = 0
        text_length = len(text)
        
        while current_pos < text_length:
            # Find next sentence ending
            next_end = text_length
            for ending in endings:
                pos = text.find(ending, current_pos)
                if pos != -1 and pos < next_end:
                    next_end = pos + len(ending)
                    
            # Extract sentence
            sentence = text[current_pos:next_end].strip()
            
            # Handle sentence that's too long by itself
            if len(sentence) > self.chunk_size:
                # If current chunk has content, add it to chunks
                if current_chunk:
                    chunks.append(' '.join(current_chunk))
                    current_chunk = []
                    current_length = 0
                
                # Split long sentence into smaller pieces
                while len(sentence) > self.chunk_size:
                    space_pos = sentence.rfind(' ', 0, self.chunk_size)
                    if space_pos == -1:
                        space_pos = self.chunk_size
                    
                    chunks.append(sentence[:space_pos].strip())
                    sentence = sentence[space_pos:].strip()
                
                if sentence:
                    current_chunk = [sentence]
                    current_length = len(sentence)
            
            # Handle normal sentence
            elif current_length + len(sentence) > self.chunk_size and current_chunk:
                chunks.append(' '.join(current_chunk))
                current_chunk = [sentence]
                current_length = len(sentence)
            else:
                current_chunk.append(sentence)
                current_length += len(sentence)
                
            current_pos = next_end
            
        # Add any remaining text
        if current_chunk:
            chunks.append(' '.join(current_chunk))
        
        # Ensure we have at least one chunk
        if not chunks and text.strip():
            chunks = [text.strip()]
            
        logging.info(f"Split text into {len(chunks)} chunks")
        return chunks

    def translate_chunk(self, text, attempts=3):
        """Translate a single chunk with retry logic"""
        if not self.source_lang:
            self.source_lang = self.detect_language(text)
            logging.info(f"Detected language: {self.source_lang}")
            
        translator = self.create_translator(self.source_lang)
        
        for attempt in range(attempts):
            try:
                translated = translator.translate(text=text)
                time.sleep(2)  # Delay between translations
                return translated
            except Exception as e:
                logging.error(f"Attempt {attempt + 1} failed: {e}")
                if attempt < attempts - 1:
                    wait_time = (attempt + 1) * 3
                    logging.info(f"Waiting {wait_time} seconds before retrying...")
                    time.sleep(wait_time)
                    translator = self.create_translator(self.source_lang)
        return None

    def translate_file(self, input_file, output_file):
        """Translate an entire file and save the results"""
        try:
            with open(input_file, 'r', encoding='utf-8') as f:
                text = f.read()
        except Exception as e:
            logging.error(f"Error reading file: {e}")
            return False

        success = self.translate_text(text)
        
        if success:
            try:
                # Save successful translations
                with open(output_file, 'w', encoding='utf-8') as f:
                    f.write('\n'.join(self.translated_chunks))
                logging.info(f"\nTranslation saved to: {output_file}")
                
                # Save failed chunks if any
                if self.failed_chunks:
                    failed_file = output_file.replace('.txt', '_failed_chunks.txt')
                    with open(failed_file, 'w', encoding='utf-8') as f:
                        f.write('\n---\n'.join(self.failed_chunks))
                    logging.info(f"Failed chunks saved to: {failed_file}")
                
                return True
            except Exception as e:
                logging.error(f"Error saving translation: {e}")
                return False
        return False

    def translate_text(self, text):
        """Translate a large text"""
        chunks = self.split_into_chunks(text)
        total_chunks = len(chunks)
        
        logging.info(f"Starting translation of {total_chunks} chunks...")
        
        for i, chunk in enumerate(chunks, 1):
            logging.info(f"Translating chunk {i}/{total_chunks}")
            logging.debug(f"Original chunk: {chunk[:100]}...")  # Show first 100 chars of chunk
            
            translated = self.translate_chunk(chunk)
            
            if translated:
                self.translated_chunks.append(translated)
                logging.info(f"✓ Chunk {i} translated successfully")
                logging.debug(f"Translated: {translated[:100]}...")  # Show first 100 chars of translation
            else:
                self.failed_chunks.append(f"FAILED CHUNK {i}:\n{chunk}")
                logging.error(f"✗ Failed to translate chunk {i}")
            
            # Progress report
            progress = (i / total_chunks) * 100
            logging.info(f"Progress: {progress:.1f}%")
            
            # Add extra delay between chunks
            if i < total_chunks:
                time.sleep(2)
        
        success_rate = (len(self.translated_chunks) / total_chunks) * 100
        logging.info(f"Translation completed. Success rate: {success_rate:.1f}%")
        return True

if __name__ == "__main__":
    # Create translator instance
    translator = UniversalBookTranslator(target_lang='el', chunk_size=1000)
    
    # Handle command line arguments
    if len(sys.argv) > 2:
        input_file = sys.argv[1]
        output_file = sys.argv[2]
    else:
        # Default filenames with full paths
        input_file = ''
        output_file = ''
    
    # Verify input file exists
    if not Path(input_file).exists():
        logging.error(f"Error: Input file '{input_file}' does not exist")
        sys.exit(1)
        
    # Perform translation
    translator.translate_file(input_file, output_file)
