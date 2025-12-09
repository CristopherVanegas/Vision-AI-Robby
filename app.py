"""
ROBBY Vision AI Service - FastAPI
Servicio de visión artificial que corre en el HOST (no Docker)
- Reconocimiento facial (LBPH + Haar Cascade)
- Detección de personas (YOLO)
- Control de asistencia
- Audio feedback
- Comunicación serial Arduino
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import cv2
import threading
import time
import asyncio
from person_detection.yolo_detect import PersonDetector
from face_recognition.recognize import FaceRecognizer
from audio.speaker import AudioFeedback
from serial_comm.arduino import ArduinoController
from attendance.controller import AttendanceController

app = FastAPI(
    title="Robby Vision AI",
    description="Servicio de visión artificial para Robby",
    version="1.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Modelos Pydantic
class AttendanceRequest(BaseModel):
    reunion_id: str
    duracion: int = 10  # segundos

class TrainFaceRequest(BaseModel):
    nombre: str
    imagenes: List[str]  # Base64

class ArduinoCommand(BaseModel):
    command: str = "1"

class SpeakRequest(BaseModel):
    message: str

# Inicializar componentes
person_detector = PersonDetector()
face_recognizer = FaceRecognizer()
audio = AudioFeedback()
arduino = ArduinoController(port='/dev/ttyACM0')
attendance_ctrl = AttendanceController()

# Estado global
is_monitoring = False
camera = None
last_detection_time = 0
DETECTION_COOLDOWN = 5  # segundos entre detecciones

def get_camera():
    """Obtiene la cámara ArduCam CSI"""
    global camera
    if camera is None or not camera.isOpened():
        camera = cv2.VideoCapture(0)  # /dev/video0
        camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    return camera

def release_camera():
    """Libera la cámara"""
    global camera
    if camera is not None:
        camera.release()
        camera = None

async def continuous_monitoring():
    """
    Monitoreo continuo con YOLO
    Detecta personas y saluda automáticamente
    """
    global is_monitoring, last_detection_time
    
    cam = get_camera()
    
    print("🎥 Iniciando monitoreo continuo...")
    
    while is_monitoring:
        ret, frame = cam.read()
        if not ret:
            print("⚠️ Error al capturar frame")
            await asyncio.sleep(1)
            continue
        
        # Detectar personas con YOLO
        persons, annotated_frame = person_detector.detect(frame)
        
        if len(persons) > 0:
            current_time = time.time()
            
            # Solo actuar si pasó el cooldown
            if current_time - last_detection_time > DETECTION_COOLDOWN:
                print(f"👤 Detectadas {len(persons)} persona(s)")
                
                # Reproducir saludo (en thread separado para no bloquear)
                threading.Thread(target=audio.speak, args=("¡Hola Usuario!",), daemon=True).start()
                
                # Enviar señal al Arduino
                threading.Thread(target=arduino.send_command, args=('1',), daemon=True).start()
                
                last_detection_time = current_time
        
        # Pequeña pausa para no saturar CPU
        await asyncio.sleep(0.1)
    
    print("🛑 Monitoreo detenido")

@app.on_event("startup")
async def startup_event():
    """Evento de inicio - Arrancar monitoreo automático"""
    global is_monitoring
    
    print("🤖 ROBBY Vision AI Service - FastAPI")
    print("=" * 50)
    print("Inicializando componentes...")
    
    # Verificar cámara
    cam = get_camera()
    if cam.isOpened():
        print("✅ Cámara ArduCam CSI detectada")
    else:
        print("⚠️ Advertencia: Cámara no detectada")
    
    # Verificar Arduino
    if arduino.is_connected():
        print("✅ Arduino conectado en /dev/ttyACM0")
    else:
        print("⚠️ Advertencia: Arduino no detectado")
    
    print("=" * 50)
    print("🚀 Servidor iniciado en http://0.0.0.0:5000")
    
    # Iniciar monitoreo automático en background
    is_monitoring = True
    asyncio.create_task(continuous_monitoring())

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup al cerrar"""
    global is_monitoring
    is_monitoring = False
    release_camera()
    print("👋 Vision AI Service detenido")

