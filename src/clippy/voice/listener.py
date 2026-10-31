import asyncio
import re
import time
import numpy as np
import sounddevice as sd
from typing import Optional
from .wakeword import WakeWordDetector
from .vad import VADEngine
from .stt import STTEngine
from .tts import TTSEngine, MockTTSEngine
from ..inference.engine import InferenceEngine

class VoiceManager:
    def __init__(self, inference_engine: InferenceEngine, config):
        self.inference = inference_engine
        self.config = config
        
        # Components
        wakeword_model = getattr(config.voice, 'wakeword_model', 'hey_jarvis')
        self.wakeword = WakeWordDetector(model_paths=[wakeword_model])
        self.vad = VADEngine()
        self.stt = STTEngine()
        self.tts = TTSEngine()
        
        self.running = False
        self.listening = False   # True when recording user speech
        self.processing = False  # True during LLM/TTS processing
        
        # Audio settings
        self.sample_rate = 16000
        self.chunk_size = 1280 # 80ms
        
    async def start_loop(self):
        """Main voice loop: Wait for wake word -> Listen -> Process -> Speak."""
        self.running = True
        print("[Voice] Starting audio loop...")
        
        # Initialize models
        print("[Voice] Loading models...")
        self.wakeword.load()
        self.stt.load()
        self.vad.load()
        print("[Voice] Models loaded. Ready!")
        print("  Say 'Hey Jarvis' to wake me. Ctrl+C to quit.\n")
        
        try:
            with sd.InputStream(samplerate=self.sample_rate, channels=1, callback=self.audio_callback, blocksize=self.chunk_size, dtype='int16'):
                while self.running:
                    if self.listening:
                        await self.handle_wake_event()
                    await asyncio.sleep(0.1)
        except Exception as e:
            print(f"\n[Voice] Error: {e}")
            
    def audio_callback(self, indata, frames, time_info, status):
        """Audio callback running in separate thread."""
        if status:
            print(status, flush=True)
            
        audio_chunk = indata.copy().flatten()
        
        # Volume bar — only show when idle (waiting for wake word)
        if not self.listening and not self.processing:
            vol_norm = np.linalg.norm(audio_chunk) / 32768.0 * 10
            bar_len = int(min(vol_norm, 10))
            bar = '▓' * bar_len + '░' * (10 - bar_len)
            print(f"\r  [{bar}] LISTENING   ", end="", flush=True)
        
            # Wake Word Detection
            if self.wakeword.detect(audio_chunk):
                print(f"\n🎤 Wake word detected!", flush=True)
                self.listening = True

    async def handle_wake_event(self):
        """Record until user stops speaking (VAD-based), then process."""
        self.processing = True
        print("🎙️  Speak now...")
        
        loop = asyncio.get_running_loop()
        
        # VAD-based recording: record until silence
        audio_chunks = []
        silence_frames = 0
        speech_started = False
        max_duration = 15  # safety cap (seconds)
        silence_threshold = 15  # ~1.2s of silence to stop (15 chunks * 80ms)
        
        # Use a blocking recording approach with VAD checks
        def record_with_vad():
            nonlocal audio_chunks, silence_frames, speech_started
            total_frames = int(max_duration * self.sample_rate)
            chunk_samples = self.chunk_size
            
            with sd.InputStream(samplerate=self.sample_rate, channels=1, dtype='float32') as stream:
                recorded = 0
                while recorded < total_frames:
                    chunk, _ = stream.read(chunk_samples)
                    audio = chunk.flatten()
                    audio_chunks.append(audio)
                    recorded += chunk_samples
                    
                    # Check VAD
                    try:
                        has_speech = self.vad.is_speech(audio, self.sample_rate)
                    except Exception:
                        has_speech = np.abs(audio).mean() > 0.01  # fallback energy-based
                    
                    if has_speech:
                        speech_started = True
                        silence_frames = 0
                    elif speech_started:
                        silence_frames += 1
                        if silence_frames >= silence_threshold:
                            break
        
        await loop.run_in_executor(None, record_with_vad)
        
        if not audio_chunks:
            print("  No audio captured.")
            self.listening = False
            self.processing = False
            return
        
        audio_data = np.concatenate(audio_chunks)
        duration_s = len(audio_data) / self.sample_rate
        print(f"⚙️  Processing ({duration_s:.1f}s captured)...")
        
        await self.process_voice_command(audio_data)
        
        # Cooldown: prevent Clippy's own TTS voice from re-triggering wake word
        await asyncio.sleep(2)
        self.wakeword.reset()  # Clear prediction buffer
        
        self.processing = False
        self.listening = False
        print("🔄 Waiting for wake word...\n")

    @staticmethod
    def _clean_for_speech(text: str) -> str:
        """Strip ALL JSON, code, non-English, and non-speech content from LLM output."""
        # Remove full JSON objects/arrays
        text = re.sub(r'\[?\{[^}]*\}[\]]*', '', text, flags=re.DOTALL)
        # Remove orphaned brackets/braces
        text = re.sub(r'[{}\[\]]+', '', text)
        # Remove code blocks
        text = re.sub(r'```[\s\S]*?```', '', text)
        # Remove inline code
        text = re.sub(r'`[^`]*`', '', text)
        # Remove markdown formatting
        text = re.sub(r'[*_#>\-]+', '', text)
        # Remove tool call tags
        text = re.sub(r'<\|/?tool_call\|>', '', text)
        # Remove "Assistant:" or "Clippy:" prefix
        text = re.sub(r'^(Assistant|Clippy)\s*:\s*', '', text, flags=re.IGNORECASE)
        # Remove parenthetical asides like (Note: ...)
        text = re.sub(r'\([^)]*\)', '', text)
        # Strip non-Latin characters (Thai, Chinese, Arabic, etc.) — keep ASCII + basic accented chars
        text = re.sub(r'[^\x00-\x7F\xC0-\xFF]+', ' ', text)
        # Collapse whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        return text

    @staticmethod
    def _strip_wake_word(text: str) -> str:
        """Remove 'Hey Jarvis' from the start of STT output."""
        return re.sub(r'^(hey\s+jarvis|hey\s+clippy)[,.]?\s*', '', text, flags=re.IGNORECASE).strip()

    @staticmethod
    def _split_into_chunks(text: str, max_len: int = 150) -> list:
        """Split text into speakable chunks at sentence/clause boundaries."""
        parts = re.split(r'(?<=[.!?])\s+', text)
        
        chunks = []
        for part in parts:
            part = part.strip()
            if not part:
                continue
            if len(part) > max_len:
                sub_parts = re.split(r'(?<=[,;:])\s+', part)
                for sp in sub_parts:
                    sp = sp.strip()
                    if sp:
                        chunks.append(sp)
            else:
                chunks.append(part)
        return chunks

    async def process_voice_command(self, audio_data: np.ndarray):
        """Process captured audio command with streaming TTS."""
        t_start = time.perf_counter()
        
        # 1. STT
        t_stt = time.perf_counter()
        try:
            text = await self.stt.transcribe_async(audio_data)
        except Exception as e:
            print(f"  ❌ STT Error: {e}")
            return
        stt_ms = (time.perf_counter() - t_stt) * 1000

        if not text.strip():
             print("  No speech detected.")
             return
        
        # Strip wake word if captured at start of recording
        text = self._strip_wake_word(text)
        if not text:
             print("  Only wake word detected, no command.")
             return
             
        print(f"  🗣️  You: {text}  [{stt_ms:.0f}ms]")
        
        # 2. Try instant tool handling first (bypass LLM for speed)
        instant = self._try_instant_answer(text)
        if instant is not None:
            affirmation, tool_fn = instant
            # Speak affirmation while tool runs
            if affirmation:
                print(f"  💬 {affirmation}")
                await self.tts.speak(affirmation)
            print(f"  🔧 Running tool...")
            t_tool = time.perf_counter()
            loop = asyncio.get_running_loop()
            result = await loop.run_in_executor(None, tool_fn)
            tool_ms = (time.perf_counter() - t_tool) * 1000
            print(f"  ⚡ Result ({tool_ms:.0f}ms): {result[:80]}")
            t_tts = time.perf_counter()
            await self.tts.speak(result)
            tts_ms = (time.perf_counter() - t_tts) * 1000
            total_ms = (time.perf_counter() - t_start) * 1000
            print(f"  ✅ Done: STT={stt_ms:.0f}ms Tool={tool_ms:.0f}ms TTS={tts_ms:.0f}ms Total={total_ms:.0f}ms")
            return
        
        # 3. LLM with streaming TTS (speak sentences as they arrive)
        sentence_queue = asyncio.Queue()
        tts_total_ms = 0
        sentences_spoken = 0
        
        async def tts_worker():
            nonlocal tts_total_ms, sentences_spoken
            while True:
                sentence = await sentence_queue.get()
                if sentence is None:
                    break
                # Clean before speaking
                cleaned = self._clean_for_speech(sentence)
                if not cleaned or len(cleaned) < 3:
                    continue
                t_tts = time.perf_counter()
                await self.tts.speak(cleaned)
                ms = (time.perf_counter() - t_tts) * 1000
                tts_total_ms += ms
                sentences_spoken += 1
                print(f"  🔊 ({ms:.0f}ms) {cleaned[:80]}")
        
        tts_task = asyncio.create_task(tts_worker())
        
        buffer = ""
        first_token_time = None
        t_llm = time.perf_counter()
        sentence_end = re.compile(r'(?<=[.!?])\s')
        
        print("  💭 Thinking...")
        async for chunk in self.inference.chat(text):
            if first_token_time is None:
                first_token_time = (time.perf_counter() - t_llm) * 1000
            buffer += chunk
            
            # Split on sentence boundaries and speak immediately
            parts = sentence_end.split(buffer, maxsplit=1)
            if len(parts) > 1:
                sentence = parts[0].strip()
                buffer = parts[1]
                if sentence:
                    await sentence_queue.put(sentence)
        
        llm_total_ms = (time.perf_counter() - t_llm) * 1000
        if first_token_time:
            print(f"  ⏱️  LLM: {first_token_time:.0f}ms first token | {llm_total_ms:.0f}ms total")
        
        # Speak remaining buffer
        if buffer.strip():
            await sentence_queue.put(buffer.strip())
        
        await sentence_queue.put(None)
        await tts_task
        
        total_ms = (time.perf_counter() - t_start) * 1000
        print(f"  ✅ Done: STT={stt_ms:.0f}ms LLM={llm_total_ms:.0f}ms TTS={tts_total_ms:.0f}ms ({sentences_spoken} chunks) Total={total_ms:.0f}ms")

    @staticmethod
    def _try_instant_answer(text: str):
        """Handle common queries directly without LLM.
        Returns (affirmation, tool_callable) or None.
        affirmation is spoken before the tool runs (for slow network calls).
        """
        q = text.lower().strip()
        
        # Time queries (no affirmation needed, instant)
        time_keywords = ['what time', 'current time', 'tell me the time', 'what day', 'what date', "what's the date", "today's date"]
        if any(k in q for k in time_keywords):
            from ..tools.assistant import get_current_time
            return (None, get_current_time)
        
        # Weather queries
        weather_keywords = ['weather', 'temperature', 'forecast', 'raining', 'sunny', 'cold outside', 'hot outside']
        if any(k in q for k in weather_keywords):
            from ..tools.assistant import get_weather
            location = ""
            for prep in ['in ', 'at ', 'for ', 'of ']:
                if prep in q:
                    idx = q.rindex(prep)
                    location = text[idx + len(prep):].strip().rstrip('?.')
                    break
            return ("Let me check the weather.", lambda: get_weather(location))
        
        # News queries
        news_keywords = ['news', 'headlines', 'latest news', "what's happening", 'current events']
        if any(k in q for k in news_keywords):
            from ..tools.assistant import get_news_headlines
            topic = ""
            for prep in ['about ', 'on ', 'in ', 'for ']:
                if prep in q:
                    idx = q.rindex(prep)
                    topic = text[idx + len(prep):].strip().rstrip('?.')
                    break
            return ("Let me look that up online.", lambda: get_news_headlines(topic))
        
        # Web search queries
        search_keywords = ['search', 'look up', 'google', 'find out', 'look online', 'check online']
        if any(k in q for k in search_keywords):
            from ..tools.assistant import web_search
            # Extract search query — everything after the keyword
            query = text
            for kw in search_keywords:
                if kw in q:
                    idx = q.index(kw) + len(kw)
                    query = text[idx:].strip().lstrip('for ').strip().rstrip('?.')
                    break
            return ("Searching online for you.", lambda: web_search(query))
        
        # Math queries
        math_patterns = re.compile(r'\d+\s*[\+\-\*\/\%\^]\s*\d+')
        if math_patterns.search(q):
            from ..tools.assistant import do_math
            match = math_patterns.search(q)
            if match:
                return (None, lambda: do_math(match.group()))
        
        # Percentage queries
        if 'percent' in q or '% of' in q:
            from ..tools.assistant import do_math
            return (None, lambda: do_math(text))
        
        # Joke queries
        if any(k in q for k in ['joke', 'make me laugh', 'tell me a funny']):
            from ..tools.assistant import get_joke
            return (None, get_joke)

        # Crypto queries
        crypto_keywords = ['price of', 'how much is', 'worth of']
        crypto_symbols = ['bitcoin', 'ethereum', 'solana', 'doge', 'btc', 'eth', 'sol', 'cardano', 'ripple', 'xrp']
        if any(k in q for k in crypto_keywords) and any(c in q for c in crypto_symbols):
            from ..tools.assistant import get_crypto_price
            # Simple extraction: find the crypto symbol in the query
            symbol = "bitcoin" # default
            for c in crypto_symbols:
                if c in q:
                    symbol = c
                    break
            return ("Let me check the crypto markets.", lambda: get_crypto_price(symbol))

        # Currency conversion (simple pattern: convert 100 usd to inr)
        currency_match = re.search(r'(\d+\.?\d*)\s+([a-z]{3})\s+to\s+([a-z]{3})', q)
        if currency_match and 'convert' in q:
            from ..tools.assistant import convert_currency
            try:
                amount = float(currency_match.group(1))
                from_cur = currency_match.group(2)
                to_cur = currency_match.group(3)
                return ("Let me calculate that conversion.", lambda: convert_currency(amount, from_cur, to_cur))
            except:
                pass

        # System Monitor queries
        system_keywords = ['system status', 'computer doing', 'resource usage', 'cpu usage', 'memory usage', 'battery level']
        if any(k in q for k in system_keywords):
            from ..tools.system_monitor import get_system_status
            return ("Checking your system resources.", get_system_status)

        # Disk usage queries
        if any(k in q for k in ['disk space', 'free space', 'storage left']):
            from ..tools.system_monitor import get_disk_usage
            return ("Checking your disc storage.", get_disk_usage)

        # Volume control
        vol_match = re.search(r'volume (to )?(\d+)', q)
        if vol_match:
            from ..tools.volume_control import set_system_volume
            try:
                level = int(vol_match.group(2))
                return (None, lambda: set_system_volume(level))
            except:
                pass
        
        if 'mute' in q:
            from ..tools.volume_control import mute_system
            is_unmute = any(k in q for k in ['unmute', 'turn on sound', 'un-mute'])
            return (None, lambda: mute_system(not is_unmute))

        # Dictionary queries
        if any(k in q for k in ['definition of', 'meaning of']):
            from ..tools.advanced_utils import get_definition
            # Extract word
            word = text
            for kw in ['definition of', 'meaning of']:
                if kw in q:
                    idx = q.index(kw) + len(kw)
                    word = text[idx:].strip().rstrip('?.')
                    break
            return ("Looking up the definition.", lambda: get_definition(word))
        
        if 'what does' in q and 'mean' in q:
            from ..tools.advanced_utils import get_definition
            word = text.lower().replace('what does', '').replace('mean', '').replace('?', '').strip()
            return ("Looking up the definition.", lambda: get_definition(word))

        # Translation queries
        if 'translate' in q:
            from ..tools.advanced_utils import translate_text
            # Simple pattern: translate hello to spanish
            match = re.search(r'translate\s+(.+)\s+to\s+(\w+)', q)
            if match:
                phrase = match.group(1).strip()
                lang = match.group(2).strip()
                return ("Translating that for you.", lambda: translate_text(phrase, lang))
        
        # Unit conversion
        if any(k in q for k in ['convert', 'how many']):
            from ..tools.advanced_utils import convert_units
            match = re.search(r'(\d+\.?\d*)\s+(\w+)\s+(to|in)\s+(\w+)', q)
            if match:
                try:
                    val = float(match.group(1))
                    f_unit = match.group(2)
                    t_unit = match.group(4)
                    return (None, lambda: convert_units(val, f_unit, t_unit))
                except:
                    pass

        # YouTube queries
        if any(k in q for k in ['youtube', 'video of']):
            from ..tools.media_tools import youtube_search
            query = text
            for kw in ['youtube', 'video of']:
                if kw in q:
                    idx = q.index(kw) + len(kw)
                    query = text[idx:].strip().lstrip('for ').strip().rstrip('?.')
                    break
            return ("Searching for videos on YouTube.", lambda: youtube_search(query))

        # Movie rating queries
        movie_keywords = ['rating of', 'rotten tomatoes', 'imdb', 'how is the movie', 'tell me about the movie']
        if any(k in q for k in movie_keywords):
            from ..tools.media_tools import get_movie_rating
            # Attempt to extract title
            title = text
            for kw in movie_keywords:
                if kw in q:
                    idx = q.index(kw) + len(kw)
                    title = text[idx:].strip().lstrip('of ').lstrip('the movie ').strip().rstrip('?.')
                    break
            return ("Checking movie ratings.", lambda: get_movie_rating(title))

        # Timer queries
        if 'timer' in q:
            from ..tools.reminders import set_timer
            match = re.search(r'set (a )?timer (for )?(\d+)\s+(\w+)', q)
            if match:
                try:
                    dur = int(match.group(3))
                    unit = match.group(4)
                    return (None, lambda: set_timer(dur, unit))
                except:
                    pass
        
        # Reminder queries
        if 'remind' in q:
            from ..tools.reminders import set_reminder
            match = re.search(r'remind me (to )?(.+)\s+in\s+(\d+)\s+(\w+)', q)
            if match:
                try:
                    task = match.group(2).strip()
                    dur = int(match.group(3))
                    unit = match.group(4)
                    return (None, lambda: set_reminder(task, dur, unit))
                except:
                    pass

        return None
