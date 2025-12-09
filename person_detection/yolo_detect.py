"""
Person Detection Module - YOLO v8 con Picamera2 (CSI Camera)
"""

import cv2
import numpy as np
from ultralytics import YOLO
from picamera2 import Picamera2
import time

class PersonDetector:
    def __init__(self, model_name='yolov8n.pt'):
        self.model_name = model_name
        self.model = None
        self.confidence_threshold = 0.5
        self.picam = None
        self.load_model()
    
    def load_model(self):
        try:
            print(f"📥 Cargando modelo {self.model_name}...")
            self.model = YOLO(self.model_name)
            print("✅ Modelo YOLO cargado")
        except Exception as e:
            print(f"❌ Error: {e}")
            self.model = None
    
    def init_camera(self):
        """Inicializa cámara CSI con Picamera2"""
        try:
            print("🎥 Inicializando cámara ArduCam CSI...")
            self.picam = Picamera2()
            
            # Configuración
            config = self.picam.create_preview_configuration(
                main={"size": (640, 480), "format": "RGB888"}
            )
            self.picam.configure(config)
            self.picam.start()
            
            # Esperar a que se estabilice
            time.sleep(2)
            
            print("✅ Cámara CSI inicializada")
            return True
            
        except Exception as e:
            print(f"❌ Error iniciando cámara: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def stop_camera(self):
        """Detiene la cámara"""
        if self.picam:
            try:
                self.picam.stop()
            except:
                pass
            self.picam = None
    
    def detect(self, frame):
        """Detecta personas en un frame"""
        if self.model is None:
            return [], frame
        
        try:
            # Convertir RGB a BGR para OpenCV
            frame_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
            
            results = self.model(frame_bgr, verbose=False)
            persons = []
            annotated_frame = frame_bgr.copy()
            
            for result in results:
                boxes = result.boxes
                for box in boxes:
                    if int(box.cls[0]) == 0:  # Persona
                        confidence = float(box.conf[0])
                        if confidence >= self.confidence_threshold:
                            x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                            persons.append((int(x1), int(y1), int(x2), int(y2), confidence))
                            
                            cv2.rectangle(annotated_frame, (int(x1), int(y1)), 
                                        (int(x2), int(y2)), (0, 255, 0), 2)
                            
                            label = f"Persona {confidence:.2f}"
                            cv2.putText(annotated_frame, label, (int(x1), int(y1) - 10),
                                      cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
            
            return persons, annotated_frame
        except Exception as e:
            print(f"❌ Error detectando: {e}")
            return [], frame
    
    def detect_realtime(self):
        """Detección en tiempo real con cámara CSI"""
        if not self.init_camera():
            print("\n❌ No se pudo inicializar la cámara")
            return False
        
        print("\n🎥 Detección en tiempo real iniciada")
        print("💡 Presiona 'q' para salir\n")
        
        window_name = "YOLO Detection - Robby"
        cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(window_name, 800, 600)
        
        frame_count = 0
        
        try:
            while True:
                # Capturar frame de Picamera2
                frame = self.picam.capture_array()
                frame_count += 1
                
                # Detectar cada 3 frames para mejor performance
                if frame_count % 3 == 0:
                    persons, annotated = self.detect(frame)
                    
                    # Info en pantalla
                    cv2.putText(annotated, f"Personas: {len(persons)}", (10, 30),
                              cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                    
                    cv2.putText(annotated, f"FPS: {frame_count//3}", (10, 60),
                              cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
                    
                    cv2.imshow(window_name, annotated)
                    
                    if len(persons) > 0:
                        print(f"👤 Detectadas {len(persons)} persona(s)")
                else:
                    frame_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
                    cv2.imshow(window_name, frame_bgr)
                
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    print("\n🛑 Saliendo...")
                    break
        
        except KeyboardInterrupt:
            print("\n🛑 Interrumpido por usuario")
        
        except Exception as e:
            print(f"\n❌ Error durante detección: {e}")
            import traceback
            traceback.print_exc()
        
        finally:
            self.stop_camera()
            cv2.destroyAllWindows()
            print("👋 Cámara liberada")
        
        return True
    
    def set_confidence(self, threshold):
        self.confidence_threshold = threshold

if __name__ == "__main__":
    print("=" * 60)
    print("🤖 ROBBY - Person Detection (CSI Camera)")
    print("=" * 60)
    
    detector = PersonDetector()
    
    if detector.model:
        success = detector.detect_realtime()
        if not success:
            print("\n💡 Verifica que rpicam-hello funcione:")
            print("   rpicam-hello")
    else:
        print("❌ No se pudo cargar el modelo YOLO")
