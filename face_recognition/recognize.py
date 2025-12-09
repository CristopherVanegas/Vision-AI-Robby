"""
Face Recognition Module - LBPH + Haar Cascade
Reconocimiento facial usando Local Binary Patterns Histogram
"""

import cv2
import numpy as np
import os
import pickle
from datetime import datetime
import base64

class FaceRecognizer:
    def __init__(self):
        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        )
        self.recognizer = cv2.face.LBPHFaceRecognizer_create()
        self.model_path = 'data/trained_models/lbph_model.yml'
        self.labels_path = 'data/trained_models/labels.pkl'
        self.labels = {}
        self.load_model()
    
    def load_model(self):
        """Carga el modelo entrenado si existe"""
        try:
            if os.path.exists(self.model_path):
                self.recognizer.read(self.model_path)
                print("✅ Modelo LBPH cargado")
            
            if os.path.exists(self.labels_path):
                with open(self.labels_path, 'rb') as f:
                    self.labels = pickle.load(f)
                print(f"✅ Labels cargadas: {len(self.labels)} personas")
        except Exception as e:
            print(f"⚠️ Error cargando modelo: {e}")
    
    def save_model(self):
        """Guarda el modelo entrenado"""
        try:
            os.makedirs(os.path.dirname(self.model_path), exist_ok=True)
            self.recognizer.save(self.model_path)
            
            with open(self.labels_path, 'wb') as f:
                pickle.dump(self.labels, f)
            
            print("✅ Modelo guardado exitosamente")
            return True
        except Exception as e:
            print(f"❌ Error guardando modelo: {e}")
            return False
    
    def detect_faces(self, frame):
        """
        Detecta rostros en un frame usando Haar Cascade
        Returns: Lista de (x, y, w, h) de cada rostro
        """
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self.face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(30, 30)
        )
        return faces, gray
    
    def train_person(self, nombre, imagenes_base64):
        """
        Entrena el reconocedor con imágenes de una persona
        Args:
            nombre: Nombre del profesor
            imagenes_base64: Lista de imágenes en base64
        """
        try:
            faces_data = []
            labels_data = []
            
            # Obtener o crear ID para esta persona
            if nombre not in self.labels.values():
                person_id = len(self.labels)
                self.labels[person_id] = nombre
            else:
                person_id = [k for k, v in self.labels.items() if v == nombre][0]
            
            print(f"📸 Entrenando para {nombre} (ID: {person_id})")
            
            for img_base64 in imagenes_base64:
                # Decodificar base64
                img_data = base64.b64decode(img_base64.split(',')[1] if ',' in img_base64 else img_base64)
                img_array = np.frombuffer(img_data, dtype=np.uint8)
                frame = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
                
                # Detectar rostros
                faces, gray = self.detect_faces(frame)
                
                for (x, y, w, h) in faces:
                    face_roi = gray[y:y+h, x:x+w]
                    face_roi = cv2.resize(face_roi, (200, 200))
                    faces_data.append(face_roi)
                    labels_data.append(person_id)
            
            if len(faces_data) > 0:
                print(f"✅ {len(faces_data)} rostros encontrados, entrenando...")
                
                # Si es la primera vez, crear modelo nuevo
                if not os.path.exists(self.model_path):
                    self.recognizer.train(faces_data, np.array(labels_data))
                else:
                    # Actualizar modelo existente
                    self.recognizer.update(faces_data, np.array(labels_data))
                
                self.save_model()
                return True
            else:
                print("❌ No se encontraron rostros en las imágenes")
                return False
                
        except Exception as e:
            print(f"❌ Error entrenando: {e}")
            return False
    
    def recognize_face(self, frame):
        """
        Reconoce rostros en un frame
        Returns: Lista de (nombre, confianza, (x,y,w,h))
        """
        faces, gray = self.detect_faces(frame)
        results = []
        
        for (x, y, w, h) in faces:
            face_roi = gray[y:y+h, x:x+w]
            face_roi = cv2.resize(face_roi, (200, 200))
            
            try:
                label, confidence = self.recognizer.predict(face_roi)
                
                # Confianza: valores más bajos = mejor match
                # Típicamente < 50 es bueno, < 80 aceptable
                if confidence < 80:
                    nombre = self.labels.get(label, "Desconocido")
                    results.append({
                        "nombre": nombre,
                        "confianza": float(confidence),
                        "bbox": (int(x), int(y), int(w), int(h))
                    })
                else:
                    results.append({
                        "nombre": "Desconocido",
                        "confianza": float(confidence),
                        "bbox": (int(x), int(y), int(w), int(h))
                    })
            except:
                # Modelo no entrenado
                results.append({
                    "nombre": "No entrenado",
                    "confianza": 0.0,
                    "bbox": (int(x), int(y), int(w), int(h))
                })
        
        return results
    
    def identify_faces(self, frames):
        """
        Identifica profesores en múltiples frames
        Args:
            frames: Lista de frames capturados
        Returns: Lista de profesores únicos detectados
        """
        profesores_detectados = {}
        
        for frame in frames:
            results = self.recognize_face(frame)
            
            for result in results:
                nombre = result['nombre']
                confianza = result['confianza']
                
                if nombre != "Desconocido" and nombre != "No entrenado":
                    if nombre not in profesores_detectados:
                        profesores_detectados[nombre] = {
                            "nombre": nombre,
                            "confianza_promedio": confianza,
                            "detecciones": 1
                        }
                    else:
                        # Actualizar promedio de confianza
                        prof = profesores_detectados[nombre]
                        total = prof['confianza_promedio'] * prof['detecciones']
                        prof['detecciones'] += 1
                        prof['confianza_promedio'] = (total + confianza) / prof['detecciones']
        
        # Convertir a lista y ordenar por confianza
        resultado = list(profesores_detectados.values())
        resultado.sort(key=lambda x: x['confianza_promedio'])
        
        return resultado
    
    def draw_results(self, frame, results):
        """
        Dibuja los resultados en el frame
        """
        for result in results:
            nombre = result['nombre']
            confianza = result['confianza']
            x, y, w, h = result['bbox']
            
            # Color según confianza
            if confianza < 50:
                color = (0, 255, 0)  # Verde - muy bueno
            elif confianza < 80:
                color = (0, 255, 255)  # Amarillo - aceptable
            else:
                color = (0, 0, 255)  # Rojo - desconocido
            
            # Dibujar rectángulo
            cv2.rectangle(frame, (x, y), (x+w, y+h), color, 2)
            
            # Texto con nombre y confianza
            texto = f"{nombre} ({confianza:.1f})"
            cv2.putText(frame, texto, (x, y-10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
        
        return frame

if __name__ == "__main__":
    # Test
    recognizer = FaceRecognizer()
    print("Reconocedor facial inicializado")
    print(f"Personas entrenadas: {list(recognizer.labels.values())}")
