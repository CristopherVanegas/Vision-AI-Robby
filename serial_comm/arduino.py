"""
Serial Communication Module
Comunicación serial con Arduino
"""

import serial
import time
import threading

class ArduinoController:
    def __init__(self, port='/dev/ttyACM0', baudrate=9600, timeout=1):
        """
        Inicializa comunicación serial con Arduino
        Args:
            port: Puerto serial (ttyACM0, ttyUSB0, etc)
            baudrate: Velocidad de comunicación
            timeout: Timeout en segundos
        """
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.serial_conn = None
        self.is_open = False
        
        # Intentar conectar
        self.connect()
    
    def connect(self):
        """Conecta con el Arduino"""
        try:
            self.serial_conn = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                timeout=self.timeout
            )
            time.sleep(2)  # Esperar reset del Arduino
            self.is_open = True
            print(f"✅ Arduino conectado en {self.port}")
            return True
        except serial.SerialException as e:
            print(f"⚠️ No se pudo conectar al Arduino: {e}")
            self.is_open = False
            return False
        except Exception as e:
            print(f"❌ Error conectando: {e}")
            self.is_open = False
            return False
    
    def disconnect(self):
        """Desconecta del Arduino"""
        if self.serial_conn and self.is_open:
            self.serial_conn.close()
            self.is_open = False
            print("👋 Arduino desconectado")
    
    def is_connected(self):
        """Verifica si está conectado"""
        return self.is_open and self.serial_conn is not None
    
    def send_command(self, command):
        """
        Envía un comando al Arduino
        Args:
            command: String o byte a enviar
        """
        if not self.is_connected():
            print("⚠️ Arduino no conectado, intentando reconectar...")
            if not self.connect():
                return False
        
        try:
            # Convertir a bytes si es string
            if isinstance(command, str):
                command = command.encode()
            
            self.serial_conn.write(command)
            self.serial_conn.flush()
            print(f"📤 Enviado al Arduino: {command}")
            return True
            
        except Exception as e:
            print(f"❌ Error enviando comando: {e}")
            self.is_open = False
            return False
    
    def read_response(self, timeout=1):
        """
        Lee respuesta del Arduino
        Args:
            timeout: Tiempo máximo de espera
        Returns:
            String con la respuesta o None
        """
        if not self.is_connected():
            return None
        
        try:
            start_time = time.time()
            
            while time.time() - start_time < timeout:
                if self.serial_conn.in_waiting > 0:
                    response = self.serial_conn.readline().decode().strip()
                    print(f"📥 Recibido del Arduino: {response}")
                    return response
                time.sleep(0.01)
            
            return None
            
        except Exception as e:
            print(f"❌ Error leyendo respuesta: {e}")
            return None
    
    def send_and_wait(self, command, wait_time=1):
        """
        Envía comando y espera respuesta
        Args:
            command: Comando a enviar
            wait_time: Tiempo de espera
        Returns:
            Respuesta del Arduino
        """
        if self.send_command(command):
            return self.read_response(wait_time)
        return None
    
    def test_connection(self):
        """Prueba la conexión enviando un ping"""
        print("🔍 Probando conexión...")
        response = self.send_and_wait("PING", wait_time=2)
        
        if response:
            print(f"✅ Conexión OK: {response}")
            return True
        else:
            print("❌ No hay respuesta del Arduino")
            return False

class ArduinoListener:
    """Escucha continua de mensajes del Arduino en thread separado"""
    
    def __init__(self, arduino_controller, callback=None):
        """
        Args:
            arduino_controller: Instancia de ArduinoController
            callback: Función a llamar cuando llega un mensaje
        """
        self.controller = arduino_controller
        self.callback = callback
        self.is_listening = False
        self.thread = None
    
    def start(self):
        """Inicia el listener en un thread"""
        if not self.is_listening:
            self.is_listening = True
            self.thread = threading.Thread(target=self._listen, daemon=True)
            self.thread.start()
            print("👂 Listener de Arduino iniciado")
    
    def stop(self):
        """Detiene el listener"""
        self.is_listening = False
        if self.thread:
            self.thread.join(timeout=2)
        print("🛑 Listener de Arduino detenido")
    
    def _listen(self):
        """Loop principal del listener"""
        while self.is_listening:
            if self.controller.is_connected():
                response = self.controller.read_response(timeout=0.5)
                
                if response and self.callback:
                    self.callback(response)
            else:
                time.sleep(1)

# Ejemplo de uso
if __name__ == "__main__":
    # Callback de ejemplo
    def on_message(msg):
        print(f"💬 Mensaje recibido: {msg}")
    
    # Crear controlador
    arduino = ArduinoController(port='/dev/ttyACM0')
    
    if arduino.is_connected():
        # Probar conexión
        arduino.test_connection()
        
        # Enviar comandos de prueba
        arduino.send_command('1')
        time.sleep(1)
        arduino.send_command('0')
        
        # Iniciar listener
        listener = ArduinoListener(arduino, callback=on_message)
        listener.start()
        
        # Mantener activo
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n🛑 Deteniendo...")
            listener.stop()
            arduino.disconnect()
