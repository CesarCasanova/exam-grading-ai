# AI Exam Grading API
> ⚡ **Inicio rápido?** Ve directo a **[QUICKSTART.md](QUICKSTART.md)**  

---

API en Python para calificar exámenes automáticamente usando Ollama localmente. El sistema permite a los profesores subir la solución de un examen y los exámenes de sus estudiantes (en formato PDF o Word), y obtiene calificaciones y retroalimentación detallada para cada estudiante.

## Características

- ✅ Sube archivos PDF o Word (no requiere JSON)
- ✅ Procesamiento local con Ollama (sin enviar datos a servicios externos)
- ✅ Calificación automática por pregunta y total
- ✅ Retroalimentación detallada y constructiva
- ✅ Identifica puntos clave cubiertos y omitidos
- ✅ **📄 Descarga de reportes individuales en PDF** (Nuevo en v2.1)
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
cd exam_grading_api
```

### 2. Crear entorno virtual (recomendado)

```bash
python -m venv venv

# En Linux/Mac:
source venv/bin/activate

# En Windows:
venv\Scripts\activate
```

### 3. Instalar dependencias

```bash
pip install -r requirements.txt
```

## Configuración

Por defecto, la API se conecta a Ollama en `http://localhost:11434` usando el modelo `llama3.1`.

Para cambiar el modelo, edita `services/exam_evaluator.py`:

```python
def __init__(self, ollama_url: str = "http://localhost:11434", model: str = "llama3.2"):
```

## Uso

### 1. Iniciar el servidor

```bash
python main.py
```

O usando uvicorn directamente:
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

La API estará disponible en: `http://localhost:8000`

### 2. Documentación interactiva

Abre tu navegador en:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

### 3. Endpoints disponibles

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

## Ejemplo con Python

```python
import requests

# 1. Subir la solución
with open('solucion.pdf', 'rb') as f:
    response = requests.post(
        'http://localhost:8000/upload-solution',
        files={'file': f}
    )
    print(response.json())

# 2. Calificar exámenes
files = [
    ('files', open('estudiante1.pdf', 'rb')),
    ('files', open('estudiante2.docx', 'rb')),
]

response = requests.post(
    'http://localhost:8000/grade-exams',
    files=files
)

results = response.json()
for result in results['results']:
    print(f"\n{result['student_name']}: {result['percentage']}%")
    print(f"Retroalimentación: {result['general_feedback']}")
```

## Estructura del proyecto

```
exam_grading_api/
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

## Formato de exámenes

### Solución del profesor

El sistema detecta automáticamente preguntas en formato:
- `Pregunta 1: ...`
- `1) ...`
- `1. ...`

Ejemplo:
```
Examen de Programación

Pregunta 1: ¿Qué es un algoritmo?
Respuesta: Un algoritmo es un conjunto ordenado de operaciones...

Pregunta 2: Explique el concepto de recursión
Respuesta: La recursión es una técnica donde una función se llama...
```

### Exámenes de estudiantes

Deben seguir la misma estructura de numeración para facilitar la correlación:

```
Nombre: Juan Pérez

Pregunta 1: ¿Qué es un algoritmo?
Es una serie de pasos para resolver un problema...

Pregunta 2: Explique el concepto de recursión
La recursión es cuando una función se llama a sí misma...
```

## Consideraciones

### Rendimiento
- La evaluación puede tomar entre 10-30 segundos por estudiante, dependiendo del modelo y hardware
- Para mejorar velocidad, usa modelos más pequeños como `llama3.2:1b`
- Considera procesar en lotes pequeños (5-10 estudiantes)

### Calidad de evaluación
- Modelos más grandes (`llama3.1`, `mistral`) dan mejores evaluaciones
- La temperatura está configurada en 0.3 para consistencia
- Las evaluaciones son orientativas y deben ser revisadas por el profesor

### Limitaciones
- El sistema hace su mejor esfuerzo para detectar preguntas, pero puede requerir ajustes según el formato
- La calidad depende del modelo de Ollama utilizado
- Requiere que los exámenes estén estructurados de forma similar

## Personalización

### Cambiar criterios de evaluación

Edita el prompt en `services/exam_evaluator.py`, método `_evaluate_question`:

```python
prompt = f"""Eres un profesor evaluando un examen...

Criterios de evaluación:
- Exactitud de la respuesta (40%)
- Completitud de la explicación (30%)
- Uso correcto de conceptos (20%)
- Claridad y coherencia (10%)
"""
```

### Cambiar puntuación por defecto

En `_manual_parse_structure`:
```python
'points': 10,  # Cambiar valor por defecto
```

## Troubleshooting

### Error: "No conectado a Ollama"
- Verifica que Ollama esté corriendo: `ollama list`
- Inicia Ollama si es necesario: `ollama serve`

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
