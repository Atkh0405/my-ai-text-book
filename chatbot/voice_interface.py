import speech_recognition as sr
import pyttsx3
import threading
import queue
import time
from typing import Callable, Optional

class VoiceInterface:
    def __init__(self):
        # Initialize speech recognizer
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone()
        
        # Initialize text-to-speech engine
        self.tts_engine = pyttsx3.init()
        
        # Configure TTS engine
        self.tts_engine.setProperty('rate', 150)  # Speed of speech
        self.tts_engine.setProperty('volume', 0.9)  # Volume level
        
        # Get available voices and set a female voice if available
        voices = self.tts_engine.getProperty('voices')
        for voice in voices:
            if "female" in voice.name.lower() or "zira" in voice.name.lower():
                self.tts_engine.setProperty('voice', voice.id)
                break
        
        # Adjust for ambient noise
        print("Adjusting for ambient noise...")
        with self.microphone as source:
            self.recognizer.adjust_for_ambient_noise(source)
        print("Ready for voice input!")
        
        # Threading components
        self.audio_queue = queue.Queue()
        self.is_listening = False
        self.is_speaking = False
        
    def speak(self, text: str):
        """Convert text to speech"""
        if self.is_speaking:
            return
            
        self.is_speaking = True
        print(f"Assistant: {text}")
        
        # Speak in a separate thread to avoid blocking
        def _speak():
            try:
                self.tts_engine.say(text)
                self.tts_engine.runAndWait()
            except Exception as e:
                print(f"Error in TTS: {e}")
            finally:
                self.is_speaking = False
                
        speak_thread = threading.Thread(target=_speak)
        speak_thread.daemon = True
        speak_thread.start()
        
    def listen(self, timeout: int = 5) -> Optional[str]:
        """Listen for voice input and convert to text"""
        try:
            print("Listening...")
            with self.microphone as source:
                # Listen for audio with timeout
                audio = self.recognizer.listen(source, timeout=timeout, phrase_time_limit=10)
            
            print("Processing speech...")
            # Recognize speech using Google Speech Recognition
            text = self.recognizer.recognize_google(audio)
            print(f"You said: {text}")
            return text
            
        except sr.WaitTimeoutError:
            print("No speech detected within timeout period")
            return None
        except sr.UnknownValueError:
            print("Could not understand audio")
            return None
        except sr.RequestError as e:
            print(f"Could not request results from speech recognition service; {e}")
            return None
    
    def continuous_listen(self, callback: Callable[[str], None]):
        """Continuously listen for voice input"""
        self.is_listening = True
        
        def _listen_loop():
            while self.is_listening:
                try:
                    with self.microphone as source:
                        print("Listening for speech...")
                        audio = self.recognizer.listen(source, phrase_time_limit=10)
                    
                    print("Processing speech...")
                    text = self.recognizer.recognize_google(audio)
                    print(f"You said: {text}")
                    
                    if text:
                        callback(text)
                        
                except sr.UnknownValueError:
                    print("Could not understand audio")
                except sr.RequestError as e:
                    print(f"Could not request results from speech recognition service; {e}")
                except Exception as e:
                    print(f"Error in continuous listening: {e}")
                    
                time.sleep(0.1)  # Small delay to prevent excessive CPU usage
        
        listen_thread = threading.Thread(target=_listen_loop)
        listen_thread.daemon = True
        listen_thread.start()
        
    def stop_listening(self):
        """Stop continuous listening"""
        self.is_listening = False
    
    def conversation_loop(self, process_message: Callable[[str], str]):
        """Run a conversation loop with voice input/output"""
        print("Starting voice conversation. Say 'exit' to quit.")
        self.speak("Hello! I'm ready to help you with Physical AI and Humanoid Robotics. What would you like to know?")
        
        while True:
            # Listen for user input
            user_input = self.listen(timeout=10)
            
            if user_input:
                # Check for exit command
                if user_input.lower() in ['exit', 'quit', 'stop', 'goodbye']:
                    self.speak("Goodbye! Have a great day!")
                    break
                
                # Process the message
                try:
                    response = process_message(user_input)
                    self.speak(response)
                except Exception as e:
                    error_msg = "Sorry, I encountered an error processing your request."
                    print(f"Error: {e}")
                    self.speak(error_msg)

# Example usage
if __name__ == "__main__":
    # This is just for testing the voice interface
    def dummy_processor(message: str) -> str:
        return f"You said: {message}. This is a test response."
    
    voice_interface = VoiceInterface()
    voice_interface.conversation_loop(dummy_processor)