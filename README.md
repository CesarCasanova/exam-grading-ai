# AI Exam Grading API

---

API en Python para calificar exámenes automáticamente usando Ollama localmente. El sistema permite a los profesores subir la solución de un examen y los exámenes de sus estudiantes (en formato PDF o Word), y obtiene calificaciones y retroalimentación detallada para cada estudiante.

## Características

- ✅ Sube archivos PDF o Word (no requiere JSON)
- ✅ Procesamiento local con Ollama (sin enviar datos a servicios externos)
- ✅ Calificación automática por pregunta y total
- ✅ Retroalimentación detallada y constructiva
- ✅ Identifica puntos clave cubiertos y omitidos
- ✅ Descarga de reportes individuales en PDF
- ✅ API RESTful con FastAPI
- ✅ Documentación automática con Swagger UI
- ✅ Frontend moderno con Next.js

## Requisitos previos

### 1. Instalar Ollama

Ollama debe estar instalado y corriendo en tu máquina local.

**En Linux/Mac:**
```bash
curl -fsSL https://ollama.com/install.sh | sh
```

**En Windows:**
Descarga el instalador desde [https://ollama.com/download](https://ollama.com/download)

### 2. Descargar un modelo

Después de instalar Ollama, descarga un modelo (recomendado: llama3.1 o llama3.2):

```bash
ollama pull llama3.1
```

Otros modelos disponibles:
- `llama3.2` - Más rápido, bueno para tareas generales
- `mistral` - Alternativa eficiente
- `llama3.1` - Recomendado para mejor comprensión

Verifica que Ollama esté corriendo:
```bash
ollama list
```

## Instalación

### 1. Clonar o descargar el proyecto

```bash
cd exam-grading-ai
```

### 2. BACKEND API:
```bash
cd exam-grading-ai/api
```

#### 2.1. Crear entorno virtual (recomendado)

```bash
python -m venv venv

# En Linux/Mac:
source venv/bin/activate

# En Windows:
venv\Scripts\activate
```

#### 2.2. Instalar dependencias

```bash
pip install -r requirements.txt
```

#### 2.3. Uso de Ollama

Por defecto, la API se conecta a Ollama en `http://localhost:11434` usando el modelo `llama3.2`.

Para cambiar el modelo, edita `services/exam_evaluator.py`:

```python
def __init__(self, ollama_url: str = "http://localhost:11434", model: str = "llama3.2"):
```
#### 2.4. Iniciar el servidor usando uvicorn directamente:
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

La API estará disponible en: `http://localhost:8000`

#### 2.5. Documentación interactiva

Abre tu navegador en:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

#### 2.6. Endpoints disponibles

#### a) Health check
```bash
curl http://localhost:8000/
```

#### b) Subir solución del examen
```bash
curl -X POST "http://localhost:8000/upload-solution" \
  -F "file=@solucion_examen.pdf"
```

Respuesta:
```json
{
  "message": "Solución cargada exitosamente",
  "filename": "solucion_examen.pdf",
  "questions_detected": 5,
  "questions": [1, 2, 3, 4, 5]
}
```

#### c) Calificar exámenes de estudiantes
```bash
curl -X POST "http://localhost:8000/grade-exams" \
  -F "files=@estudiante1.pdf" \
  -F "files=@estudiante2.pdf" \
  -F "files=@estudiante3.docx"
```

Respuesta (ejemplo):
```json
{
  "total_students": 3,
  "results": [
    {
      "student_name": "estudiante1.pdf",
      "total_score": 85.5,
      "max_score": 100.0,
      "percentage": 85.5,
      "general_feedback": "Excelente trabajo en general. Demuestras comprensión sólida...",
      "questions_feedback": [
        {
          "question_number": 1,
          "question_text": "Explique el concepto de...",
          "student_answer": "El concepto se refiere a...",
          "score": 9.0,
          "max_score": 10.0,
          "feedback": "Respuesta muy completa. Cubriste los aspectos principales...",
          "key_points_covered": ["definición correcta", "ejemplos apropiados"],
          "key_points_missed": ["relación con otros conceptos"]
        }
      ]
    }
  ]
}
```

#### d) Limpiar solución
```bash
curl -X DELETE "http://localhost:8000/clear-solution"
```

#### 2.7. Estructura del proyecto

```
exam-grading-api/api
├── main.py                          # Aplicación FastAPI principal
├── requirements.txt                 # Dependencias
├── models/
│   ├── __init__.py
│   └── schemas.py                   # Modelos Pydantic
├── services/
│   ├── __init__.py
│   ├── document_processor.py        # Extracción de texto de PDF/Word
│   └── exam_evaluator.py            # Evaluación con Ollama
└── uploads/                         # Archivos temporales (git-ignored)
```

### 3. FRONTEND WEB
```bash
cd exam-grading-ai/frontend
```

#### 3.1. Instalar dependencias
```bash
npm install
```
#### 3.2. Iniciar el servidor usando npm
```bash
npm run dev
```

El frontend estará disponible en: `http://localhost:3000`

## 🎯 Usar el Sistema

### Con Frontend Next.js (Recomendado)
Abre tu navegador en: **http://localhost:3000**

### Con API directamente
- **Documentación interactiva**: http://localhost:8000/docs
- **Interfaz HTML básica**: http://localhost:8000/static/index.html

## 📋 Uso Básico

### Opción A: Interfaz Web
1. Abre http://localhost:3000
2. Sube la solución del examen (PDF o Word)
3. Sube los exámenes de los estudiantes
4. ¡Obtén las calificaciones!

### Opción B: API REST con cURL

**1. Subir solución:**
```bash
curl -X POST "http://localhost:8000/upload-solution" \
  -F "file=@solucion.pdf"
```

**2. Calificar exámenes:**
```bash
curl -X POST "http://localhost:8000/grade-exams" \
  -F "files=@estudiante1.pdf" \
  -F "files=@estudiante2.pdf"
```

### Opción C: Python Script
```python
import requests

# Subir solución
with open('solucion.pdf', 'rb') as f:
    response = requests.post(
        'http://localhost:8000/upload-solution',
        files={'file': f}
    )

# Calificar exámenes
files = [
    ('files', open('estudiante1.pdf', 'rb')),
    ('files', open('estudiante2.pdf', 'rb')),
]

response = requests.post(
    'http://localhost:8000/grade-exams',
    files=files
)

print(response.json())
```

## 🔧 Solución de Problemas

### "No conectado a Ollama"
```bash
# Verificar que Ollama esté corriendo
ollama list

# Si no está corriendo, iniciar Ollama
ollama serve
```

### Error de dependencias
```bash
pip install --upgrade pip
pip install -r requirements.txt --break-system-packages
```

### Error: "pypdf no está instalado"
```bash
pip install pypdf
```

### Error: "python-docx no está instalado"
```bash
pip install python-docx
```

### Los archivos Word no se procesan correctamente
- Asegúrate de usar archivos `.docx` (no `.doc`)
- Verifica que el archivo no esté corrupto

### Las evaluaciones son inconsistentes
- Prueba con un modelo más grande (`llama3.1` en lugar de `llama3.2`)
- Ajusta la temperatura en `_call_ollama` (valores más bajos = más consistencia)

## Contribuciones

Las mejoras y sugerencias son bienvenidas. Áreas de mejora:
- Soporte para más formatos de archivo
- Mejor detección de estructura de exámenes
- Interfaz web para facilitar el uso
- Exportación de resultados a Excel/CSV
- Caché de evaluaciones

## Licencia

MIT License - Libre para uso personal y comercial.

## Contacto

Para preguntas o problemas, abre un issue en el repositorio.
