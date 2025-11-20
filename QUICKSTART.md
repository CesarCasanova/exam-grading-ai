# 🚀 Guía de Inicio Rápido - AI Exam Grading API

## ⚡ Instalación con Docker (Recomendado)

La forma más fácil de ejecutar todo el sistema es usando Docker Compose, que incluye:
- Ollama (LLM local)
- API Backend (FastAPI)
- Frontend (Next.js)

### Requisitos
- Docker y Docker Compose instalados
- 8GB RAM mínimo (16GB recomendado)
- ~10GB espacio en disco para el modelo

### Pasos

```bash
cd exam_grading_api

# Iniciar todos los servicios
docker-compose up -d

# Descargar el modelo llama3.1 (primera vez)
docker-compose exec ollama ollama pull llama3.1

# Ver logs
docker-compose logs -f
```

**¡Listo!** Abre tu navegador en:
- **Frontend**: http://localhost:3000
- **API Docs**: http://localhost:8000/docs

### Detener los servicios
```bash
docker-compose down
```

---

## 🔧 Instalación Manual (Sin Docker)

### 1️⃣ Instalar Ollama

**Linux/Mac:**
```bash
curl -fsSL https://ollama.com/install.sh | sh
ollama pull llama3.1
```

**Windows:**
1. Descarga desde: https://ollama.com/download
2. Ejecuta: `ollama pull llama3.1`

### 2️⃣ Instalar Backend (API)

```bash
cd api
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

### 3️⃣ Instalar Frontend (Opcional)

```bash
cd frontend
npm install
npm run dev
```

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

### Puerto 8000 en uso
Cambiar el puerto en main.py o ejecutar:
```bash
uvicorn main:app --port 8001
```

## 📚 Documentación Completa

Ver **README.md** para información detallada sobre:
- Configuración avanzada
- Personalización de criterios de evaluación
- Uso con Docker
- Formatos de examen recomendados

## 🎓 Estructura de Archivos del Examen

**Solución (profesor):**
```
Examen de [Materia]

Pregunta 1: ¿Qué es X?
Respuesta: X es...

Pregunta 2: Explique Y
Respuesta: Y se define como...
```

**Examen del estudiante:**
```
Nombre: [Nombre del Estudiante]

Pregunta 1: ¿Qué es X?
X es un concepto que...

Pregunta 2: Explique Y
Y se puede explicar como...
```

## 💡 Consejos

1. **Usa nombres descriptivos** para los archivos de estudiantes (ej: Juan_Perez.pdf)
2. **Mantén la misma estructura** de numeración entre solución y exámenes
3. **Revisa las evaluaciones** - son orientativas, no definitivas
4. **Modelos más grandes** dan mejores resultados pero son más lentos

## 🌟 Características

✅ Procesamiento local (privacidad garantizada)  
✅ Múltiples formatos (PDF, Word)  
✅ Calificación por pregunta  
✅ Retroalimentación constructiva  
✅ Puntos clave identificados  
✅ Interfaz web intuitiva  

## 📧 Soporte

Para problemas o preguntas, consulta el README.md completo o la documentación en:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

---

**¡Listo para empezar! 🎉**
