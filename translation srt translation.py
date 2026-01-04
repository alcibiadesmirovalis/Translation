
import time
from pathlib import Path
import sys
from langdetect import detect
from deep_translator import GoogleTranslator


class UniversalBookTranslator:
    def __init__(self, target_lang='en', chunk_size=1000):
        self.target_lang = target_lang
        self.chunk_size = chunk_size
        self.translated_chunks = []
        self.failed_chunks = []
        self.source_lang = None
        
    def detect_language(self, text):
        """Detect the language of the input text"""
        try:
            return detect(text)
        except:
            return 'auto'
        
    def create_translator(self, source_lang):
        """Create a new translator instance with the detected language"""
        return GoogleTranslator(source=source_lang, target=self.target_lang)
        
    def split_into_chunks(self, text):
        """Split text into smaller chunks, respecting sentence boundaries"""
        # Common sentence endings for various languages
        endings = ['. ', '! ', '? ', '。', '！', '？', '।', '۔', '։', '؟']
        
        # Replace newlines with spaces and split at sentence endings
        text = text.replace('\n', ' ')
        sentences = []
        current_text = text
        
        # Split text at all possible sentence endings
        while current_text:
            min_pos = len(current_text)
            min_ending = None
            
            for ending in endings:
                pos = current_text.find(ending)
                if pos != -1 and pos < min_pos:
                    min_pos = pos
                    min_ending = ending
            
            if min_ending:
                sentences.append(current_text[:min_pos + len(min_ending)])
                current_text = current_text[min_pos + len(min_ending):].strip()
            else:
                if current_text.strip():
                    sentences.append(current_text)
                break
        
        # Group sentences into chunks
        chunks = []
        current_chunk = []
        current_length = 0
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
                
            sentence_length = len(sentence)
            
            if current_length + sentence_length > self.chunk_size and current_chunk:
                chunks.append(' '.join(current_chunk))
                current_chunk = [sentence]
                current_length = sentence_length
            else:
                current_chunk.append(sentence)
                current_length += sentence_length
        
        if current_chunk:
            chunks.append(' '.join(current_chunk))
            
        return chunks

    def translate_chunk(self, text, attempts=3):
        """Translate a single chunk with retry logic"""
        if not self.source_lang:
            self.source_lang = self.detect_language(text)
            print(f"Detected language: {self.source_lang}")
            
        translator = self.create_translator(self.source_lang)
        
        for attempt in range(attempts):
            try:
                translated = translator.translate(text=text)
                time.sleep(2)  # Delay between translations
                return translated
            except Exception as e:
                print(f"Attempt {attempt + 1} failed: {str(e)}")
                if attempt < attempts - 1:
                    wait_time = (attempt + 1) * 3
                    print(f"Waiting {wait_time} seconds before retrying...")
                    time.sleep(wait_time)
                    translator = self.create_translator(self.source_lang)
        return None

    def translate_file(self, input_file, output_file):
        """Translate an entire file and save the results"""
        try:
            with open(input_file, 'r', encoding='utf-8') as f:
                text = f.read()
        except Exception as e:
            print(f"Error reading file: {str(e)}")
            return False

        success = self.translate_text(text)
        
        if success:
            try:
                # Save successful translations
                with open(output_file, 'w', encoding='utf-8') as f:
                    f.write('\n'.join(self.translated_chunks))
                print(f"\nTranslation saved to: {output_file}")
                
                # Save failed chunks if any
                if self.failed_chunks:
                    failed_file = output_file.replace('.txt', '_failed_chunks.txt')
                    with open(failed_file, 'w', encoding='utf-8') as f:
                        f.write('\n---\n'.join(self.failed_chunks))
                    print(f"Failed chunks saved to: {failed_file}")
                
                return True
            except Exception as e:
                print(f"Error saving translation: {str(e)}")
                return False
        return False

    def translate_text(self, text):
        """Translate a large text"""
        chunks = self.split_into_chunks(text)
        total_chunks = len(chunks)
        
        print(f"Starting translation of {total_chunks} chunks...")
        
        for i, chunk in enumerate(chunks, 1):
            print(f"\nTranslating chunk {i}/{total_chunks}")
            print(f"Original chunk: {chunk[:100]}...")  # Show first 100 chars of chunk
            
            translated = self.translate_chunk(chunk)
            
            if translated:
                self.translated_chunks.append(translated)
                print(f"✓ Chunk {i} translated successfully")
                print(f"Translated: {translated[:100]}...")  # Show first 100 chars of translation
            else:
                self.failed_chunks.append(f"FAILED CHUNK {i}:\n{chunk}")
                print(f"✗ Failed to translate chunk {i}")
            
            # Progress report
            progress = (i / total_chunks) * 100
            print(f"Progress: {progress:.1f}%")
            
            # Add extra delay between chunks
            if i < total_chunks:
                time.sleep(2)
        
        success_rate = (len(self.translated_chunks) / total_chunks) * 100
        print(f"\nTranslation completed. Success rate: {success_rate:.1f}%")
        return True

if __name__ == "__main__":
    # Create translator instance
    translator = UniversalBookTranslator(target_lang='en', chunk_size=1000)
    
    # Handle command line arguments
    if len(sys.argv) > 2:
        input_file = sys.argv[1]
        output_file = sys.argv[2]
    else:
        # Default filenames
        input_file = 'translate/song seminar.srt'
        output_file = 'translate/podcast song seminar translation(en).srt'
    
    # Perform translation
    translator.translate_file(input_file, output_file)