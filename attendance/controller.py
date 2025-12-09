"""
Attendance Controller
Controlador de captura de asistencia
"""

import cv2
import time
from datetime import datetime
import numpy as np

class AttendanceController:
    def __init__(self):
        self.camera = None
        self.is_capturing = False
    
    def get_camera(self):
        """Obtiene la cámara"""
        if self.camera is None or not self.camera.isOpened():
            self.camera = cv2.VideoCapture(0)
            self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        return self.camera
    
    def release_camera(self):
        """Libera la cámara"""
        if self.camera is not None:
            self.camera.release()
            self.camera = None
        cv2.destroyAllWindows()
    
    def capture_attendance(self, duration=10, show_preview=True):
        """
        Captura asistencia durante un tiempo determinado
        Args:
            duration: Duración en segundos
            show_preview: Mostrar preview en pantalla
        Returns:
            Dict con frames capturados y metadata
        """
        cam = self.get_camera()
        frames = []
        start_time = time.time()
        self.is_capturing = True
        
        print(f"📸 Capturando asistencia por {duration} segundos...")
        
        if show_preview:
            cv2.namedWindow('Captura de Asistencia', cv2.WINDOW_NORMAL)
        
        frame_count = 0
        
        while self.is_capturing and (time.time() - start_time) < duration:
            ret, frame = cam.read()
            
            if not ret:
                print("⚠️ Error capturando frame")
                break
            
            # Guardar frame cada 0.5 segundos (2 fps)
            if frame_count % 15 == 0:  # Asumiendo 30 fps
                frames.append(frame.copy())
            
            if show_preview:
                # Calcular tiempo restante
                elapsed = int(time.time() - start_time)
                remaining = duration - elapsed
                
                # Agregar overlay
                display_frame = frame.copy()
                
                # Barra de progreso
                progress = elapsed / duration
                bar_width = int(display_frame.shape[1] * progress)
                cv2.rectangle(
                    display_frame,
                    (0, 0),
                    (bar_width, 30),
                    (0, 255, 0),
                    -1
                )
                
                # Texto
                cv2.putText(
                    display_frame,
                    f"Capturando asistencia - {remaining}s",
                    (10, 20),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (255, 255, 255),
                    2
                )
                
                cv2.putText(
                    display_frame,
                    f"Frames: {len(frames)}",
                    (10, display_frame.shape[0] - 10),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    (255, 255, 255),
                    1
                )
                
                cv2.imshow('Captura de Asistencia', display_frame)
                
                # Presionar 'q' para salir anticipadamente
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    print("🛑 Captura cancelada por usuario")
                    break
            
            frame_count += 1
        
        self.is_capturing = False
        
        if show_preview:
            cv2.destroyWindow('Captura de Asistencia')
        
        print(f"✅ Captura completada: {len(frames)} frames")
        
        return {
            "frames": frames,
            "total_frames": len(frames),
            "duration": duration,
            "timestamp": datetime.now().isoformat()
        }
    
    def stop_capture(self):
        """Detiene la captura actual"""
        self.is_capturing = False
        print("🛑 Deteniendo captura...")
    
    def preview_camera(self, duration=None):
        """
        Muestra preview de la cámara
        Args:
            duration: Duración en segundos (None = infinito)
        """
        cam = self.get_camera()
        start_time = time.time()
        
        print("🎥 Preview de cámara (presiona 'q' para salir)")
        
        cv2.namedWindow('Preview', cv2.WINDOW_NORMAL)
        
        while True:
            ret, frame = cam.read()
            
            if not ret:
                break
            
            # Mostrar info
            cv2.putText(
                frame,
                "Preview - Presiona 'q' para salir",
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 0),
                2
            )
            
            cv2.imshow('Preview', frame)
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
            
            if duration and (time.time() - start_time) > duration:
                break
        
        cv2.destroyWindow('Preview')
        print("👋 Preview cerrado")
    
    def test_camera(self):
        """Prueba rápida de la cámara"""
        cam = self.get_camera()
        
        if not cam.isOpened():
            print("❌ No se pudo abrir la cámara")
            return False
        
        ret, frame = cam.read()
        
        if not ret:
            print("❌ No se pudo capturar frame")
            return False
        
        print(f"✅ Cámara funcionando - Resolución: {frame.shape[1]}x{frame.shape[0]}")
        return True

# Test
if __name__ == "__main__":
    controller = AttendanceController()
    
    print("Probando cámara...")
    if controller.test_camera():
        print("\nIniciando preview de 5 segundos...")
        controller.preview_camera(duration=5)
        
        print("\nCapturando asistencia de prueba...")
        result = controller.capture_attendance(duration=5, show_preview=True)
        print(f"Resultado: {result['total_frames']} frames capturados")
    
    controller.release_camera()
