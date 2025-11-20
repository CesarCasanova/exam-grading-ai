from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from typing import List
import os
from pathlib import Path

from starlette.responses import StreamingResponse

from services.document_processor import DocumentProcessor
from services.exam_evaluator import ExamEvaluator
from services.pdf_generator import PDFReportGenerator
from models.schemas import ExamEvaluationResponse, StudentExamResult

app = FastAPI(
    title="AI Exam Grading API",
    description="API para calificar exámenes automáticamente usando Ollama",
    version="1.0.0"
)

# Configurar CORS para permitir acceso desde el frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Montar archivos estáticos si existe el directorio
STATIC_DIR = Path("static")
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# Directorios para almacenar archivos temporales
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

document_processor = DocumentProcessor()
exam_evaluator = ExamEvaluator()
pdf_generator = PDFReportGenerator()

@app.post("/upload-solution", summary="Subir solución del examen")
async def upload_solution(file: UploadFile = File(...)):
    """
    Sube la solución del examen (archivo PDF o Word).
    Esta solución será usada como referencia para calificar los exámenes de los estudiantes.
    """
    if not file.filename.endswith(('.pdf', '.docx', '.doc')):
        raise HTTPException(
            status_code=400,
            detail="Solo se permiten archivos PDF o Word (.pdf, .docx, .doc)"
        )
    
    try:
        # Guardar archivo temporalmente
        file_path = UPLOAD_DIR / f"solution_{file.filename}"
        with open(file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
        
        # Extraer texto del documento
        solution_text = document_processor.extract_text(file_path)
        
        # Analizar la estructura del examen (detectar preguntas)
        exam_structure = exam_evaluator.parse_exam_structure(solution_text)
        
        # Guardar solución en memoria/cache
        exam_evaluator.set_solution(solution_text, exam_structure)
        return JSONResponse(content={
            "message": "Solución cargada exitosamente",
            "filename": file.filename,
            "questions_detected": len(exam_structure['questions']),
            "questions": [q['question_number'] for q in exam_structure['questions']]
        })
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error procesando el archivo: {str(e)}")
    finally:
        # Limpiar archivo temporal
        if file_path.exists():
            os.remove(file_path)


@app.post("/grade-exams", response_model=ExamEvaluationResponse, summary="Calificar exámenes de estudiantes")
async def grade_exams(files: List[UploadFile] = File(...)):
    """
    Califica múltiples exámenes de estudiantes comparándolos con la solución previamente cargada.
    Retorna las calificaciones y retroalimentación para cada estudiante.
    """
    if not exam_evaluator.has_solution():
        raise HTTPException(
            status_code=400,
            detail="Primero debes cargar la solución del examen usando /upload-solution"
        )
    
    results = []
    
    for file in files:
        if not file.filename.endswith(('.pdf', '.docx', '.doc')):
            continue
        
        try:
            # Guardar archivo temporalmente
            file_path = UPLOAD_DIR / file.filename
            with open(file_path, "wb") as buffer:
                content = await file.read()
                buffer.write(content)
            
            # Extraer texto del examen del estudiante
            student_text = document_processor.extract_text(file_path)
            
            # Evaluar el examen usando Ollama
            evaluation = exam_evaluator.evaluate_exam(student_text, file.filename)
            
            results.append(evaluation)
        
        except Exception as e:
            results.append(StudentExamResult(
                student_name=file.filename,
                total_score=0.0,
                max_score=100.0,
                percentage=0.0,
                general_feedback=f"Error procesando el examen: {str(e)}",
                questions_feedback=[]
            ))
        finally:
            # Limpiar archivo temporal
            if file_path.exists():
                os.remove(file_path)
    
    return ExamEvaluationResponse(
        total_students=len(results),
        results=results
    )


@app.get("/", summary="Health check")
async def root():
    """Endpoint para verificar que la API está funcionando."""
    return {
        "message": "AI Exam Grading API",
        "status": "online",
        "ollama_status": exam_evaluator.check_ollama_connection()
    }


@app.delete("/clear-solution", summary="Limpiar solución cargada")
async def clear_solution():
    """Limpia la solución del examen actualmente cargada en memoria."""
    exam_evaluator.clear_solution()
    return {"message": "Solución eliminada exitosamente"}


@app.post("/download-report/{student_index}", summary="Descargar reporte PDF de un estudiante")
async def download_report(student_index: int, results: ExamEvaluationResponse):
    """
    Genera y descarga un reporte PDF con la calificación y retroalimentación de un estudiante.

    Args:
        student_index: Índice del estudiante en el array de resultados (0-based)
        results: Objeto con todos los resultados de evaluación

    Returns:
        PDF file con el reporte del estudiante
    """
    try:
        if student_index < 0 or student_index >= len(results.results):
            raise HTTPException(
                status_code=400,
                detail=f"Índice de estudiante inválido. Debe estar entre 0 y {len(results.results)-1}"
            )

        student_result = results.results[student_index]

        # Convertir StudentExamResult a diccionario
        result_dict = {
            'student_name': student_result.student_name,
            'total_score': student_result.total_score,
            'max_score': student_result.max_score,
            'percentage': student_result.percentage,
            'general_feedback': student_result.general_feedback,
            'questions_feedback': [
                {
                    'question_number': q.question_number,
                    'question_text': q.question_text,
                    'student_answer': q.student_answer,
                    'score': q.score,
                    'max_score': q.max_score,
                    'feedback': q.feedback,
                    'key_points_covered': q.key_points_covered,
                    'key_points_missed': q.key_points_missed
                }
                for q in student_result.questions_feedback
            ]
        }

        # Generar PDF
        pdf_buffer = pdf_generator.generate_report(result_dict)

        # Crear nombre de archivo seguro
        safe_filename = student_result.student_name.replace('.pdf', '').replace('.docx', '').replace('.doc', '')
        safe_filename = "".join(c for c in safe_filename if c.isalnum() or c in (' ', '-', '_')).strip()
        filename = f"reporte_{safe_filename}.pdf"

        return StreamingResponse(
            pdf_buffer,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename={filename}"
            }
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generando el reporte: {str(e)}")
