"""
Audio Feedback Module
Sistema de retroalimentación por voz
"""

import pyttsx3
import subprocess
import os

class AudioFeedback:
    def __init__(self, use_espeak=True):
        """
        Inicializa el sistema de audio
        Args:
            use_espeak: True para usar espeak (Linux), False para pyttsx3
        """
        self.use_espeak = use_espeak
        self.engine = None
        
        if not use_espeak:
            try:
                self.engine = pyttsx3.init()
                self.engine.setProperty('rate', 150)  # Velocidad
                self.engine.setProperty('volume', 1.0)  # Volumen
                
                # Configurar voz en español si está disponible
                voices = self.engine.getProperty('voices')
                for voice in voices:
                    if 'spanish' in voice.name.lower() or 'español' in voice.name.lower():
                        self.engine.setProperty('voice', voice.id)
                        break
                
                print("✅ pyttsx3 inicializado")
            except Exception as e:
                print(f"⚠️ Error con pyttsx3: {e}, usando espeak")
                self.use_espeak = True
    
    def speak(self, text):
        """
        Reproduce un mensaje de voz
        Args:
            text: Texto a reproducir
        """
        try:
            if self.use_espeak:
                # Usar espeak (mejor para Raspberry Pi)
                subprocess.run(
                    ['espeak', '-ves', '-s', '150', text],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )
                print(f"🔊 Reproducido: {text}")
            else:
                # Usar pyttsx3
                if self.engine:
                    self.engine.say(text)
                    self.engine.runAndWait()
                    print(f"🔊 Reproducido: {text}")
        except Exception as e:
            print(f"❌ Error reproduciendo audio: {e}")
    
    def speak_async(self, text):
        """Reproduce audio sin bloquear (en background)"""
        import threading
        thread = threading.Thread(target=self.speak, args=(text,), daemon=True)
        thread.start()
    
    def set_volume(self, volume):
        """
        Establece el volumen (0.0 a 1.0)
        """
        if not self.use_espeak and self.engine:
            self.engine.setProperty('volume', volume)
            print(f"🔊 Volumen: {volume}")
    
    def set_rate(self, rate):
        """
        Establece la velocidad de habla
        Args:
            rate: Palabras por minuto (típicamente 100-200)
        """
        if not self.use_espeak and self.engine:
            self.engine.setProperty('rate', rate)
            print(f"⏱️ Velocidad: {rate} wpm")
    
    def play_sound(self, sound_file):
        """
        Reproduce un archivo de sonido
        Args:
            sound_file: Ruta al archivo .wav o .mp3
        """
        try:
            if os.path.exists(sound_file):
                subprocess.run(
                    ['aplay', sound_file],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )
                print(f"🎵 Reproducido: {sound_file}")
            else:
                print(f"⚠️ Archivo no encontrado: {sound_file}")
        except Exception as e:
            print(f"❌ Error reproduciendo sonido: {e}")

# Frases predefinidas para Robby
class RobbyPhrases:
    """Frases comunes que Robby puede decir"""
    
    GREETINGS = [
        "¡Hola Usuario!",
        "Buenos días",
        "Bienvenido",
        "Hola, ¿en qué puedo ayudarte?"
    ]
    
    ATTENDANCE = [
        "Iniciando captura de asistencia",
        "Por favor, miren a la cámara",
        "Detectados {} profesores",
        "Asistencia registrada exitosamente"
    ]
    
    ERRORS = [
        "Lo siento, ocurrió un error",
        "No pude procesar esa solicitud",
        "Intenta nuevamente, por favor"
    ]
    
    CONFIRMATIONS = [
        "Entendido",
        "Procesando",
        "Un momento por favor",
        "Listo"
    ]

# Test
if __name__ == "__main__":
    audio = AudioFeedback()
    
    print("Probando sistema de audio...")
    audio.speak("Hola, soy Robby, el asistente de la Universidad ECOTEC")
    
    import time
    time.sleep(2)
    
    audio.speak("Sistema de audio funcionando correctamente")