@app.get("/")
def root():
    return {
        "service": "Robby Vision AI",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs"
    }

@app.get("/health")
def health_check():
    """Health check"""
    return {
        "status": "healthy",
        "camera": get_camera().isOpened(),
        "monitoring": is_monitoring,
        "arduino": arduino.is_connected()
    }

@app.post("/monitoring/start")
async def start_monitoring():
    """Inicia el monitoreo continuo de personas"""
    global is_monitoring
    
    if not is_monitoring:
        is_monitoring = True
        asyncio.create_task(continuous_monitoring())
        return {
            "status": "started",
            "message": "Monitoreo iniciado"
        }
    else:
        return {
            "status": "already_running",
            "message": "Monitoreo ya está activo"
        }

@app.post("/monitoring/stop")
async def stop_monitoring():
    """Detiene el monitoreo continuo"""
    global is_monitoring
    
    is_monitoring = False
    release_camera()
    return {
        "status": "stopped",
        "message": "Monitoreo detenido"
    }

@app.post("/attendance")
async def take_attendance(request: AttendanceRequest):
    """
    Toma asistencia automática
    1. Muestra preview en pantalla
    2. Captura rostros
    3. Identifica con LBPH
    4. Retorna lista de profesores detectados
    """
    try:
        print(f"📸 Iniciando captura de asistencia para reunión {request.reunion_id}")
        
        # Iniciar captura con preview
        result = await asyncio.to_thread(
            attendance_ctrl.capture_attendance,
            duration=request.duracion,
            show_preview=True
        )
        
        # Identificar rostros
        profesores_detectados = await asyncio.to_thread(
            face_recognizer.identify_faces,
            result['frames']
        )
        
        # Audio de confirmación (async)
        threading.Thread(
            target=audio.speak,
            args=(f"Detectados {len(profesores_detectados)} profesores",),
            daemon=True
        ).start()
        
        return {
            "status": "success",
            "reunion_id": request.reunion_id,
            "profesores": profesores_detectados,
            "total_frames": result['total_frames'],
            "timestamp": result['timestamp']
        }
        
    except Exception as e:
        print(f"❌ Error en asistencia: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/face/train")
async def train_face(request: TrainFaceRequest):
    """
    Entrena el reconocimiento facial con nuevas imágenes
    Recibe: nombre del profesor e imágenes en base64
    """
    try:
        if not request.nombre or not request.imagenes:
            raise HTTPException(status_code=400, detail="Faltan datos (nombre o imágenes)")
        
        # Entrenar modelo en thread separado
        success = await asyncio.to_thread(
            face_recognizer.train_person,
            request.nombre,
            request.imagenes
        )
        
        if success:
            return {
                "status": "success",
                "message": f"Modelo entrenado para {request.nombre}",
                "nombre": request.nombre
            }
        else:
            raise HTTPException(status_code=500, detail="Error al entrenar modelo")
            
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error entrenando: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/detect/person")
async def detect_person():
    """Detecta si hay una persona frente a la cámara (una sola vez)"""
    try:
        cam = get_camera()
        ret, frame = cam.read()
        
        if not ret:
            raise HTTPException(status_code=500, detail="No se pudo capturar imagen")
        
        # Detectar en thread separado
        persons, annotated = await asyncio.to_thread(
            person_detector.detect,
            frame
        )
        
        return {
            "status": "success",
            "detected": len(persons) > 0,
            "count": len(persons)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/arduino/send")
async def send_arduino_command(request: ArduinoCommand):
    """Envía comando al Arduino por serial"""
    try:
        # Enviar en thread separado
        await asyncio.to_thread(arduino.send_command, request.command)
        
        return {
            "status": "success",
            "command": request.command,
            "message": "Comando enviado al Arduino"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/speak")
async def speak(request: SpeakRequest):
    """Reproduce un mensaje de audio"""
    try:
        # Reproducir en thread separado para no bloquear
        threading.Thread(
            target=audio.speak,
            args=(request.message,),
            daemon=True
        ).start()
        
        return {
            "status": "success",
            "message": request.message
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=5000,
        log_level="info"
    )
