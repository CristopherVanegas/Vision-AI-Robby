# 🤖 ROBBY Vision AI Service

Servicio de visión artificial para Robby (HOST - NO DOCKER)

## 📁 Estructura

```
vision-ai/
├── app.py                      # FastAPI main
├── requirements.txt
├── face_recognition/
│   ├── recognize.py           # LBPH + Haar Cascade
│   └── train.py
├── person_detection/
│   └── yolo_detect.py         # YOLO v8
├── audio/
│   └── speaker.py             # TTS
├── serial_comm/
│   └── arduino.py             # Serial ttyACM0
├── attendance/
│   └── controller.py          # Control asistencia
├── data/
│   ├── faces/                 # Fotos para entrenar
│   └── trained_models/        # Modelos LBPH
└── weights/
    └── yolov8n.pt            # YOLO weights
```

## 🚀 Instalación

```bash
# Crear venv con Python 3.11
python3.11 -m venv venv
source venv/bin/activate

# Instalar
pip install -r requirements.txt

# Ejecutar
uvicorn app:app --host 0.0.0.0 --port 5000 --reload
```

## 📡 Endpoints

- GET  /health
- POST /monitoring/start
- POST /monitoring/stop  
- POST /attendance
- POST /face/train
- POST /detect/person
- POST /arduino/send
- POST /speak

## 🎯 Funcionalidades

✅ Detección continua de personas (YOLO)
✅ Reconocimiento facial (LBPH + Haar)
✅ Audio: "¡Hola Usuario!"
✅ Serial → Arduino (ttyACM0)
✅ Preview en pantalla
✅ Captura de asistencia

## 🧪 Tests

```bash
# Probar cámara
python attendance/controller.py

# Probar YOLO
python person_detection/yolo_detect.py

# Probar serial
python serial_comm/arduino.py

# Probar audio
python audio/speaker.py
```
